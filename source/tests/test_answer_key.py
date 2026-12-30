"""Checks the answer key against the schema and against itself.

The expected results below were worked out by hand from the bill images.
A transcription slip in a charge, tax, reading or total should break one of them.
"""
import json
import re
import unittest
from decimal import Decimal
from pathlib import Path

from core.schema import BillRecord, level1_json

KEY = Path(__file__).parent / "answer_key"

# units, charges, taxes, current bill: True = match, False = differs, None = can't check
EXPECTED = {
    "IESCO_0004": (True, False, None, True),  # FPA sits outside the printed net charges
    "KESC_0004": (None, True, True, True),    # peak/off-peak, no total reading pair
    "KESC_0008": (True, True, True, True),
    "LESCO_0005": (None, True, None, True),   # four unlabelled registers
    "LESCO_0006": (True, True, None, True),
}


def dec(value):
    return Decimal(str(value))


def near(a, b):
    return abs(a - b) <= 1


def checks(record):
    v = record.level1
    mf = record.extras.multiplying_factor or 1
    units = charges = taxes = current = None
    if None not in (v.previous_reading, v.current_reading, v.units_consumed):
        units = near((dec(v.current_reading) - dec(v.previous_reading)) * dec(mf), dec(v.units_consumed))
    if v.charges and v.total_charges is not None:
        charges = near(sum(dec(c.amount) for c in v.charges), dec(v.total_charges))
    if v.taxes and v.total_taxes is not None:
        taxes = near(sum(dec(t.amount) for t in v.taxes), dec(v.total_taxes))
    if None not in (v.total_charges, v.total_taxes, v.current_bill):
        current = near(dec(v.total_charges) + dec(v.total_taxes), dec(v.current_bill))
    return units, charges, taxes, current


def load(bill_id):
    return BillRecord.model_validate_json((KEY / f"{bill_id}.json").read_text(encoding="utf-8"))


class AnswerKey(unittest.TestCase):
    def test_five_files(self):
        self.assertEqual(sorted(p.stem for p in KEY.glob("*.json")), sorted(EXPECTED))

    def test_hand_worked_checks(self):
        for bill_id, expected in EXPECTED.items():
            with self.subTest(bill_id):
                self.assertEqual(checks(load(bill_id)), expected)

    def test_register_arithmetic(self):
        for bill_id in EXPECTED:
            for r in load(bill_id).extras.registers:
                if r.units is not None:
                    with self.subTest(bill_id, label=r.label):
                        self.assertTrue(near(dec(r.current_reading) - dec(r.previous_reading), dec(r.units)))

    def test_history_order(self):
        for bill_id in EXPECTED:
            with self.subTest(bill_id):
                months = [h.month for h in load(bill_id).extras.history]
                self.assertEqual(months, sorted(set(months)))
                self.assertGreaterEqual(len(months), 12)

    def test_level1_json(self):
        for bill_id in EXPECTED:
            with self.subTest(bill_id):
                text = level1_json(load(bill_id).level1)
                self.assertNotIn("\n", text)
                self.assertEqual(len(json.loads(text)), 18)
                self.assertIsNone(re.search(r"\d{10,}", text))


if __name__ == "__main__":
    unittest.main()
