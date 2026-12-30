"""Data shapes shared by bill reading, checks, answers, the CSVs and the app.

Level1 is the guide's JSON (section 5.1) and nothing else.
Extras is kept internally for the questions and is never written to level1.csv.
Every field is required (no defaults), so a reader must state null or [] itself.
"""
import json
import re
from datetime import date
from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, field_validator

Number = Union[int, float]
ChargeType = Literal["energy", "fixed", "fpa", "quarterly_adjustment",
                     "surcharge", "meter_rent", "subsidy", "other"]
TaxType = Literal["gst", "electricity_duty", "income_tax", "municipal_tax", "other_tax"]
HistoryCell = Literal["units", "billed_amount", "payment"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _month(value: Optional[str]) -> Optional[str]:
    if value is not None and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise ValueError("month must be YYYY-MM")
    return value


def _day(value: Optional[str]) -> Optional[str]:
    if value is not None:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("date must be YYYY-MM-DD")
        date.fromisoformat(value)
    return value


class Charge(Strict):
    type: ChargeType
    amount: Number


class Tax(Strict):
    type: TaxType
    amount: Number


class Level1(Strict):
    """Field order here is the order written to level1.csv."""
    provider: Optional[Literal["KE", "LESCO", "IESCO"]]
    tariff: Optional[str]
    sanctioned_load_kw: Optional[Number]
    bill_month: Optional[str]
    reading_date: Optional[str]
    issue_date: Optional[str]
    due_date: Optional[str]
    previous_reading: Optional[Number]
    current_reading: Optional[Number]
    units_consumed: Optional[Number]
    charges: list[Charge]
    total_charges: Optional[Number]
    taxes: list[Tax]
    total_taxes: Optional[Number]
    current_bill: Optional[Number]
    arrears: Optional[Number]
    payable_within_due_date: Optional[Number]
    payable_after_due_date: Optional[Number]

    _check_month = field_validator("bill_month")(_month)
    _check_days = field_validator("reading_date", "issue_date", "due_date")(_day)


class HistoryRow(Strict):
    month: str
    units: Optional[Number]
    billed_amount: Optional[Number]
    payment: Optional[Number]
    payment_date: Optional[str]
    unreadable: list[HistoryCell]  # printed but not legible; blank cells are not listed

    _check_month = field_validator("month")(_month)
    _check_day = field_validator("payment_date")(_day)


class HistoryColumns(Strict):
    """Which columns the bill prints at all, even if every cell is blank."""
    units: bool
    billed_amount: bool
    payment: bool


class Register(Strict):
    label: Optional[str]  # as printed, null if the row has no label
    previous_reading: Optional[Number]
    current_reading: Optional[Number]
    units: Optional[Number]


class FuelAdjustment(Strict):
    amount: Number
    month: Optional[str]  # only if printed, in English or Urdu
    units: Optional[Number]

    _check_month = field_validator("month")(_month)


class LatePayment(Strict):
    condition: str  # the printed date range or wording
    amount: Optional[Number]
    surcharge: Optional[Number]  # only if printed


class Extras(Strict):
    multiplying_factor: Optional[Number]
    registers: list[Register]
    history_columns: HistoryColumns
    history: list[HistoryRow]  # all printed months, oldest first, merged by month
    fuel_adjustments: list[FuelAdjustment]
    late_payments: list[LatePayment]
    payable_after_text: Optional[str]  # wording printed instead of an amount
    net_metering_evidence: list[str]
    net_metering_credit: Optional[Number]


class BillRecord(Strict):
    level1: Level1
    extras: Extras


def _tidy(value):
    """3375.0 -> 3375. No other value changes."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {key: _tidy(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_tidy(item) for item in value]
    return value


def level1_json(level1: Level1) -> str:
    """One-line JSON for the level1.csv cell."""
    return json.dumps(_tidy(level1.model_dump()), separators=(",", ":"), ensure_ascii=False)
