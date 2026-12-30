"""Turn a Claude account export into redacted Markdown files for trajectory/chats/.

Run from the repo root:
    python source/export_chats.py <export.zip or conversations.json>              list the chats
    python source/export_chats.py <export.zip or conversations.json> --pick 1,3-5 write those chats

Only messages are kept. Attachments and tool output are left out. Read the files
before committing them: a pattern cannot recognise every private detail.
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

CHATS_DIR = Path(__file__).resolve().parents[1] / "trajectory" / "chats"
REMOVED = "[removed]"
PRIVATE = [re.compile(pattern, re.I) for pattern in (
    r"\bAIza[\w-]{20,}",                                # Google API keys
    r"\bAQ\.[\w-]{20,}",
    r"\bsk-[\w-]{16,}",                                 # OpenAI and Anthropic keys
    r"\b(?:gh[pousr]_|github_pat_)\w{16,}",             # GitHub tokens
    r"(?<=API_KEY=)(?!your-api-key-here)[^\s\"'`]+",
    r"https?://[^\s)\]>\"']*sharepoint\.com[^\s)\]>\"']*",
    r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+",                  # email addresses
    r"(?<=:\\Users\\)[^\\\s\"'`]+",                     # Windows user name in a path
    r"(?<=:\\\\Users\\\\)[^\\\s\"'`]+",
    r"\b\d{5}-\d{7}-\d\b",                              # CNIC
    r"(?<!\d)(?:\+92|0)3\d{2}[- ]?\d{7}(?!\d)",         # phone
)]


class ExportError(Exception):
    """The export could not be used. The message says why."""


def redact(text: str) -> tuple[str, int]:
    count = 0
    for pattern in PRIVATE:
        text, found = pattern.subn(REMOVED, text)
        count += found
    return text, count


def load_chats(path: Path) -> list[dict]:
    """Chats with at least one message, oldest first."""
    try:
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                names = [n for n in archive.namelist() if n.endswith("conversations.json")]
                if not names:
                    raise ExportError("There is no conversations.json in this ZIP.")
                data = json.loads(archive.read(names[0]).decode("utf-8-sig"))
        else:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise ExportError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(chat, dict) for chat in data):
        raise ExportError("This is not a Claude conversations.json file.")
    chats = [chat for chat in data if chat.get("chat_messages")]
    return sorted(chats, key=lambda chat: chat.get("created_at") or "")


def message_text(message: dict) -> str:
    parts = []
    for block in message.get("content") or []:
        if block.get("type") == "text" and (block.get("text") or "").strip():
            parts.append(block["text"].strip())
        elif block.get("type") == "tool_use":
            note = f"_[used tool: {block.get('name') or 'unknown'}]_"
            if not parts or parts[-1] != note:
                parts.append(note)
    return "\n\n".join(parts) or (message.get("text") or "").strip()


def to_markdown(chat: dict) -> tuple[str, int]:
    lines = [f"# {chat.get('name') or 'Untitled chat'}", "",
             f"Tool: Claude. Started: {(chat.get('created_at') or 'unknown')[:10]}.", ""]
    for message in chat["chat_messages"]:
        text = message_text(message)
        if text:
            who = "User" if message.get("sender") == "human" else "Claude"
            lines += [f"## {who}", "", text, ""]
    return redact("\n".join(lines))


def parse_pick(text: str, count: int) -> list[int]:
    """"1,3-5" -> [1, 3, 4, 5]"""
    picked = set()
    for part in text.split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", part)
        if not match:
            raise ExportError(f"Cannot understand --pick {text}. Use numbers such as 1,3-5.")
        picked.update(range(int(match[1]), int(match[2] or match[1]) + 1))
    if not picked or min(picked) < 1 or max(picked) > count:
        raise ExportError(f"--pick must use numbers from 1 to {count}.")
    return sorted(picked)


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a Claude export to Markdown.")
    parser.add_argument("export", type=Path)
    parser.add_argument("--pick", help="numbers from the list, such as 1,3-5")
    parser.add_argument("--out", type=Path, default=CHATS_DIR)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        chats = load_chats(args.export)
        if not args.pick:
            for position, chat in enumerate(chats, 1):
                print(f"{position:>4}  {(chat.get('created_at') or '')[:10]}  "
                      f"{chat.get('name') or 'Untitled chat'}")
            print("\nRun again with --pick and the numbers of the challenge chats.")
            return 0
        numbers = parse_pick(args.pick, len(chats))
        args.out.mkdir(parents=True, exist_ok=True)
        for order, position in enumerate(numbers, 1):
            chat = chats[position - 1]
            text, removed = to_markdown(chat)
            title, _ = redact(chat.get("name") or "chat")
            slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "chat"
            path = args.out / f"{order:02d}-{slug}.md"
            path.write_text(text, encoding="utf-8")
            print(f"{path.name}: {removed} private item(s) removed")
    except (ExportError, OSError) as exc:
        print(exc)
        return 1
    print("\nRead these files before committing them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
