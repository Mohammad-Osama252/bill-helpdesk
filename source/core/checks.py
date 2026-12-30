"""The guide's four bill checks (section 7.2) and the case status. No model calls.

The checks only compare values. They never change a printed value.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .schema import BillRecord, Level1

MATCH, MISMATCH, CANT = "Match", "Doesn't match", "Can't check"
READY, REVIEW = "Ready", "Needs review"
TOLERANCE = Decimal("1")  # PKR 1, and 1 unit (SPEC section 8)


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    left_label: str
    left: Optional[Decimal]
    right_label: str
    right: Optional[Decimal]
    note: str  # why it can't be checked, or what staff should look at


def dec(value) -> Optional[Decimal]:
    return None if value is None else Decimal(str(value))


def _compare(name, left_label, left, right_label, right, cant="", mismatch="") -> CheckResult:
    if left is None or right is None:
        return CheckResult(name, CANT, left_label, left, right_label, right, cant)
    if abs(left - right) <= TOLERANCE:
        return CheckResult(name, MATCH, left_label, left, right_label, right, "")
    note = mismatch or "Please review these figures against the bill image."
    return CheckResult(name, MISMATCH, left_label, left, right_label, right, note)


def _missing(**values) -> str:
    names = [name.replace("_", " ") for name, value in values.items() if value is None]
    return f"Not available from the bill: {', '.join(names)}." if names else ""


def check_units(record: BillRecord) -> CheckResult:
    bill = record.level1
    factor = record.extras.multiplying_factor
    factor = Decimal(1) if factor is None else dec(factor)
    previous, current = dec(bill.previous_reading), dec(bill.current_reading)
    computed = None if previous is None or current is None else (current - previous) * factor
    cant = _missing(previous_reading=previous, current_reading=current,
                    units_consumed=bill.units_consumed)
    if (previous is None or current is None) and len(record.extras.registers) > 1:
        cant += " The bill prints several meter registers and no single reading pair."
    label = "Current minus previous reading" + ("" if factor == 1 else f", times MF {factor}")
    return _compare("Units", label, computed, "Units consumed", dec(bill.units_consumed), cant)


def check_charges(record: BillRecord) -> CheckResult:
    bill = record.level1
    lines = sum((dec(c.amount) for c in bill.charges), Decimal(0)) if bill.charges else None
    total = dec(bill.total_charges)
    cant = "No charge lines were read." if not bill.charges else _missing(total_charges=total)
    mismatch = ""
    fpa = sum((dec(c.amount) for c in bill.charges if c.type == "fpa"), Decimal(0))
    if lines is not None and total is not None and fpa and abs(lines - fpa - total) <= TOLERANCE:
        mismatch = ("Without the fuel adjustment (FPA) line the figures agree, so it appears to be "
                    "printed outside the charges total. Please review against the bill image.")
    return _compare("Charges", "Sum of charge lines", lines, "Total charges", total, cant, mismatch)


def check_taxes(record: BillRecord) -> CheckResult:
    bill = record.level1
    lines = sum((dec(t.amount) for t in bill.taxes), Decimal(0)) if bill.taxes else None
    total = dec(bill.total_taxes)
    cant = "No tax breakdown is printed or read." if not bill.taxes else _missing(total_taxes=total)
    return _compare("Taxes", "Sum of tax lines", lines, "Total taxes", total, cant)


def check_current_bill(record: BillRecord) -> CheckResult:
    bill = record.level1
    charges, taxes = dec(bill.total_charges), dec(bill.total_taxes)
    added = None if charges is None or taxes is None else charges + taxes
    cant = _missing(total_charges=charges, total_taxes=taxes, current_bill=bill.current_bill)
    return _compare("Current bill", "Total charges plus total taxes", added,
                    "Current bill", dec(bill.current_bill), cant)


def bill_checks(record: BillRecord) -> list[CheckResult]:
    return [check_units(record), check_charges(record),
            check_taxes(record), check_current_bill(record)]


def case_status(bill: Level1, results: list[CheckResult]) -> tuple[str, list[str]]:
    """The status and the reasons for it. "Can't check" alone does not need review."""
    reasons = [f"{r.name} check does not match." for r in results if r.status == MISMATCH]
    if bill.due_date is None:
        reasons.append("The due date is not available.")
    if bill.payable_within_due_date is None:
        reasons.append("The amount payable by the due date is not available.")
    return (REVIEW if reasons else READY), reasons
