"""Calculated facts for the 12 customer questions (docs/SPEC.md sections 5 and 6).

Python does every calculation and comparison here. The answering step only words
these facts. Each question returns a dict of JSON values with:
  available  False when the bill does not show what the question needs
  notes      sentences the answer must respect (gaps, assumptions, estimates)
Calculations use Decimal and round half up, only at the end.
"""
import calendar
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .checks import TOLERANCE, dec
from .schema import BillRecord

SUMMER, WINTER = (6, 7, 8), (12, 1, 2)


# ---------- numbers and months ----------

def number(value, places=None):
    """A Decimal as int or float for JSON. places=None keeps it as printed."""
    if value is None:
        return None
    value = dec(value)
    if places is not None:
        value = value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return int(value) if value == value.to_integral_value() else float(value)


def shift(month: str, by: int) -> str:
    """shift("2026-01", -1) -> "2025-12"."""
    index = int(month[:4]) * 12 + int(month[5:]) - 1 + by
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def label(month):
    return None if month is None else f"{calendar.month_name[int(month[5:])]} {month[:4]}"


def _labels(months):
    return [label(m) for m in months]


def _average(values):
    return sum(values, Decimal(0)) / len(values) if values else None


def _percent(change, base):
    """Percentage of base, or None when base is 0 or negative."""
    return change / base * 100 if base is not None and base > 0 else None


def _direction(change):
    return "more" if change > 0 else "fewer" if change < 0 else "the same"


def _unavailable(reason, **facts):
    return {"available": False, "reason": reason, "notes": [], **facts}


def _facts(notes=(), **facts):
    return {"available": True, **facts, "notes": [n for n in notes if n]}


class _Bill:
    """The values the questions share."""

    def __init__(self, record: BillRecord):
        self.level1, self.extras = record.level1, record.extras
        self.month = self.level1.bill_month
        self.units = dec(self.level1.units_consumed)
        self.rows = {row.month: row for row in self.extras.history}
        # Up to 12 calendar months before this bill.
        self.previous = [] if self.month is None else [shift(self.month, n) for n in range(-12, 0)]
        self.net_evidence = self._net_evidence()

    def _net_evidence(self):
        # A CR balance alone is not evidence of solar.
        found = [e for e in self.extras.net_metering_evidence
                 if not re.search(r"\bCR\b", e) or re.search(r"net|import|export|solar", e, re.I)]
        found += [f"'{r.label}' meter register" for r in self.extras.registers
                  if r.label and re.search(r"import|export", r.label, re.I)
                  and not any(r.label.lower() in e.lower() for e in found)]
        if self.extras.net_metering_credit:
            found.append("a net-metering credit is printed")
        return found

    def units_in(self, month):
        """Units for a month: this bill's printed units, or the history row."""
        if month == self.month:
            return self.units
        row = self.rows.get(month)
        return None if row is None else dec(row.units)

    def known(self, months):
        """(month, units) for the months that have a figure."""
        return [(m, self.units_in(m)) for m in months if self.units_in(m) is not None]

    def missing(self, months):
        return [m for m in months if self.units_in(m) is None]

    def net_note(self, *values):
        if any(v is not None and v < 0 for v in values):
            return "Some figures are negative (net export), so these are net units."
        return "This is a net-metered connection, so these are net units." if self.net_evidence else ""

    def gap_note(self, months):
        gaps = self.missing(months)
        if not gaps:
            return ""
        return f"Not shown or unreadable, so left out: {', '.join(_labels(gaps))}."


NO_MONTH = "The billing month could not be read, so history months cannot be identified."


# ---------- questions ----------

def q1_connection(bill: _Bill):
    if bill.net_evidence:
        return _facts(connection="net-metered", evidence=bill.net_evidence)
    return _facts(
        ["The conclusion rests on the absence of import/export readings, a net-metering "
         "label and any export credit on the bill."],
        connection="standard", evidence=[])


