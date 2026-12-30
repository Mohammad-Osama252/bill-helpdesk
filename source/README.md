# Bill Helpdesk (Challenge 002)

A helpdesk screen and a CSV command that read K-Electric, LESCO and IESCO bills, check that the
printed numbers agree, answer customer questions and draft replies. The app and the CSV command
use the same code in `core/`.

## Runtime
Python 3.13. Dependencies are pinned in `requirements.txt`. You need a Gemini API key.

## Setup
Run every command in this file from the repo root (the folder that holds `source/` and `output/`).

Windows PowerShell:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
Copy-Item source\.env.example source\.env
notepad source\.env
```
Linux or macOS:
```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r source/requirements.txt
cp source/.env.example source/.env
```
Put your key in `source/.env`:

| Variable | Meaning |
| --- | --- |
| `GEMINI_API_KEY` | Your Gemini API key |
| `MODEL_NAME` | The Gemini model. The submitted results used `gemini-helium` |

The commands below are for Windows. On Linux or macOS, use `.venv/bin/python` and forward slashes.

## Start the app
```powershell
.\.venv\Scripts\python.exe -m streamlit run source\app.py
```
It opens at http://localhost:8501.

1. Upload one or more PNG or JPG bills on the left and select **Read bills**.
2. Open a case to see the image, the extracted details, the four bill checks, the status and the history.
3. In **Questions and reply**, type a customer's question or pick one of the twelve, then edit and copy
   the draft reply. Nothing is sent.
4. **Generate CSV files** runs the same code as `run.py` on a folder of bills. It will not overwrite
   `output/` with bills other than the ten in the templates.

Cases and drafts are kept only while the browser tab is open. After changing `source\.env`, restart the app.

## Generate the CSV files
The bill images are not in the repo. Put the test bills in `data\test\bills\`, or pass any other folder.
```powershell
.\.venv\Scripts\python.exe source\run.py data\test\bills
.\.venv\Scripts\python.exe source\validate.py
```
This writes `output/level1.csv` and `output/level2.csv`, then checks them against the templates.

- There are two model calls per bill: one reads it, one words the answers.
- Replies are cached in `.cache/`. If a run stops on a rate limit, run the same command again.
  `--fresh` ignores the cache.
- Nothing is written unless every bill succeeds and both files pass the checks.
- `bill_id` is the image file name without its extension. The 10 template bills keep the template's
  row order. Any other folder gets the same 12 questions per bill, sorted by `bill_id`; check those
  with `validate.py --bills <folder> --out <folder>`.

## Tests and other commands
```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests
cd ..
.\.venv\Scripts\python.exe source\check_setup.py
.\.venv\Scripts\python.exe source\eval.py
.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png --question "What does each unit cost me?"
```
- The unit tests need no API key and no bill images.
- `check_setup.py` checks the key, the model and the challenge files. It expects `data\train\bills\`
  (5 images), `data\test\bills\` (10 images) and `data\test\csv\` (the two blank templates).
- `eval.py` compares the reader with the answer key for the 5 training bills.
- `ask.py` answers questions about one bill. Without `--question` it answers all twelve.

## AI usage
**In the solution**

- Model and API: Google Gemini API, model `gemini-helium` (set by `MODEL_NAME`), through the
  `google-genai` library. It reads the bill images, words the answers and answers typed questions.
- Other AI services: none. OCR libraries: none. Invoice or receipt extraction services: none.

**To write the code**

- Claude: planning, code, tests, documentation and the training answer key.
- Gemini: early research.

Prompts and chat history are in `../trajectory/`.

## Design decisions
- **The model reads and words; Python calculates.** Averages, differences, percentages, estimates and
  the bill checks are plain Python (`core/facts.py`, `core/checks.py`), covered by unit tests.
- **One structured reading call per bill.** It returns the Level 1 fields plus what the questions need,
  such as monthly history, meter registers and late amounts, following the schema in `core/schema.py`.
- **Every answer has a built-in version.** Code writes a plain answer from the calculated figures and
  Gemini rewords it. The rewording is used only if its numbers all come from the facts, the headline
  figures are present, estimates are labelled and it does not say the customer failed to pay.
- **Printed values stay as printed.** A failed check never changes them. It marks the case Needs review.
- **Missing is null.** Blank, covered or unreadable values are not guessed, and answers say what is missing.
- **Privacy.** The prompts forbid personal identifiers, and code scans the JSON and answers for number
  patterns that look like them.
- **No RAG, vector database or agents.** One bill fits in one prompt, and outside tariff data is not allowed.

`docs/SPEC.md` records how each question and unusual layout is interpreted.

## Known limitations
- On the 5 training bills the reader matched all 90 Level 1 fields of our answer key. That key was
  transcribed by Claude and not independently checked, and the prompt was written with those bills in
  view, so expect lower accuracy on other bills. The test bills have no answer key.
- On LESCO and IESCO bills, FPA can be printed outside the net charges. It is still listed as a charge
  line, so the Charges check shows "Doesn't match" and the case needs review.
- Meter readings are null when a bill has several registers and no single billed pair.
- Billed amounts in the history can include arrears, which can raise the monthly set-aside estimate (Q11).
- K-Electric bills may print only a few months of amounts and payments. The answers say how many were used.
- Text printed over other text may be read or quoted imperfectly. A late date with missing letters, such as
  "01--CT", is given as a full date only if it fits one month just after the due date, and the answer says so.
- Small print in a photo can be misread, and the bill checks cannot catch a wrong history figure. The app
  warns when an image looks like a photo or is tilted.
- The identifier scan finds number patterns, not names or addresses.
- The number check cannot catch two correct figures swapped within a sentence.
- Free-tier rate limits can slow or stop a run. The code waits and retries twice, then reports the error.
- On the free Gemini tier, Google may use submitted content. Do not send real, unmasked customer bills.

## Demo videohttps://www.loom.com/share/bc74bd5db08949d089637acb5b653775
