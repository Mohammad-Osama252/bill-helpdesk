"""Plain answers built in code from the facts, one function per question.

They are the reference draft sent to the model, and the answer that is used when
the model's wording fails a check (SPEC section 7). No model calls here.
"""
from datetime import date


def num(value) -> str:
    """1234 -> "1,234", 13564.05 -> "13,564.05"."""
    if isinstance(value, int):
        return f"{value:,}"
    text = f"{value:,.2f}"
    return text[:-1] if text.endswith("0") else text


def money(value) -> str:
    if value is None:
        return "not shown"
    if value < 0:
        return f"a credit of PKR {num(-value)}"
    if isinstance(value, float):
        return f"PKR {value:,.2f}"
    return f"PKR {num(value)}"


def units(value) -> str:
    return f"{num(value)} unit" if abs(value) == 1 else f"{num(value)} units"


def day(value) -> str:
    if value is None:
        return "not shown"
    d = date.fromisoformat(value)
    return f"{d.day} {d:%B %Y}"


def join(items) -> str:
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def _notes(f, *skip) -> str:
    """The notes written for a customer, without those addressed to the writer."""
    hidden = ("Do not ", "Give both", "A payment can be recorded", *skip)
    return "".join(f" {n}" for n in f["notes"] if not n.startswith(hidden) and "Do not " not in n)


def _no(f) -> str:
    return f["reason"].replace(" Do not apply a percentage.", "")


def q1(f):
    if f["connection"] == "net-metered":
        return ("This is a net-metered (solar) connection. The bill shows: "
                f"{'; '.join(f['evidence'])}.")
    return ("This is a standard connection. The bill prints no import/export readings, no "
            "net-metering label and no credit for exported units, so the conclusion rests on "
            "their absence.")


def q2(f):
    now = f.get("this_month_units")
    if not f["available"]:
        extra = "" if now is None else f" This month ({f['this_month']}) shows {units(now)}."
        return _no(f) + extra
    top = (f"{join(f['highest_months'])}, with {units(f['highest_units'])}")
    if f["this_month_is_higher"]:
        text = (f"This month, {f['this_month']}, is the highest with {units(now)}. The highest "
                f"of the previous months was {top}.")
    else:
        text = f"The highest of the previous months was {top}."
        if now is not None:
            text += f" This month ({f['this_month']}) shows {units(now)}."
    return text + f" Previous months counted: {f['months_counted']}." + _notes(f)


def q3(f):
    if not f["has_adjustment"]:
        return "The bill shows no fuel adjustment (FPA/FCA)."
    parts = []
    for a in f["adjustments"]:
        part = money(a["amount"])
        part += f" for {a['for_month']}" if a["for_month"] else " (no month is printed for it)"
        if a["units"] is not None:
            part += f" on {units(a['units'])}"
        parts.append(part)
    text = f"The fuel adjustment (FPA/FCA) on this bill is {join(parts)}."
    if len(parts) > 1:
        text += f" The total is {money(f['total'])}."
    return text + " Any tax on the fuel adjustment is charged separately and is not included."


def q4(f):
    due = f"The due date is {day(f['due_date'])} and the amount payable by then is " \
          f"{money(f['payable_by_due_date'])}."
    if not f["available"]:
        wording = f["wording_printed_instead"]
        extra = f' It prints "{wording}" instead.' if wording else ""
        return f"The bill prints no late payment amount.{extra} {due}"
    parts = []
    for e in f["late_amounts"]:
        if e["amount_payable"] is None:
            continue
        part = f"{e['condition']}: {money(e['amount_payable'])}"
        if e["surcharge"] is not None:
            how = " as calculated from the amounts" if e["surcharge_source"].startswith(
                "calculated") else ""
            part += f", a surcharge of {money(e['surcharge'])}{how}"
        parts.append(part)
    unclear = "".join(f' The bill prints this date unclearly as "{printed}"; it is read as {day}.'
                      for printed, day in f.get("dates_printed_unclearly", {}).items())
    return f"{due} If paid late, {'; '.join(parts)}.{unclear}"


def q5(f):
    if not f["available"]:
        return _no(f)
    now, then = f["this_month_units"], f["last_year_units"]
    figures = (f"This month ({f['this_month']}) shows {units(now)} and "
               f"{f['last_year_month']} shows {units(then)}.")
    if f["comparison"] == "the same":
        return f"You are using the same number of units. {figures}" + _notes(f)
    lead = "Yes, you are using more." if f["comparison"] == "more" else "No, you are using fewer."
    percent = f["difference_percent"]
    extra = "" if percent is None else f" ({num(percent)}% of last year's figure)"
    return (f"{lead} {figures} That is {units(f['difference_units'])} "
            f"{f['comparison']}{extra}." + _notes(f))


def q6(f):
    now = f.get("this_month_units")
    if not f["available"]:
        return _no(f) + ("" if now is None else f" This month shows {units(now)}.")
    text = (f"Your average is {units(f['average_units'])} a month over "
            f"{f['months_counted']} previous months ({f['from_month']} to {f['to_month']}).")
    if now is not None:
        text += f" This month ({f['this_month']}) shows {units(now)}"
        if f["comparison"] == "equal to average":
            text += ", equal to the average."
        else:
            percent = f["difference_percent"]
            extra = "" if percent is None else f" ({num(percent)}%)"
            text += f", {units(f['difference_units'])}{extra} {f['comparison']}."
    return text + _notes(f)


def _season(name, s):
    if not s["months_used"]:
        return f"{name}: no months with units."
    listed = ", ".join(f"{m['month']} {num(m['units'])}" for m in s["months_used"])
    return (f"{name} ({listed}): total {units(s['total_units'])}, "
            f"average {units(s['monthly_average'])} a month.")


