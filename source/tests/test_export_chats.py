import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from export_chats import ExportError, load_chats, parse_pick, redact, to_markdown

CHAT = {"name": "Stage 1", "created_at": "2026-12-29T10:00:00Z", "chat_messages": [
    {"sender": "human", "text": "old", "content": [{"type": "text", "text": "Mail a.b@example.com"}],
     "attachments": [{"extracted_content": "guide text"}]},
    {"sender": "assistant", "content": [
        {"type": "thinking", "thinking": "hidden"},
        {"type": "tool_use", "name": "Read"}, {"type": "tool_use", "name": "Read"},
        {"type": "tool_result", "content": "tool output"},
        {"type": "text", "text": "Done"}]}]}


class ExportChats(unittest.TestCase):
    def test_redacts_private_text(self):
        for text in ("AIza" + "x" * 35, "GEMINI_API_KEY=abc123", "sk-ant-" + "y" * 20,
                     "https://acme-my.sharepoint.com/:f:/g/x?e=1", "C:\\Users\\someone\\repo",
                     "12345-1234567-1", "0300-1234567"):
            clean, count = redact(text)
            self.assertEqual(count, 1, text)
            self.assertIn("[removed]", clean)

    def test_keeps_ordinary_text(self):
        for text in ("PKR 25,245.77", "GEMINI_API_KEY=your-api-key-here", "2026-12-30", "KESC_0008"):
            self.assertEqual(redact(text), (text, 0))

    def test_markdown_has_messages_only(self):
        text, removed = to_markdown(CHAT)
        self.assertEqual(removed, 1)
        self.assertEqual(text.count("used tool: Read"), 1)
        self.assertIn("## Claude", text)
        for left_out in ("guide text", "hidden", "tool output", "example.com"):
            self.assertNotIn(left_out, text)

    def test_reads_zip_and_reports_a_bad_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "export.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("conversations.json", json.dumps([{"chat_messages": []}, CHAT]))
            self.assertEqual([c["name"] for c in load_chats(path)], ["Stage 1"])
            path.write_text("not a zip")
            with self.assertRaises(ExportError):
                load_chats(path)

    def test_pick(self):
        self.assertEqual(parse_pick("1, 3-5", 5), [1, 3, 4, 5])
        for bad in ("0", "6", "x", "5-3"):
            with self.assertRaises(ExportError):
                parse_pick(bad, 5)


if __name__ == "__main__":
    unittest.main()
