"""Read one bill image into a BillRecord. Used by the app, the CSV command and eval.

The model copies what is printed. The layout rules in docs/SPEC.md (sections 3 and 4)
that can be applied without seeing the image are applied here in code.
"""
import hashlib
import json
from pathlib import Path

from pydantic import ValidationError

from .config import SOURCE_DIR, Settings
from .llm import IMAGE_TYPES, ModelError, ask
from .schema import BillRecord

CACHE_DIR = SOURCE_DIR.parent / ".cache" / "bills"

PROMPT = """You are copying data from one Pakistani electricity bill image into JSON.
The issuer is KE (K-Electric), LESCO or IESCO. The image may be tilted or a photo, and
some text is in Urdu. Grey boxes hide personal details.

GENERAL RULES
- Copy values exactly as printed. Never calculate, add up, round or correct anything.
- Use null for anything not printed, blank, covered or not legible. Never guess.
- A printed 0 is 0, not null.
- Numbers have no currency label and no commas. A credit marked CR, or with a minus
  sign, is negative: "1,234CR" is -1234.
- Dates are YYYY-MM-DD and months are YYYY-MM. Two-digit years are 20xx.
- Never output names, addresses, CNIC, account, reference, consumer, contract,
  invoice or meter numbers anywhere.

level1
- tariff: the code exactly as printed, keeping brackets, hyphens and letter case.
- sanctioned_load_kw: labelled Sanc Load, S.Load or San Load (not connected load or MDI).
- previous_reading, current_reading, units_consumed: the billed meter readings.
  units_consumed is the printed total of billed units, such as a headline "N units".
  Use null if only separate per-register units are printed.
- charges: one entry per line in the charges section, in printed order. Keep repeated
  types as separate entries. Skip blank lines and lines printed as 0.
  Types: energy (cost of units), fixed, fpa (FPA or FCA), quarterly_adjustment,
  surcharge, meter_rent, subsidy (negative), other.
- total_charges: the printed charges subtotal.
- taxes: one entry per line in the tax or government section. The section decides,
  not the name. Types: gst (sales tax, including GST on FPA), electricity_duty,
  income_tax, municipal_tax (such as MUCT), other_tax (extra tax, further tax, TV fee).
  If only one combined tax figure is printed, return [] and put it in total_taxes.
- total_taxes: the printed tax subtotal.
- current_bill: the printed amount for this month. Not the amount payable.
- arrears: previous dues carried forward, with the printed sign. If printed as
  "amount / number", use the amount.
- payable_within_due_date: the amount to pay by the due date.
- payable_after_due_date: the highest late amount printed.

LESCO and IESCO summary block
- "Total Electricity Charges" is one energy charge line.
- A printed "Subsidies" figure is one subsidy line, negative.
- A non-zero "Total FPA" is one fpa line.
- total_charges is "Net Electricity Charges".
- "Taxes" is the combined tax figure: taxes is [] and total_taxes is that figure.

K-Electric layout
- Charge lines are those in the Bill Calculation table above "Electricity Charges".
  total_charges is "Electricity Charges". total_taxes is "Taxes and Duties".
- current_bill is "Electricity Charges for current month".
- arrears is "Previous Dues".
- A "Net Metering Benefit" line below the current bill is not a charge line.
- The "Please pay within due date and save" box shows savings. It is not a late amount.

extras
- multiplying_factor: the MF, if printed.
- registers: every row of the meter reading table, top to bottom, one entry per row,
  with its label as printed, or null if the row has none.
- history_columns: whether the bill prints a units, billed amount and payment column
  anywhere, even if all its cells are blank.
- history: every month in the usage chart and history tables, including this month
  if shown, merged into one row per month, oldest first. Read the year from the chart
  headings or the month label. Keep each amount, payment and payment date on the table
  row where it is printed, even if the date looks unrelated to that month. Units can be
  negative. The first row is often printed over the column headings: look closely, and
  if every digit of a cell can still be made out, copy it. Set a cell to null and list it
  in unreadable only if a digit cannot be made out, it is cut off, or a minus sign may be
  hidden under other text in a column that has negative values.
  A blank cell is null and is not listed.
- fuel_adjustments: each non-zero FPA or FCA amount, with the month and units printed
  for it, on the line or in an English or Urdu note. month is null if none is printed.
- late_payments: each late amount with its printed date range or wording as condition,
  and the printed surcharge if there is one. Keep entries even if the amount is 0.
- payable_after_text: wording printed instead of a late amount, such as "NOT TO BE PAID".
- net_metering_evidence: short printed labels that show solar net metering (import or
  export registers, a net metering label or credit, a CR amount payable together with
  one of these). [] if there are none.
- net_metering_credit: a printed net metering credit or benefit amount, with its sign.
"""


class ReadError(Exception):
    """A bill could not be read. The message is safe to show to staff."""