def q7(f):
    figures = f"{_season('Summer', f['summer'])} {_season('Winter', f['winter'])}"
    if not f["available"]:
        return f"{_no(f)} {figures}"
    higher = f["higher_season"]
    gap = f["average_difference_units"]
    if higher == "neither":
        lead = "Summer and winter use is the same on average."
    else:
        other = "winter" if higher == "summer" else "summer"
        lead = f"You use more in {higher} than in {other}: {units(gap)} more a month on average"
        if f["both_seasons_complete"]:
            lead += f", {units(f['total_difference_units'])} more over the 3 months"
        lead += "."
    return f"{lead} {figures}" + _notes(f)


def q8(f):
    if not f["available"]:
        return _no(f)
    gaps = f["months_with_no_payment_shown"]
    open_items = (gaps or f["months_paid_short"] or f["payments_that_cannot_be_matched"]
                  or f["months_unreadable"])
    lead = ""
    if gaps or f["months_paid_short"]:
        lead = "Not every bill shows a full payment against it. "
    elif not open_items and f["months_showing_a_payment"]:
        lead = "Yes, the months shown have their payments. "
    text = (f"{lead}The bill covers {f['months_covered']} previous months of payments and shows a "
            f"payment in {f['months_showing_a_payment']} of them. This month's bill is left out.")
    if gaps:
        listed = join(f"{e['month']} (billed {money(e['billed'])})" for e in gaps)
        text += f" No payment is shown against {listed}."
    if f["months_paid_short"]:
        listed = join(f"{e['month']} (billed {money(e['billed'])}, paid {money(e['paid'])})"
                      for e in f["months_paid_short"])
        text += f" The payment shown is less than the bill for {listed}."
    if f["payments_that_cannot_be_matched"]:
        listed = join(f"{e['month']} ({money(e['paid'])} dated {day(e['payment_date'])})"
                      for e in f["payments_that_cannot_be_matched"])
        text += (f" These payments are dated before their row's month, so they cannot be "
                 f"matched to that bill: {listed}.")
    if f["months_with_nothing_to_pay"]:
        listed = join(f["months_with_nothing_to_pay"])
        text += f" Nothing was due for {listed}."
    if f["months_unreadable"]:
        text += f" The entry could not be read for {join(f['months_unreadable'])}."
    if gaps or f["months_paid_short"] or f["payments_that_cannot_be_matched"]:
        text += " A payment can be recorded under another month, so please check before concluding."
    return text


def _figures(months):
    return ", ".join(
        f"{m['month']}: {'not shown' if m['units'] is None else num(m['units'])}" for m in months)


def q9(f):
    if not f["available"]:
        return f"{_no(f)} ({_figures(f['months'])})." if "months" in f else _no(f)
    lead = {"up": "Your units have gone up", "down": "Your units have gone down",
            "mixed": "The trend is mixed"}[f["trend"]]
    text = f"{lead} over the last 3 months ({_figures(f['months'])})."
    if f["change_first_to_last"] == "unchanged":
        text += " The last figure equals the first."
    else:
        percent = f["change_percent"]
        extra = "" if percent is None else f" ({num(percent)}%)"
        text += (f" From first to last it is {units(f['change_units'])}{extra} "
                 f"{f['change_first_to_last']}.")
    return text + _notes(f)


def q10(f):
    if not f["available"]:
        return _no(f)
    text = (f"Estimate for {f['next_month']}: about {units(f['estimated_units'])}, based on "
            f"{f['method']}.")
    if f["recent_average_units"] is not None:
        text += (f" For comparison, the average of {join(f['recent_months_used'])} is "
                 f"{units(f['recent_average_units'])}")
        if f["previous_months_average_units"] is not None:
            text += (f", and the average of {f['previous_months_counted']} previous months is "
                     f"{units(f['previous_months_average_units'])}")
        text += "."
    return text + _notes(f, "This is an estimate")


def q11(f):
    if not f["available"]:
        now = f["this_bill_amount"]
        extra = "" if now is None else f" This month's bill is {money(now)}."
        return _no(f) + extra
    return (f"Set aside about {money(f['monthly_set_aside'])} a month. This is an estimate: "
            f"{money(f['total_of_months_counted'])} billed over {f['months_counted']} months "
            f"(this bill and earlier months), divided by {f['months_counted']}."
            + _notes(f, "This is an estimate"))


def q12(f):
    if not f["available"]:
        return _no(f)
    same = f["same_units_as_this_bill"]
    text = (f"Estimate: if you use the same {units(same['units'])} as on this bill, expect about "
            f"{money(same['estimated_bill'])}. That uses {money(f['rate_per_unit'])} per unit, "
            f"the current bill of {money(f['this_bill_amount'])} divided by "
            f"{units(f['this_month_units'])}, including taxes.")
    before = f["same_units_as_previous_month"]
    if before:
        text += (f" If by 'last month' you mean {before['month']} ({units(before['units'])}), "
                 f"the estimate is about {money(before['estimated_bill'])}")
        if before["amount_billed_then"] is not None:
            text += f"; the amount billed then was {money(before['amount_billed_then'])}"
        text += "."
    else:
        text += " Units for the previous calendar month are not available."
    return text + (" Tariff slabs, fixed charges, fuel adjustment and taxes can change, and "
                   "arrears are excluded.")


PLAIN = {f"Q{n}": build for n, build in
         enumerate((q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, q11, q12), start=1)}


def plain_answer(question_id: str, facts: dict) -> str:
    return PLAIN[question_id](facts)
