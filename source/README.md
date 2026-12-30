# Bill Helpdesk (Challenge 002)

A helpdesk screen and a CSV command that read K-Electric, LESCO and IESCO bills, check them and answer customer questions.

## Runtime
Python 3.13. Dependencies are pinned in `requirements.txt`.

## Setup (Windows PowerShell, from the repo root)
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
Copy-Item source\.env.example source\.env
notepad source\.env
```

## Check the setup
```powershell
.\.venv\Scripts\python.exe source\check_setup.py
```
It expects the challenge files (not committed) in:
```
data\train\bills\        5 images
data\test\bills\         10 images
data\test\csv\           level1.csv, level2.csv
```

## Start the app
From the repo root:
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

## Test and score the reader
```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\.venv\Scripts\python.exe source\eval.py
```
The tests need no API key. `eval.py` calls Gemini once per training bill and caches
each reply in `.cache/`; add `--fresh` to call again.

## Answer questions about one bill
```powershell
.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png
.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png --question "What does each unit cost me?"
```
Python calculates every figure and builds a plain answer. Gemini rewords it, and the rewording
is used only if it passes the checks in `core/answer.py`. `[model]` or `[built-in]` shows which
was used. `--plain` skips the answering call; `--fresh` asks for new wording.

## Generate the CSV files
From a folder of bill images to `output/level1.csv` and `output/level2.csv`:
```powershell
.\.venv\Scripts\python.exe source\run.py data\test\bills
.\.venv\Scripts\python.exe source\validate.py
```
This makes two model calls per bill (read and word the answers). Replies are cached in `.cache/`,
so if a run stops on a rate limit, run the same command again. Nothing is written unless every
bill succeeds and both files pass the checks. `--fresh` ignores the cache.

`bill_id` is the image file name without its extension. The 10 template bills keep the template's
row order; any other folder gets the same 12 questions per bill, sorted by `bill_id`
(check those with `validate.py --bills <folder> --out <folder>`).

## AI usage
- Solution: Google Gemini API, model set by `MODEL_NAME` (`gemini-helium`).
- Coding tools: Claude (planning and code). Gemini (research, per the project playbook).
