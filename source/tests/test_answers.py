"""Answer wording and its checks, with a stand-in for the model. No API key needed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import answer
from core.answer import FALLBACK, AnswerError, answer_bill, ask_about_bill, load_questions
from core.config import Settings
from core.facts import damaged_date
from core.llm import ModelError
from core.privacy import find_identifiers
from core.schema import BillRecord

KEY = Path(__file__).parent / "answer_key"
SETTINGS = Settings("test-key", "test-model")


def load(bill_id):
    return BillRecord.model_validate_json((KEY / f"{bill_id}.json").read_text(encoding="utf-8"))


def reply(texts):
    return json.dumps({"answers": [{"question_id": q, "answer": t} for q, t in texts.items()]})


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher = mock.patch.object(answer, "CACHE_DIR", Path(folder.name) / "cache")
        patcher.start()
        self.addCleanup(patcher.stop)

    def drafts(self, bill_id):
        return {a.question_id: a.text for a in answer_bill(None, load(bill_id))}


class Plain(Base):
    def test_every_bill_gets_twelve_answers_that_pass_the_checks(self):
        for path in KEY.glob("*.json"):
            drafts = self.drafts(path.stem)
            self.assertEqual(len(drafts), 12)
            with mock.patch.object(answer, "ask", return_value=reply(drafts)):
                for item in answer_bill(SETTINGS, load(path.stem), use_cache=False):
                    with self.subTest(path.stem, question=item.question_id):
                        self.assertEqual((item.source, item.problem), ("model", ""))

    def test_figures_in_plain_answers(self):
        drafts = self.drafts("IESCO_0004")
        for question_id, expected in {
            "Q2": "June 2026, with 197 units", "Q3": "PKR 267 for July 2026",
            "Q4": "PKR 3,812", "Q6": "118.4 units", "Q8": "No payment is shown against July 2026",
            "Q11": "PKR 2,170", "Q12": "PKR 972",
        }.items():
            with self.subTest(question_id):
                self.assertIn(expected, drafts[question_id])

    def test_missing_values_are_stated(self):
        drafts = self.drafts("LESCO_0005")
        self.assertIn("NOT TO BE PAID", drafts["Q4"])
        self.assertIn("a credit of PKR 54,770", drafts["Q4"])


class Wording(Base):
    def run_with(self, question_id, text):
        texts = self.drafts("IESCO_0004") | {question_id: text}
        with mock.patch.object(answer, "ask", return_value=reply(texts)):
            answers = answer_bill(SETTINGS, load("IESCO_0004"), use_cache=False)
        return {a.question_id: a for a in answers}[question_id]

    def test_bad_wording_falls_back(self):
        for question_id, text in {
            "Q2": "June 2026 was highest, with 198 units.",      # wrong number
            "Q6": "Your usage is above average.",               # headline left out
            "Q8": "You did not pay July 2026. 11 months paid.",  # accusation
            "Q11": "Set aside PKR 2,170 a month.",              # not labelled an estimate
            "Q5": "",
        }.items():
            with self.subTest(question_id):
                result = self.run_with(question_id, text)
                self.assertEqual(result.source, "built-in")
                self.assertTrue(result.problem)
                self.assertEqual(result.text, self.drafts("IESCO_0004")[question_id])

    def test_good_rewording_is_kept(self):
        text = "Your fuel adjustment is PKR 267.00, for July 2026."
        self.assertEqual(self.run_with("Q3", text).text, text)

    def test_reply_is_cached(self):
        texts = reply(self.drafts("KESC_0008"))
        with mock.patch.object(answer, "ask", return_value=texts) as ask:
            answer_bill(SETTINGS, load("KESC_0008"))
            answer_bill(SETTINGS, load("KESC_0008"))
        self.assertEqual(ask.call_count, 1)

    def test_unusable_reply_twice_uses_plain_answers(self):
        with mock.patch.object(answer, "ask", return_value="not json") as ask:
            answers = answer_bill(SETTINGS, load("KESC_0008"))
        self.assertEqual(ask.call_count, 2)
        self.assertEqual({a.source for a in answers}, {"built-in"})

    def test_model_failure_is_an_error(self):
        with mock.patch.object(answer, "ask", side_effect=ModelError("no network")):
            with self.assertRaises(AnswerError):
                answer_bill(SETTINGS, load("KESC_0008"))


class Typed(Base):
    def test_calculated_figures_are_allowed(self):
        text = "About PKR 22.72 per unit with taxes, an estimate. Without taxes, PKR 18.94."
        with mock.patch.object(answer, "ask", return_value=json.dumps({"answer": text})):
            result = ask_about_bill(SETTINGS, load("KESC_0008"), "What does a unit cost?")
        self.assertEqual((result.text, result.source), (text, "model"))

    def test_invented_number_is_retried_then_refused(self):
        bad = json.dumps({"answer": "It will be PKR 999,999."})
        with mock.patch.object(answer, "ask", return_value=bad) as ask:
            result = ask_about_bill(SETTINGS, load("KESC_0008"), "What will it be?")
        self.assertEqual(ask.call_count, 2)
        self.assertEqual(result.text, FALLBACK)

    def test_blank_question(self):
        with self.assertRaises(AnswerError):
            ask_about_bill(SETTINGS, load("KESC_0008"), "  ")

    def test_staff_note_is_retried_and_not_sent_to_the_customer(self):
        note = json.dumps({"answer": "The charges also need review against the bill image."})
        good = json.dumps({"answer": "You used 151 units."})
        with mock.patch.object(answer, "ask", side_effect=[note, good]) as ask:
            result = ask_about_bill(SETTINGS, load("KESC_0008"), "How many units?")
        self.assertEqual((ask.call_count, result.text), (2, "You used 151 units."))
        self.assertNotIn("Needs review", ask.call_args.args[1])


class LateDate(unittest.TestCase):
    def test_damaged_late_date(self):
        for printed, due, expected in (
                ("Till 01--CT", "2026-09-28", ("01--CT", "1 October 2026")),
                ("After 02--AN", "2026-12-28", ("02--AN", "2 January 2027")),
                ("Till 01--CT", "2026-05-28", None),  # October is not just after the due date
                ("Till 01--CT", None, None),
                ("Till 01--R", "2026-03-28", None),  # March or April
                ("Till 15-OCT-26", "2026-10-12", None),
                ("Upto 04/05/26", "2026-04-29", None)):
            with self.subTest(printed, due=due):
                self.assertEqual(damaged_date(printed, due), expected)


class Privacy(unittest.TestCase):
    def test_identifiers_found(self):
        for text in ("35202-1234567-1", "Account no: 0400012345678", "12 34567 8901234",
                     "0300-1234567", "Meter No. AB12345"):
            with self.subTest(text):
                self.assertTrue(find_identifiers(text))

    def test_bill_figures_are_not_identifiers(self):
        for path in KEY.glob("*.json"):
            texts = " ".join(a.text for a in answer_bill(None, load(path.stem)))
            self.assertEqual(find_identifiers(texts), [])
        self.assertEqual(find_identifiers("PKR 13,564.05 on 2026-07-13, 2,203 units"), [])

    def test_twelve_questions(self):
        self.assertEqual(list(load_questions()), [f"Q{n}" for n in range(1, 13)])


if __name__ == "__main__":
    unittest.main()
