# AI trajectory

How AI was used to build Bill Helpdesk.

| Path | Tool | What it is |
| --- | --- | --- |
| `prompts/api-prompts.md` | Gemini API | The prompts the solution sends |
| `prompts/agent-prompts.md` | Claude | The instructions given to the coding agent, by stage |
| `chats/` | Claude and Gemini | Chat history, one file per chat |

The work was done in stages, one Claude chat per stage. The Git history has a commit for each one:
setup, spec, schema and answer key, bill reading, checks and calculations, answers, CSV generation,
app, and submission.

Claude chats were converted from the account export with `source/export_chats.py`. It keeps the messages,
notes where a tool was used, leaves out attachments and tool output, and replaces API keys, email
addresses, internal links, phone numbers, CNIC numbers and Windows user names with `[removed]`.