def response_schema() -> dict:
    """BillRecord's JSON schema with references inlined and titles removed."""
    full = BillRecord.model_json_schema()
    definitions = full.pop("$defs", {})

    def simplify(node):
        if isinstance(node, list):
            return [simplify(item) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return simplify(definitions[node["$ref"].rsplit("/", 1)[-1]])
        result = {}
        for key, value in node.items():
            if key == "title" and isinstance(value, str):
                continue
            if key == "properties":
                result[key] = {name: simplify(item) for name, item in value.items()}
            else:
                result[key] = simplify(value)
        options = result.get("anyOf")
        if options:
            kinds = [o.get("type") for o in options]
            if set(kinds) == {"integer", "number", "null"}:
                result["anyOf"] = [{"type": "number"}, {"type": "null"}]
        return result

    return simplify(full)


def _billed_register(provider, registers):
    """The one register whose readings Level 1 shows, or None (SPEC section 3)."""
    for register in registers:
        if (register.label or "").strip().lower().startswith("total"):
            return register
    if len(registers) == 1:
        return registers[0]
    # On KE bills "Import Energy" registers are the customer's export.
    export_word = "import" if provider == "KE" else "export"
    billed = [r for r in registers if r.label and export_word not in r.label.lower()]
    return billed[0] if len(billed) == 1 else None


def _merge_history(rows):
    """One row per month, oldest first. A read value wins over a blank one."""
    months = {}
    for row in rows:
        kept = months.get(row.month)
        if kept is None:
            months[row.month] = row.model_copy(deep=True)
            continue
        for name in ("units", "billed_amount", "payment", "payment_date"):
            if getattr(kept, name) is None:
                setattr(kept, name, getattr(row, name))
        kept.unreadable = [
            cell for cell in dict.fromkeys([*kept.unreadable, *row.unreadable])
            if getattr(kept, cell) is None
        ]
    return [months[month] for month in sorted(months)]


def apply_rules(record: BillRecord) -> BillRecord:
    """Return a copy with the guide and SPEC rules applied. Printed amounts stay as they are."""
    record = record.model_copy(deep=True)
    bill, extras = record.level1, record.extras

    if bill.tariff is not None:
        bill.tariff = bill.tariff.strip() or None  # spaces around the code are not part of it
    bill.charges = [c for c in bill.charges if c.amount != 0]
    bill.taxes = [t for t in bill.taxes if t.amount != 0]
    for charge in bill.charges:
        if charge.type == "subsidy":
            charge.amount = -abs(charge.amount)

    registers = extras.registers
    if registers:
        billed = _billed_register(bill.provider, registers)
        bill.previous_reading = billed.previous_reading if billed else None
        bill.current_reading = billed.current_reading if billed else None
        if len(registers) > 1 and not any(r.label for r in registers):
            bill.units_consumed = None

    late = [p.amount for p in extras.late_payments if p.amount is not None]
    if late:
        bill.payable_after_due_date = max(late)
    elif extras.payable_after_text:
        bill.payable_after_due_date = None

    extras.history = _merge_history(extras.history)
    extras.fuel_adjustments = [f for f in extras.fuel_adjustments if f.amount != 0]
    return record


def _strip_fence(text: str) -> str:
    """Remove a Markdown code fence, if the model added one."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    return text.strip()


def _call(settings: Settings, prompt: str, image_path: Path, schema: dict) -> str:
    try:
        return ask(settings, prompt, image_path, schema)
    except ModelError as exc:
        if exc.status != 400:
            raise
        # The API may refuse a schema as too complex. Send it as text instead.
        print("Schema refused (400). Retrying with the schema in the prompt.")
        text = f"{prompt}\nReply with JSON only, following this schema:\n{json.dumps(schema)}"
        return ask(settings, text, image_path)


def _extract(settings: Settings, image_path: Path, schema: dict) -> BillRecord:
    prompt = PROMPT
    for attempt in (1, 2):
        try:
            reply = _call(settings, prompt, image_path, schema)
        except ModelError as exc:
            raise ReadError(f"{image_path.name}: the model call failed. {exc}") from exc
        try:
            return BillRecord.model_validate_json(_strip_fence(reply))
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5]
            )
            if attempt == 2:
                raise ReadError(f"{image_path.name}: unusable model reply. {problems}") from exc
            prompt = f"{PROMPT}\nYour last reply was rejected: {problems}. Return corrected JSON."


def read_bill(settings: Settings, image_path: Path, use_cache: bool = True) -> BillRecord:
    """Read a bill. The raw reply is cached, so rule changes need no new model call."""
    image_path = Path(image_path)
    if image_path.suffix.lower() not in IMAGE_TYPES:
        raise ReadError(f"{image_path.name}: only PNG and JPG images are supported.")
    try:
        image = image_path.read_bytes()
    except OSError as exc:
        raise ReadError(f"{image_path.name}: cannot open the file. {exc}") from exc

    schema = response_schema()
    key = hashlib.sha256()
    for part in (settings.model_name, PROMPT, json.dumps(schema, sort_keys=True)):
        key.update(part.encode("utf-8") + b"\0")
    key.update(image)
    cache_file = CACHE_DIR / f"{key.hexdigest()}.json"

    record = None
    if use_cache and cache_file.is_file():
        try:
            record = BillRecord.model_validate_json(cache_file.read_text(encoding="utf-8"))
        except ValidationError:
            record = None  # damaged or outdated cache file: read again
    if record is None:
        record = _extract(settings, image_path, schema)
        bill = record.level1
        if (bill.provider, bill.current_bill, bill.payable_within_due_date) == (None, None, None):
            raise ReadError(f"{image_path.name}: no electricity bill could be read in this image.")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(record.model_dump_json(), encoding="utf-8")
    return apply_rules(record)