def q2_highest(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    known = bill.known(bill.previous)
    if not known:
        return _unavailable("The bill shows no units for previous months.",
                            this_month=label(bill.month), this_month_units=number(bill.units))
    top = max(v for _, v in known)
    return _facts(
        [bill.gap_note(bill.previous), bill.net_note(*[v for _, v in known], bill.units)],
        highest_units=number(top),
        highest_months=_labels(m for m, v in known if v == top),
        months_counted=len(known),
        this_month=label(bill.month),
        this_month_units=number(bill.units),
        this_month_is_higher=None if bill.units is None else bill.units > top)


def q3_fuel(bill: _Bill):
    items = [(dec(f.amount), f.month, f.units) for f in bill.extras.fuel_adjustments]
    if not items:
        items = [(dec(c.amount), None, None) for c in bill.level1.charges if c.type == "fpa"]
    if not items:
        return _facts(["The bill shows no fuel adjustment (FPA/FCA)."], has_adjustment=False,
                      adjustments=[])
    notes = ["Any tax on the fuel adjustment is a separate tax and is not included."]
    if any(month is None for _, month, _ in items):
        notes.append("No month is printed for at least one amount. Do not infer it.")
    return _facts(
        notes, has_adjustment=True,
        adjustments=[{"amount": number(a), "for_month": label(m), "units": number(u)}
                     for a, m, u in items],
        total=number(sum((a for a, _, _ in items), Decimal(0))))


MONTH_CODES = [m.upper() for m in calendar.month_abbr[1:]]


def damaged_date(condition: str, due_date):
    """(the damaged print, its date) for a late date such as "01--CT", or None.

    Some LESCO bills lose letters from the month. The date is worked out only if the letters left
    fit one month, and that month puts it within 31 days after the due date.
    """
    found = re.search(r"\b(\d{1,2})-{2,}([A-Z]{1,2})\b", condition, re.I)
    if not found or due_date is None:
        return None
    months = [n for n, code in enumerate(MONTH_CODES, 1) if code.endswith(found[2].upper())]
    if len(months) != 1:
        return None
    due = date.fromisoformat(due_date)
    for year in (due.year, due.year + 1):
        try:
            day = date(year, months[0], int(found[1]))
        except ValueError:
            return None
        if 0 < (day - due).days <= 31:
            return found[0], f"{day.day} {calendar.month_name[day.month]} {day.year}"
    return None


def q4_late(bill: _Bill):
    within = dec(bill.level1.payable_within_due_date)
    printed = [(p.condition, dec(p.amount), dec(p.surcharge)) for p in bill.extras.late_payments]
    if not printed and bill.level1.payable_after_due_date is not None:
        printed = [("after the due date", dec(bill.level1.payable_after_due_date), None)]
    entries, damaged = [], {}
    for condition, amount, surcharge in printed:
        repaired = damaged_date(condition, bill.level1.due_date)
        if repaired:
            damaged[repaired[0]] = repaired[1]
            condition = condition.replace(*repaired)
        source = None if surcharge is None else "printed on the bill"
        if surcharge is None and amount is not None and within is not None and amount >= within:
            surcharge = amount - within
            source = "calculated: late amount minus amount payable by the due date"
        entries.append({"condition": condition, "amount_payable": number(amount),
                        "surcharge": number(surcharge), "surcharge_source": source})
    common = {"due_date": bill.level1.due_date,
              "payable_by_due_date": number(within),
              "late_amounts": entries,
              "wording_printed_instead": bill.extras.payable_after_text}
    if damaged:
        common["dates_printed_unclearly"] = damaged
    if all(e["amount_payable"] is None for e in entries):
        return _unavailable("The bill prints no late payment amount. Do not apply a percentage.",
                            **common)
    return _facts(**common)


def q5_last_year(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    then = shift(bill.month, -12)
    now, before = bill.units, bill.units_in(then)
    common = {"this_month": label(bill.month), "this_month_units": number(now),
              "last_year_month": label(then), "last_year_units": number(before)}
    if now is None or before is None:
        which = label(bill.month) if now is None else label(then)
        return _unavailable(f"Units for {which} are not shown or unreadable.", **common)
    change = now - before
    return _facts(
        [bill.net_note(now, before)], **common,
        comparison=_direction(change),
        difference_units=number(abs(change)),
        difference_percent=number(_percent(abs(change), before), 1))


def q6_average(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    known = bill.known(bill.previous)
    if not known:
        return _unavailable("The bill shows no units for previous months.",
                            this_month_units=number(bill.units))
    average = _average([v for _, v in known])
    change = None if bill.units is None else bill.units - average
    return _facts(
        ["The average excludes this month.", bill.gap_note(bill.previous),
         bill.net_note(*[v for _, v in known], bill.units),
         "This month's units are not available." if bill.units is None else ""],
        average_units=number(average, 1),
        months_counted=len(known),
        from_month=label(known[0][0]), to_month=label(known[-1][0]),
        this_month=label(bill.month), this_month_units=number(bill.units),
        comparison=None if change is None else
        "above average" if change > 0 else "below average" if change < 0 else "equal to average",
        difference_units=None if change is None else number(abs(change), 1),
        difference_percent=None if change is None else number(_percent(abs(change), average), 1))


def q7_seasons(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    latest = {}  # calendar month -> (month, units); later months replace earlier ones
    for month, units in bill.known([*bill.previous, bill.month]):
        latest[int(month[5:])] = (month, units)
    seasons = {}
    for name, members in (("summer", SUMMER), ("winter", WINTER)):
        found = sorted(latest[m] for m in members if m in latest)
        values = [v for _, v in found]
        seasons[name] = {
            "months": [{"month": label(m), "units": number(v)} for m, v in found],
            "total": sum(values, Decimal(0)), "average": _average(values), "count": len(values)}
    summer, winter = seasons["summer"], seasons["winter"]

    def shown(season):
        return {"months_used": season["months"], "total_units": number(season["total"]),
                "monthly_average": number(season["average"], 1)}

    common = {"summer": shown(summer), "winter": shown(winter)}
    if not summer["count"] or not winter["count"]:
        return _unavailable("The bill shows no units for one of the two seasons.", **common)
    complete = summer["count"] == 3 and winter["count"] == 3
    gap = summer["average"] - winter["average"]
    return _facts(
        ["" if complete else "A season is incomplete, so compare monthly averages only.",
         bill.net_note(*[v for _, v in latest.values()])],
        **common,
        higher_season="summer" if gap > 0 else "winter" if gap < 0 else "neither",
        both_seasons_complete=complete,
        total_difference_units=number(abs(summer["total"] - winter["total"])) if complete else None,
        average_difference_units=number(abs(gap), 1))


def q8_payments(bill: _Bill):
    if not bill.extras.history_columns.payment:
        return _unavailable("The bill does not show payments.")
    if bill.month is None:
        return _unavailable(NO_MONTH)
    covered, paid, not_owed, no_payment, short, unmatched, unreadable = ([] for _ in range(7))
    for month in bill.previous:
        row = bill.rows.get(month)
        if row is None:
            continue
        billed, payment = dec(row.billed_amount), dec(row.payment)
        cells = [c for c in ("billed_amount", "payment") if c in row.unreadable]
        if billed is None and payment is None and not cells:
            continue  # the payment table does not cover this month
        covered.append(month)
        entry = {"month": label(month), "billed": number(billed), "paid": number(payment),
                 "payment_date": row.payment_date}
        if "payment" in cells:
            unreadable.append(label(month))
        elif payment is not None and payment > 0:
            paid.append(label(month))
            if row.payment_date and row.payment_date[:7] < month:
                unmatched.append(entry)
            elif billed is not None and billed - payment > TOLERANCE:
                short.append(entry)
        elif billed is not None and billed <= 0:
            not_owed.append(label(month))
        elif billed is not None or (payment is not None and "billed_amount" not in cells):
            no_payment.append(entry)  # a printed 0 counts even if the bill amount is blank
        else:
            unreadable.append(label(month))
    if not covered:
        return _unavailable("The bill shows no payments or billed amounts for previous months.")
    return _facts(
        ["This month's bill is left out.",
         "A payment can be recorded under another month, so say 'no payment is shown against' "
         "and never 'you did not pay'." if no_payment or short or unmatched else "",
         "" if len(covered) == 12 else
         f"The payment table covers only {len(covered)} of the 12 months.",
         "A payment dated before its row's bill month cannot be matched to that bill."
         if unmatched else ""],
        months_covered=len(covered),
        months_showing_a_payment=len(paid),
        months_with_no_payment_shown=no_payment,
        months_paid_short=short,
        payments_that_cannot_be_matched=unmatched,
        months_with_nothing_to_pay=not_owed,
        months_unreadable=unreadable)


def q9_trend(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    end = 0 if bill.units is not None else -1
    months = [shift(bill.month, end + n) for n in (-2, -1, 0)]
    figures = [{"month": label(m), "units": number(bill.units_in(m))} for m in months]
    if bill.missing(months):
        return _unavailable("Units are not shown or unreadable for one of the three months.",
                            months=figures)
    first, middle, last = (bill.units_in(m) for m in months)
    trend = "up" if first < middle < last else "down" if first > middle > last else "mixed"
    change = last - first
    return _facts(
        ["" if end == 0 else
         "This month's units are not available, so the three previous months are used.",
         bill.net_note(first, middle, last)],
        months=figures, trend=trend,
        change_first_to_last="higher" if change > 0 else "lower" if change < 0 else "unchanged",
        change_units=number(abs(change)),
        change_percent=number(_percent(abs(change), first), 1))


def q10_next_month(bill: _Bill):
    if bill.month is None:
        return _unavailable(NO_MONTH)
    target = shift(bill.month, 1)
    last_year = shift(target, -12)
    recent = bill.known([shift(bill.month, n) for n in (-2, -1, 0)])
    earlier = bill.known(bill.previous)
    recent_average = _average([v for _, v in recent])
    basis = bill.units_in(last_year)
    if basis is not None:
        estimate, method = basis, f"the units billed in {label(last_year)}"
    else:
        estimate, method = recent_average, "the average of the recent months with figures"
    if estimate is None:
        return _unavailable("The bill does not show enough units to estimate from.")
    return _facts(
        ["This is an estimate, not a reading.",
         "" if basis is not None else
         f"Units for {label(last_year)} are not available, so the recent average is used.",
         bill.net_note(estimate, *[v for _, v in recent])],
        next_month=label(target),
        estimated_units=number(estimate, 0),
        method=method,
        recent_average_units=number(recent_average, 1),
        recent_months_used=_labels(m for m, _ in recent),
        previous_months_average_units=number(_average([v for _, v in earlier]), 1),
        previous_months_counted=len(earlier))


def q11_set_aside(bill: _Bill):
    current = dec(bill.level1.current_bill)
    common = {"this_bill_amount": number(current), "this_month": label(bill.month)}
    if bill.month is None:
        return _unavailable(NO_MONTH, **common)
    history = []
    for month in bill.previous[1:]:  # the 11 months before this bill
        row = bill.rows.get(month)
        if row is not None and row.billed_amount is not None:
            history.append((month, dec(row.billed_amount)))
    if not history:
        return _unavailable("The bill shows no billed amounts for earlier months, so an annual "
                            "average cannot be worked out.", **common)
    if any(v < 0 for _, v in history) or (current is not None and current < 0):
        return _unavailable("The billed amounts include credit balances, which are not monthly "
                            "costs, so an annual average cannot be worked out.", **common)
    used = history + ([] if current is None else [(bill.month, current)])
    total = sum((v for _, v in used), Decimal(0))
    return _facts(
        ["This is an estimate.",
         "This bill's arrears are excluded. Earlier billed amounts may include arrears or other "
         "items.",
         "" if len(used) == 12 else f"Only {len(used)} months of amounts are shown."],
        **common,
        monthly_set_aside=number(total / len(used), 0),
        months_counted=len(used),
        total_of_months_counted=number(total),
        amounts_used=[{"month": label(m), "amount": number(v)} for m, v in used])


def q12_same_units(bill: _Bill):
    current, units = dec(bill.level1.current_bill), bill.units
    common = {"this_month": label(bill.month), "this_month_units": number(units),
              "this_bill_amount": number(current)}
    if bill.net_evidence:
        return _unavailable("No estimate: this is a net-metered connection, so the bill does not "
                            "follow from units alone.", **common)
    if units is None or units <= 0:
        return _unavailable("No estimate: this bill shows no positive units consumed.", **common)
    if current is None or current <= 0:
        return _unavailable("No estimate: the current bill is not a positive amount.", **common)
    rate = current / units
    before = None
    if bill.month is not None:
        month = shift(bill.month, -1)
        row, past = bill.rows.get(month), bill.units_in(month)
        if past is not None and past > 0:
            before = {"month": label(month), "units": number(past),
                      "estimated_bill": number(past * rate, 0),
                      "amount_billed_then": None if row is None else number(row.billed_amount)}
    return _facts(
        ["This is an estimate: current bill divided by units, including taxes.",
         "Tariff slabs, fixed charges, fuel adjustment and taxes can change. Arrears are excluded.",
         "Give both readings of 'last month', leading with the units on this bill."
         if before else "Units for the previous calendar month are not available."],
        **common,
        rate_per_unit=number(rate, 2),
        same_units_as_this_bill={"units": number(units), "estimated_bill": number(current, 0)},
        same_units_as_previous_month=before)


QUESTIONS = {
    "Q1": q1_connection, "Q2": q2_highest, "Q3": q3_fuel, "Q4": q4_late,
    "Q5": q5_last_year, "Q6": q6_average, "Q7": q7_seasons, "Q8": q8_payments,
    "Q9": q9_trend, "Q10": q10_next_month, "Q11": q11_set_aside, "Q12": q12_same_units,
}


def build_facts(record: BillRecord) -> dict:
    """{"Q1": {...}, ..., "Q12": {...}} for one bill. The record is not changed."""
    bill = _Bill(record)
    return {question_id: build(bill) for question_id, build in QUESTIONS.items()}
