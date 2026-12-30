# Bill Helpdesk (Challenge 002)

Status: stage 5 (bill checks and calculations). Answering, CSV commands and the app are not built yet.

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

## Test and score the reader
```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\.venv\Scripts\python.exe source\eval.py
```
The tests need no API key. `eval.py` calls Gemini once per training bill and caches
each reply in `.cache/`; add `--fresh` to call again.

## AI usage
- Solution: Google Gemini API, model set by `MODEL_NAME` (`gemini-helium`).
- Coding tools: Claude (planning and code). Gemini (research, per the project playbook).
