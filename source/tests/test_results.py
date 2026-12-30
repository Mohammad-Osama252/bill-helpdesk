"""CSV generation and validation. No API key or bill image needed."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import results
from core.answer import AnswerError
from core.config import Settings
from core.reader import ReadError
from core.schema import BillRecord

KEY = Path(__file__).parent / "answer_key"
SETTINGS = Settings("test-key", "test-model")


def fake_read(settings, image, use_cache=True):
    """Stand in for the model: every image gets one of the answer-key records."""
    keys = sorted(KEY.glob("*.json"))
    chosen = keys[sum(image.stem.encode()) % len(keys)]
    return BillRecord.model_validate_json(chosen.read_text(encoding="utf-8"))


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.bills, self.out = Path(folder.name) / "bills", Path(folder.name) / "out"
        self.bills.mkdir()
        patcher = mock.patch.object(results, "read_bill", fake_read)
        patcher.start()
        self.addCleanup(patcher.stop)

    def add(self, *names):
        for name in names:
            (self.bills / name).write_bytes(b"image")

    def generate(self):
        return results.generate(SETTINGS, self.bills, self.out, plain=True)

    def rows(self, name):
        with (self.out / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.reader(handle))

    def rewrite(self, name, rows):
        with (self.out / name).open("w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(rows)

    def problems(self, bill_ids=None):
        return results.validate_files(self.out / "level1.csv", self.out / "level2.csv", bill_ids)


class Template(Base):
    def setUp(self):
        super().setUp()
        self.ids, self.questions = results.expected_rows()
        self.add(*[f"{bill_id}.png" for bill_id in self.ids])
        self.generate()

    def test_template_rows_and_order(self):
        self.assertEqual((len(self.ids), len(self.questions)), (10, 120))
        self.assertEqual([r[0] for r in self.rows("level1.csv")[1:]], self.ids)
        self.assertEqual([tuple(r[:3]) for r in self.rows("level2.csv")[1:]], self.questions)
        self.assertEqual(self.problems(), [])

    def test_bytes_match_template_style(self):
        data = (self.out / "level1.csv").read_bytes()
        self.assertTrue(data.startswith(b"bill_id,json\r\n"))
        self.assertIn(b'""provider"":', data)
        self.assertEqual(data.count(b"\n"), 11)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["level1.csv", "level2.csv"])

    def test_empty_answer_and_changed_question_are_reported(self):
        rows = self.rows("level2.csv")
        rows[1][3], rows[2][2] = "", "A different question?"
        self.rewrite("level2.csv", rows)
        text = " ".join(self.problems())
        self.assertIn("answer is empty", text)
        self.assertIn("question", text)

    def test_quoted_number_missing_field_and_identifier_are_reported(self):
        rows = self.rows("level1.csv")
        good = rows[1][1]
        for bad, expected in [
            (good.replace('"provider"', '"supplier"'), "18 Level 1 fields"),
            (good.replace('"units_consumed":', '"units_consumed":"1",', 1), "invalid JSON"),
            ("", "empty"),
            (good[:-1] + " \n}", "one line"),
        ]:
            with self.subTest(expected):
                rows[1][1] = bad
                self.rewrite("level1.csv", rows)
                self.assertIn(expected, " ".join(self.problems()))
        for key, value, expected in [("units_consumed", "12", "units_consumed"),
                                     ("tariff", "35201-1234567-1", "CNIC")]:
            with self.subTest(key):
                rows[1][1] = json.dumps({**json.loads(good), key: value})
                self.rewrite("level1.csv", rows)
                self.assertIn(expected, " ".join(self.problems()))


class OtherFolders(Base):
    def test_other_bills_are_sorted_and_get_all_questions(self):
        self.add("b.jpg", "a.PNG", "notes.txt")
        self.generate()
        self.assertEqual([r[0] for r in self.rows("level1.csv")[1:]], ["a", "b"])
        self.assertEqual(len(self.rows("level2.csv")), 25)
        self.assertEqual(self.problems(["a", "b"]), [])

    def test_one_failure_writes_nothing_and_keeps_old_files(self):
        self.add("a.png", "b.png")
        self.out.mkdir()
        (self.out / "level1.csv").write_text("old", encoding="utf-8")

        def read(settings, image, use_cache=True):
            if image.stem == "a":
                raise ReadError("a.png: unreadable")
            return fake_read(settings, image)

        with mock.patch.object(results, "read_bill", read):
            with self.assertRaisesRegex(results.ResultsError, "1 of 2 bills failed"):
                self.generate()
        self.assertEqual((self.out / "level1.csv").read_text(encoding="utf-8"), "old")
        self.assertFalse((self.out / "level2.csv").exists())

    def test_answer_failure_writes_nothing(self):
        self.add("a.png")
        with mock.patch.object(results, "answer_bill", side_effect=AnswerError("no model")):
            with self.assertRaises(results.ResultsError):
                self.generate()
        self.assertFalse((self.out / "level1.csv").exists())

    def test_empty_folder_and_duplicate_names(self):
        with self.assertRaisesRegex(results.ResultsError, "No PNG or JPG"):
            self.generate()
        self.add("a.png", "a.jpg")
        with self.assertRaisesRegex(results.ResultsError, "Two images"):
            self.generate()


if __name__ == "__main__":
    unittest.main()
