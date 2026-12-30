"""Reader tests with a stand-in for the model. No key or network needed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import reader
from core.config import Settings
from core.llm import ModelError
from core.schema import BillRecord, Charge
from eval import extras_diffs, level1_diffs

KEY = Path(__file__).parent / "answer_key"
SETTINGS = Settings(api_key="test", model_name="test-model")


def load(bill_id):
    return BillRecord.model_validate_json((KEY / f"{bill_id}.json").read_text(encoding="utf-8"))


class Rules(unittest.TestCase):
    def test_answer_key_is_unchanged(self):
        for path in KEY.glob("*.json"):
            with self.subTest(path.stem):
                record = load(path.stem)
                result = reader.apply_rules(record)
                self.assertEqual(level1_diffs(record, result), [])
                self.assertEqual(extras_diffs(record, result), [])

    def test_fills_readings_and_late_amount_from_extras(self):
        for bill_id in ("KESC_0004", "KESC_0008", "LESCO_0005"):
            with self.subTest(bill_id):
                raw = load(bill_id)
                raw.level1.previous_reading = raw.level1.current_reading = 999
                raw.level1.payable_after_due_date = 999
                self.assertEqual(level1_diffs(load(bill_id), reader.apply_rules(raw)), [])

    def test_ke_import_register_is_export(self):
        raw = load("KESC_0004")
        energy, _, export, _ = raw.extras.registers
        energy.label, export.label = "Energy", "Import Energy"
        raw.extras.registers = [energy, export]
        self.assertEqual(reader.apply_rules(raw).level1.current_reading, energy.current_reading)

    def test_zero_lines_dropped_and_subsidy_negative(self):
        raw = load("IESCO_0004")
        raw.level1.charges[1].amount = 3332
        raw.level1.charges.append(Charge(type="other", amount=0))
        self.assertEqual(level1_diffs(load("IESCO_0004"), reader.apply_rules(raw)), [])

    def test_history_tables_are_merged(self):
        raw = load("KESC_0008")
        row = raw.extras.history[-2]
        chart = row.model_copy(update={"billed_amount": None, "payment": None, "payment_date": None})
        raw.extras.history.insert(0, chart)
        self.assertEqual(extras_diffs(load("KESC_0008"), reader.apply_rules(raw)), [])

    def test_schema_has_no_references(self):
        schema = reader.response_schema()
        self.assertNotIn("$ref", json.dumps(schema))
        self.assertEqual(len(schema["properties"]["level1"]["required"]), 18)


class Reading(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.image = Path(folder.name) / "bill.png"
        self.image.write_bytes(b"not really an image")
        patcher = mock.patch.object(reader, "CACHE_DIR", Path(folder.name) / "cache")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.reply = load("KESC_0008").model_dump_json()

    def test_second_read_uses_cache(self):
        with mock.patch.object(reader, "ask", return_value=self.reply) as ask:
            reader.read_bill(SETTINGS, self.image)
            reader.read_bill(SETTINGS, self.image)
        self.assertEqual(ask.call_count, 1)

    def test_bad_reply_is_retried_once(self):
        with mock.patch.object(reader, "ask", side_effect=["{}", f"```json\n{self.reply}\n```"]) as ask:
            reader.read_bill(SETTINGS, self.image)
        self.assertEqual(ask.call_count, 2)

    def test_refused_schema_is_sent_as_text(self):
        refused = ModelError("bad request", 400)
        with mock.patch.object(reader, "ask", side_effect=[refused, self.reply]) as ask:
            reader.read_bill(SETTINGS, self.image)
        self.assertEqual(len(ask.call_args.args), 3)

    def test_errors_are_readable(self):
        with mock.patch.object(reader, "ask", side_effect=ModelError("no network")):
            with self.assertRaisesRegex(reader.ReadError, "no network"):
                reader.read_bill(SETTINGS, self.image)
        with self.assertRaisesRegex(reader.ReadError, "PNG and JPG"):
            reader.read_bill(SETTINGS, self.image.with_suffix(".pdf"))


class Tariff(unittest.TestCase):
    def test_spaces_around_the_tariff_are_removed(self):
        record = load("IESCO_0004")
        record.level1.tariff = " A-1a(01) "
        self.assertEqual(reader.apply_rules(record).level1.tariff, "A-1a(01)")


if __name__ == "__main__":
    unittest.main()
