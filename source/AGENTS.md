# Rules for coding agents

Bill Helpdesk, Challenge 002. Read `docs/SPEC.md` before changing code.
The participant guide is the main authority and wins any conflict.

## Stack
Python 3.13, Streamlit, Gemini. Versions are pinned in `requirements.txt`.
The model name and API key come from `.env`. The developer works on Windows.

## Design
- The app and the CSV command use the same code in `core/`. No logic in `app.py` or `run.py` alone.
- The model reads bills and words answers. Python does every calculation, comparison and check.
- All model calls go through `core/llm.py`.
- No RAG, vector database or agent framework.
- Do not use ready-made invoice or receipt extraction services.

## Never
- Hardcode a value, bill_id rule or answer for any particular bill.
- Edit `output/` by hand. Fix the code and generate again.
- Change a printed value, or force a check to match.
- Output names, addresses, CNIC, account, reference, consumer or meter numbers.
- Use tariff, tax or rate information that is not on the bill.
- Guess. A value that is missing or unreadable is null.
- Commit `.env`, `data/`, bill images, the participant guide or an API key.

## When you finish a change
- Give complete files with their paths, and the command that tests them.
- Say what is untested and what is an assumption.
- Run the tests that exist. Report failures as they are.
- Update `STATUS.md`.
