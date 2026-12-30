# AI trajectory

How AI was used to build Bill Helpdesk.

| Path | Tool | What it is |
| --- | --- | --- |
| `prompts/api-prompts.md` | Gemini API | The prompts the solution sends |
| `prompts/agent-prompts.md` | Claude | The instructions given to the coding agent, by stage |
| `chats/planning/` | Gemini and Claude | Research, tech stack, setup and spec (stages 1 and 2) |
| `chats/implementation/` | Claude | Building the solution, from schema to README (stages 3 to 9) |
| `chats/testing/` | Claude | Planning the automated tests |

The number at the start of each chat file gives the order in which the chats were started.

The work was done in stages, one Claude chat per stage. The Git history has a commit for each one:
setup, spec, schema and answer key, bill reading, checks and calculations, answers, CSV generation,
app, and submission.

Claude chats were converted from the account export with `source/export_chats.py`. It keeps the messages,
notes where a tool was used, leaves out attachments and tool output, and replaces API keys, email
addresses, internal links, phone numbers, CNIC numbers and Windows user names with `[removed]`. Links to
Claude sessions were removed the same way. Where two Claude messages follow each other, the user message
between them held only an attachment.

The Gemini chat is the text that was pasted into the first Claude chat.
