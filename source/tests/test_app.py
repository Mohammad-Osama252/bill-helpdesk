"""The helpdesk screen and its helpers. No API key or bill image needed."""
import io
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image
from streamlit.testing.v1 import AppTest

from core import cases, results
from core.answer import FALLBACK, Answer
from core.config import ConfigError, Settings
from core.privacy import find_identifiers
from core.reader import ReadError
from core.schema import BillRecord

SOURCE = Path(__file__).resolve().parents[1]
KEY = Path(__file__).parent / "answer_key"
APP = str(SOURCE / "app.py")
SETTINGS = Settings("test-key", "test-model")


def record(name="KESC_0008"):
    return BillRecord.model_validate_json((KEY / f"{name}.json").read_text(encoding="utf-8"))


def png():
    buffer = io.BytesIO()
    Image.new("RGB", (60, 80), "white").save(buffer, "PNG")
    return buffer.getvalue()


def open_case(name="KESC_0008"):
    with mock.patch.object(cases, "read_bill", lambda *a, **k: record(name)):
        return cases.open_case(SETTINGS, f"{name}.png", png())


class Helpers(unittest.TestCase):
    def test_every_training_case_can_be_shown(self):
        for path in sorted(KEY.glob("*.json")):
            case = open_case(path.stem)
            self.assertIn(case.status, ("Ready", "Needs review"))
            self.assertEqual(cases.case_row(case)["Bill"], path.stem)
            self.assertEqual(len([cases.check_row(c) for c in case.checks]), 4)

    def test_damaged_image_is_a_clear_error_and_no_model_call(self):
        with mock.patch.object(cases, "read_bill") as read:
            for data in (b"not an image", png()[:40]):
                with self.assertRaisesRegex(ReadError, "not a readable image"):
                    cases.open_case(SETTINGS, "x.png", data)
        read.assert_not_called()

    def test_missing_and_negative_values(self):
        self.assertEqual(cases.amount(None), "Not available")
        self.assertEqual(cases.amount(-38209), "PKR -38,209")
        self.assertEqual(cases.amount(3430.24), "PKR 3,430.24")
        self.assertEqual(cases.plain(5949.08), "5949.08")

    def test_photo_or_tilted_page_is_noticed(self):
        page = Image.new("RGB", (600, 800), "white")
        for top in range(40, 780, 24):
            page.paste("black", (40, top, 560, top + 6))
        for angle, photo in ((0, False), (5, True), (-4, True)):
            buffer = io.BytesIO()
            page.rotate(angle, expand=True, fillcolor="gray").save(buffer, "PNG")
            with self.subTest(angle):
                self.assertEqual(cases.looks_like_photo(buffer.getvalue()), photo)
        self.assertFalse(cases.looks_like_photo(png()))

    def test_draft_reply(self):
        case = open_case()
        text = cases.draft_reply(case, "Your units are 151.")
        self.assertIn("K-Electric electricity bill", text)
        self.assertIn("Your units are 151.", text)
        self.assertEqual(find_identifiers(text), [])
        self.assertNotIn(FALLBACK, cases.draft_reply(case, FALLBACK))

    def test_other_bills_cannot_replace_the_submission_files(self):
        with mock.patch.object(cases, "find_bills", lambda folder: {"OTHER": folder}):
            self.assertTrue(cases.overwrite_warning(Path("x"), results.OUTPUT_DIR))
            self.assertEqual(cases.overwrite_warning(Path("x"), Path("elsewhere")), "")


class Screen(unittest.TestCase):
    def app(self, settings=SETTINGS):
        def load():
            if settings is None:
                raise ConfigError("GEMINI_API_KEY is missing.")
            return settings
        patcher = mock.patch("core.config.load_settings", load)
        patcher.start()
        self.addCleanup(patcher.stop)
        return AppTest.from_file(APP, default_timeout=30)

    def test_missing_key_is_shown(self):
        app = self.app(None).run()
        self.assertFalse(app.exception)
        self.assertIn("GEMINI_API_KEY", app.error[0].value)

    def test_case_question_and_draft(self):
        case = open_case()
        app = self.app()
        app.session_state["cases"] = {case.key: case}
        app.run()
        self.assertFalse(app.exception)
        reply = Answer("typed", "You used 151 units.", "model")
        with mock.patch("core.answer.ask_about_bill", return_value=reply):
            app.text_area(key=f"q_{case.key}").input("How many units?")
            next(b for b in app.button if b.label == "Answer").click().run()
        self.assertFalse(app.exception)
        draft = app.text_area(key=f"draft_{case.key}")
        self.assertIn("You used 151 units.", draft.value)
        draft.input("Edited by staff").run()
        self.assertEqual(app.session_state["drafts"][case.key], "Edited by staff")

    def test_model_error_is_shown(self):
        case = open_case()
        app = self.app()
        app.session_state["cases"] = {case.key: case}
        app.run()
        from core.answer import AnswerError
        with mock.patch("core.answer.ask_about_bill",
                        side_effect=AnswerError("The model call failed.")):
            app.text_area(key=f"q_{case.key}").input("Due date?")
            next(b for b in app.button if b.label == "Answer").click().run()
        self.assertFalse(app.exception)
        self.assertIn("model call failed", app.error[0].value)

    def test_generate_button_runs_the_shared_code(self):
        app = self.app().run()
        with mock.patch("core.results.generate",
                        side_effect=results.ResultsError("No PNG or JPG bills")) as run:
            app.text_input[0].input("some-folder")
            app.text_input[1].input("elsewhere")
            next(b for b in app.button if b.label == "Generate both CSVs").click().run()
        run.assert_called_once()
        self.assertFalse(app.exception)
        self.assertIn("No PNG or JPG bills", app.error[0].value)


if __name__ == "__main__":
    unittest.main()
