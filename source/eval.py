"""Compare what the reader extracts from the training bills with the answer key.

Run from the repo root:
    python source/eval.py                   all 5 training bills (uses the cache)
    python source/eval.py KESC_0008         one bill
    python source/eval.py --fresh           ignore the cache and call the model again
"""
import argparse
import sys
from pathlib import Path

from core.config import SOURCE_DIR, ConfigError, load_settings
from core.reader import ReadError, read_bill
from core.schema import BillRecord

KEY_DIR = SOURCE_DIR / "tests" / "answer_key"
BILL_DIR = SOURCE_DIR.parent / "data" / "train" / "bills"


def _same(a, b):
    if isinstance(a, str) and isinstance(b, str):
        return " ".join(a.split()) == " ".join(b.split())
    return a == b


def level1_diffs(expected, actual):
    """One line per wrong field. Line order in charges and taxes is ignored."""
    want, got = expected.level1.model_dump(), actual.level1.model_dump()
    lines = []
    for name, value in want.items():
        found = got[name]
        if name in ("charges", "taxes"):
            def order(items):
                return sorted((i["type"], i["amount"]) for i in items)
            value, found = order(value), order(found)
        if not _same(value, found):
            lines.append(f"{name}: expected {value!r}, got {found!r}")
    return lines


def extras_diffs(expected, actual):
    """Differences in the internal data the questions use."""
    want, got = expected.extras, actual.extras
    lines = []

    def check(label, a, b):
        if a != b:
            lines.append(f"{label}: expected {a!r}, got {b!r}")

    check("multiplying_factor", want.multiplying_factor, got.multiplying_factor)
    check("history_columns", want.history_columns.model_dump(), got.history_columns.model_dump())

    wanted = {row.month: row for row in want.history}
    found = {row.month: row for row in got.history}
    for month in sorted(wanted.keys() | found.keys()):
        if month not in found:
            lines.append(f"history {month}: missing")
        elif month not in wanted:
            lines.append(f"history {month}: not in the answer key")
        else:
            a, b = wanted[month], found[month]
            for name in ("units", "billed_amount", "payment", "payment_date"):
                check(f"history {month} {name}", getattr(a, name), getattr(b, name))
            check(f"history {month} unreadable", sorted(a.unreadable), sorted(b.unreadable))

    def registers(items):
        return [(r.previous_reading, r.current_reading, r.units) for r in items]

    def fuel(items):
        return [(f.amount, f.month, f.units) for f in items]

    def late(items):
        return [(p.amount, p.surcharge) for p in items]

    check("registers", registers(want.registers), registers(got.registers))
    check("fuel_adjustments", fuel(want.fuel_adjustments), fuel(got.fuel_adjustments))
    check("late_payments (amount, surcharge)", late(want.late_payments), late(got.late_payments))
    check("payable_after_text", (want.payable_after_text or "").upper(),
          (got.payable_after_text or "").upper())
    check("net-metered", bool(want.net_metering_evidence), bool(got.net_metering_evidence))
    check("net_metering_credit", want.net_metering_credit, got.net_metering_credit)
    return lines


def find_image(folder: Path, bill_id: str):
    for suffix in (".png", ".jpg", ".jpeg"):
        path = folder / f"{bill_id}{suffix}"
        if path.is_file():
            return path
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Score the reader on the training bills.")
    parser.add_argument("bill_ids", nargs="*", help="default: every bill in the answer key")
    parser.add_argument("--fresh", action="store_true", help="ignore cached model replies")
    args = parser.parse_args()
    try:
        settings = load_settings()
    except ConfigError as exc:
        print(exc)
        return 1

    bill_ids = args.bill_ids or sorted(p.stem for p in KEY_DIR.glob("*.json"))
    correct = total = failed = 0
    for bill_id in bill_ids:
        key_file, image = KEY_DIR / f"{bill_id}.json", find_image(BILL_DIR, bill_id)
        if not key_file.is_file() or image is None:
            print(f"\n{bill_id}: no answer key or no image in {BILL_DIR}")
            failed += 1
            continue
        expected = BillRecord.model_validate_json(key_file.read_text(encoding="utf-8"))
        try:
            actual = read_bill(settings, image, use_cache=not args.fresh)
        except ReadError as exc:
            print(f"\n{bill_id}: {exc}")
            failed += 1
            continue
        first, second = level1_diffs(expected, actual), extras_diffs(expected, actual)
        fields = len(expected.level1.model_dump())
        correct, total = correct + fields - len(first), total + fields
        print(f"\n{bill_id}: Level 1 {fields - len(first)}/{fields}, other differences {len(second)}")
        for line in first:
            print(f"  L1    {line}")
        for line in second:
            print(f"  extra {line}")

    if total:
        print(f"\nLevel 1 fields matching the answer key: {correct}/{total}")
    if failed:
        print(f"Bills not scored: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
