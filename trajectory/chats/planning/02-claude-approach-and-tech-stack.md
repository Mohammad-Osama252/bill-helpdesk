# Helpdesk product tech stack

Tool: Claude. Started: 2026-12-28.

## User

Do some deep research about it ? What do you think that from where should I start as a concrete base with using tools  intelligently like claude, or may be RAG, or may SDD. What should be my tech stack. What should be my track as a great product for helpdesk. Feel free to correct me if the Gemini chat is not proper or I'm thinking in the wrong direction. As I suppose you a senior senior coding and architecture master. 

I also attach the App challenge doc.

## Claude

I'll read your challenge guide first, then check your Gemini chat's claims against current sources.

_[used tool: view]_

_[used tool: bash_tool]_

This changes the picture a lot: your guide describes a challenge due this week, which is quite different from the system in the Gemini chat. Next I'll check the current tool and API facts.

_[used tool: view]_

_[used tool: web_search]_

**Your challenge guide is a much smaller and different system from the one in the Gemini chat.** You're building a bill reader and question answerer for K-Electric, LESCO and IESCO, where accuracy matters most.

**Check the deadline today.** The schedule says Wednesday 30 December, 11:59 PM PKT, but other parts of the guide still say Sunday, which was yesterday if it meant the 27th. Confirm with the organizers, and plan for Wednesday at the latest.

## Where the Gemini chat went wrong

- **RAG: drop it.** Answers must use only what's on the bill, and the guide forbids outside tariff information. One bill's data fits easily in a prompt.
- **PostgreSQL, pgvector, Supabase, login:** none are required. Local files or SQLite are enough.
- **PII redaction pipeline:** names, addresses and ID numbers are already covered. You must still keep account, reference, consumer and meter numbers out of your outputs. Sending the bill image to an LLM is allowed.
- **Approve and send:** the guide asks only for an editable, copyable draft, and says the app doesn't need to send it.
- **SDD:** useful, but keep it tiny. The guide is already your spec. Add a short `AGENTS.md` with your rules and decisions, and skip frameworks, custom skills and sub-agents.

## Tech stack

| Need | Choice |
|---|---|
| Language and UI | Python 3.12 + Streamlit |
| Reading bills | A vision LLM with a Pydantic schema, which Gemini's structured output supports |
| Model | Gemini Helium to start, which has a free tier |
| Checks and maths | Plain Python |
| Output | `csv` library or pandas |

I'd choose Streamlit over React because one codebase serves both the app and the CSVs. Use React + FastAPI only if you're already fast with it.

Free-tier limits apply per project and depend on the model, so check yours in AI Studio and save each extraction to disk. Google also uses free-tier content to improve its products, so don't use it for real, unmasked customer bills.

## The design that will score

```
image → full bill read → validate → Level 1 JSON
                             ↓
              Python calculates the figures
                             ↓
          LLM writes answers → number check → draft
```

1. **Read more than Level 1 asks for.** The sample question comparing with July 2025 needs consumption history, which isn't in the Level 1 schema. Capture history, multiplying factor, late-payment amounts and other printed details internally, then export only the required fields.
2. **Let code do the arithmetic.** Averages, differences, percentages and estimates come from Python. The LLM only explains them.
3. **Verify answers.** Flag any number that isn't in the bill data or your calculations.
4. **Never force the bill to balance.** Keep printed values. A failed check can trigger a second read, then "Needs review".
5. **Measure accuracy.** Type the correct JSON for the 5 training bills yourself, and write `eval.py` to compare field by field. This is your most valuable tool. Never hand-edit the submitted CSVs.

## Using Claude for free

The free plan doesn't include Claude Code, and API usage is billed separately. Use a Claude Project for design, prompts and code review. For an agent that edits your files, try Google Antigravity, which has a $0 plan for personal Google accounts with a weekly quota.

**Save every AI chat from now**, including the Gemini one and this one. The guide requires them in `trajectory/`.

## Your track

**Monday (today)**
- Get an API key, download the data and read the 12 test questions.
- Label the training bills, then build extraction and `eval.py`.

**Tuesday**
- Build the four checks, answering, and a `run.py` that writes both CSVs.
- Build a basic UI: upload, case list, details, checks, questions, draft.
- Submit a first version, since you can resubmit.

**Wednesday**
- Fix accuracy problems and handle errors (bad image, missing key, rate limit).
- Write the README and `.env.example`, record the demo and test a clean install.
- Submit well before midnight.

Leave stretch goals until all of this works. If you make the repo public, I'd keep the company's bill images and your `.env` out of it.

I can write your `AGENTS.md`, Pydantic schema and extraction code next. Paste the 12 questions from `level2.csv` with it, so the internal schema captures everything they need.

## Claude

I'll read both files to see what the 12 questions require, then write the starter code around them.

_[used tool: bash_tool]_

The 12 questions lean heavily on the bill's 12-month history, which isn't in the Level 1 fields. I'll check Gemini's current syntax before writing the code.

_[used tool: web_fetch]_

## User

Continue

## Claude

_[used tool: web_search]_

_[used tool: bash_tool]_

Now I'll write the code: the internal schema covers everything the 12 questions need, and Python does all the arithmetic.

_[used tool: bash_tool]_

_[used tool: present_files]_

I've put the starter code in `bill-helpdesk-starter.zip`: `AGENTS.md`, the Pydantic schema, bill reading, the four checks, calculations for your 12 questions, answering, `run.py` and `eval.py`.

**The deadline is tomorrow (Wednesday), 11:59 PM PKT**, going by the guide's schedule.

It compiles, and the calculations and request format passed small offline tests. **It hasn't run against Gemini or a real bill**, so expect to fix a few things on the first run.

From the `source` folder, after adding your API key to `.env`:

```bash
pip install -r requirements.txt
cp .env.example .env
python run.py --bills ../test/bills --level1 ../test/csv/level1.csv --level2 ../test/csv/level2.csv
```

Adjust the paths to where your files are. The CSVs are written to `../output`.

**Do this first:**
1. Try one training bill and compare every value with the image, especially the history table. Most of your 12 answers depend on it.
2. Type correct Level 1 JSON as `truth/<bill_id>.json`, then run `python eval.py <training bills folder>`.
3. Check your Gemini limit. A full run needs at least 20 calls. If Helium's limit is too low, change `MODEL_NAME` in `.env`.

**Interpretations I chose** (change them in `core/facts.py` if you disagree):
- The average uses the previous 12 months, excluding this month.
- The monthly budget uses this bill plus the previous 11.
- "Same units as last month" gives both readings: this bill's units and the previous month's.
- A blank payment is reported as not recorded, not as unpaid.

If an answer prints `CHECK`, it contains a number not found in the bill data, or it's empty. Read it against the bill and fix the code or prompt, never the CSV. This check can't tell whether a real number was used in the wrong place, so spot-check the answers too.

The app is still required, so **next is `app.py`** (upload, cases, checks, questions, draft reply) plus the README. Send me the output or error from your first run and we'll fix that alongside it.

## User

Don't rush, I'm here for research purpose only and not for code now. Tell me how to built it perfectly so don't need to do it again and again for building it. Tell me the things for project setup like github repo, file and folder structure like csv files, trajectory folder and other things like this which are mentioned in the docs as well as spec related things which I research above. Please don't miss anything.

## Claude

I'll reread the whole guide first, so nothing in the setup gets missed.

_[used tool: view]_

_[used tool: bash_tool]_

_[used tool: web_search]_

_[used tool: Claude Docs:batch]_

_[used tool: Artifact]_
