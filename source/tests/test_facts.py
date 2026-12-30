"""Checks and calculations, against numbers worked out by hand from the answer key."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from core.checks import CANT, MATCH, MISMATCH, READY, REVIEW, bill_checks, case_status
from core.facts import build_facts, number, shift
from core.schema import BillRecord

KEY = Path(__file__).parent / "answer_key"
Y, N, C = MATCH, MISMATCH, CANT


def load(bill_id):
    return BillRecord.model_validate_json((KEY / f"{bill_id}.json").read_text(encoding="utf-8"))


def months(entries):
    return [e["month"] for e in entries]


class Checks(unittest.TestCase):
    EXPECTED = {  # units, charges, taxes, current bill; status
        "IESCO_0004": ((Y, N, C, Y), REVIEW),
        "KESC_0004": ((C, Y, Y, Y), READY),
        "KESC_0008": ((Y, Y, Y, Y), READY),
        "LESCO_0005": ((C, Y, C, Y), READY),
        "LESCO_0006": ((Y, Y, C, Y), READY),
    }

    def test_all_bills(self):
        for bill_id, (statuses, status) in self.EXPECTED.items():
            with self.subTest(bill_id):
                record = load(bill_id)
                results = bill_checks(record)
                self.assertEqual(tuple(r.status for r in results), statuses)
                self.assertEqual(case_status(record.level1, results)[0], status)
                self.assertTrue(all(r.note for r in results if r.status != Y))

    def test_fpa_outside_total_is_explained_not_forced(self):
        charges = bill_checks(load("IESCO_0004"))[1]
        self.assertEqual((charges.left, charges.right), (Decimal(3037), Decimal(2770)))
        self.assertIn("FPA", charges.note)

    def test_tolerance_and_multiplying_factor(self):
        record = load("KESC_0008")
        record.level1.units_consumed = 152
        self.assertEqual(bill_checks(record)[0].status, Y)
        record.level1.units_consumed = 153
        self.assertEqual(bill_checks(record)[0].status, N)
        record.level1.units_consumed = 302
        record.extras.multiplying_factor = 2
        self.assertEqual(bill_checks(record)[0].status, Y)

    def test_missing_due_date_needs_review(self):
        record = load("KESC_0008")
        record.level1.due_date = None
        self.assertEqual(case_status(record.level1, bill_checks(record))[0], REVIEW)


class Numbers(unittest.TestCase):
    def test_round_half_up_and_months(self):
        self.assertEqual(number(Decimal("2.5"), 0), 3)
        self.assertEqual(number(Decimal("118.45"), 1), 118.5)
        self.assertEqual(shift("2026-01", -1), "2025-12")
        self.assertEqual(shift("2026-12", 1), "2027-01")


class Iesco(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = build_facts(load("IESCO_0004"))

    def test_usage(self):
        f = self.f
        self.assertEqual(f["Q1"]["connection"], "standard")
        self.assertEqual((f["Q2"]["highest_units"], f["Q2"]["highest_months"]), (197, ["June 2026"]))
        self.assertEqual((f["Q5"]["difference_units"], f["Q5"]["difference_percent"]), (138, 690))
        self.assertEqual((f["Q6"]["average_units"], f["Q6"]["months_counted"],
                          f["Q6"]["difference_units"], f["Q6"]["difference_percent"]),
                         (118.4, 12, 39.6, 33.4))
        self.assertEqual((f["Q7"]["summer"]["total_units"], f["Q7"]["winter"]["total_units"],
                          f["Q7"]["total_difference_units"], f["Q7"]["average_difference_units"]),
                         (354, 323, 31, 10.3))
        self.assertEqual((f["Q9"]["trend"], f["Q9"]["change_units"], f["Q9"]["change_percent"]),
                         ("mixed", 48, 43.6))
        self.assertEqual((f["Q10"]["next_month"], f["Q10"]["estimated_units"],
                          f["Q10"]["recent_average_units"]), ("October 2026", 163, 105))

    def test_money(self):
        f = self.f
        self.assertEqual((f["Q3"]["total"], f["Q3"]["adjustments"][0]["for_month"]),
                         (267, "July 2026"))
        self.assertEqual([(e["amount_payable"], e["surcharge"]) for e in f["Q4"]["late_amounts"]],
                         [(3674, 139), (3812, 277)])
        self.assertEqual(f["Q8"]["months_showing_a_payment"], 11)
        self.assertEqual(months(f["Q8"]["months_with_no_payment_shown"]), ["July 2026"])
        self.assertEqual((f["Q11"]["total_of_months_counted"], f["Q11"]["monthly_set_aside"]),
                         (26043, 2170))
        self.assertEqual(f["Q12"]["rate_per_unit"], 20.68)
        before = f["Q12"]["same_units_as_previous_month"]
        self.assertEqual((before["units"], before["estimated_bill"], before["amount_billed_then"]),
                         (47, 972, 3198))


class OtherBills(unittest.TestCase):
    def test_ke_standard(self):
        f = build_facts(load("KESC_0008"))
        self.assertEqual((f["Q5"]["comparison"], f["Q5"]["difference_percent"]), ("more", 7.1))
        self.assertEqual((f["Q8"]["months_covered"], f["Q8"]["months_with_no_payment_shown"],
                          f["Q8"]["months_paid_short"]), (3, [], []))
        self.assertEqual((f["Q11"]["months_counted"], f["Q11"]["monthly_set_aside"]), (4, 2893))
        self.assertEqual(f["Q12"]["rate_per_unit"], 22.72)
        self.assertEqual(f["Q12"]["same_units_as_previous_month"]["estimated_bill"], 2612)

    def test_ke_net_metered(self):
        f = build_facts(load("KESC_0004"))
        self.assertEqual(f["Q1"]["connection"], "net-metered")
        self.assertEqual(len(f["Q8"]["payments_that_cannot_be_matched"]), 3)
        self.assertFalse(f["Q12"]["available"])

    def test_lesco_credit_bill(self):
        f = build_facts(load("LESCO_0005"))
        self.assertEqual(f["Q1"]["connection"], "net-metered")
        self.assertFalse(f["Q4"]["available"])
        self.assertEqual(f["Q4"]["wording_printed_instead"], "NOT TO BE PAID")
        self.assertFalse(f["Q5"]["available"])
        self.assertEqual(len(f["Q8"]["months_with_nothing_to_pay"]), 12)
        self.assertEqual(f["Q9"]["months"][-1]["month"], "June 2026")
        self.assertFalse(f["Q11"]["available"])

    def test_lesco_blank_payments(self):
        f = build_facts(load("LESCO_0006"))
        self.assertEqual(f["Q8"]["months_showing_a_payment"], 6)
        self.assertEqual(months(f["Q8"]["months_with_no_payment_shown"]),
                         ["October 2025", "December 2025", "February 2026",
                          "April 2026", "June 2026", "July 2026"])


class Gaps(unittest.TestCase):
    def test_cr_balance_alone_is_not_solar(self):
        record = load("KESC_0008")
        record.extras.net_metering_evidence = ["CR balance on amount payable"]
        self.assertEqual(build_facts(record)["Q1"]["connection"], "standard")

    def test_zero_payment_without_bill_amount_is_reported(self):
        record = load("KESC_0008")
        row = record.extras.history[-2]
        row.billed_amount, row.payment, row.payment_date = None, 0, None
        payments = build_facts(record)["Q8"]
        self.assertEqual(months(payments["months_with_no_payment_shown"]), ["March 2026"])
        self.assertEqual(payments["months_unreadable"], [])

    def test_empty_bill_is_unavailable_not_an_error(self):
        record = load("KESC_0008")
        for name in ("bill_month", "units_consumed", "current_bill", "payable_within_due_date",
                     "payable_after_due_date"):
            setattr(record.level1, name, None)
        record.extras.history, record.extras.late_payments = [], []
        facts = build_facts(record)
        self.assertEqual(len(facts), 12)
        for question_id in ("Q2", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12"):
            with self.subTest(question_id):
                self.assertFalse(facts[question_id]["available"])

    def test_facts_are_json_and_record_is_unchanged(self):
        for path in KEY.glob("*.json"):
            with self.subTest(path.stem):
                record = load(path.stem)
                json.dumps(build_facts(record))
                self.assertEqual(record, load(path.stem))


if __name__ == "__main__":
    unittest.main()
