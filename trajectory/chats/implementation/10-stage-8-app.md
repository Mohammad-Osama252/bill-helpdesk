# Stage 8

Tool: Claude. Started: 2026-12-30.

## User

Do stage 8

## Claude

I'll start by reading STATUS.md, the playbook and the guide to see what stage 8 covers.

_[used tool: Projects]_

Stage 8 is the Streamlit app, on the same core as the CSVs. I'll pull the pushed code and read the spec, then build it.

_[used tool: mcp__claude-code-remote__add_repo]_

_[used tool: Projects]_

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: Bash]_

_[used tool: SendUserMessage]_

_[used tool: TaskCreate]_

_[used tool: Bash]_

## User

Do stage 8

## Claude

_[used tool: Bash]_

_[used tool: Read]_

_[used tool: Bash]_

_[used tool: Read]_

_[used tool: SendUserMessage]_

_[used tool: Bash]_

_[used tool: Read]_

_[used tool: Bash]_

_[used tool: SendUserFile]_

_[used tool: Projects]_

_[used tool: TaskUpdate]_

_[used tool: mcp__claude_ai__current_time]_

Stage 8 is written: the Streamlit app is in `stage8.zip`, using the same reading, check and answer code as your CSVs. All 62 tests pass on Linux.

It covers upload, the case list, details, the four checks, questions, an editable draft reply, CSV generation and error messages. I checked the screen with placeholder images and the answer-key data. **It hasn't run on Windows or against Gemini with real bills**, and I tested the CSV button only with a stand-in.

**Run it** (PowerShell, from the repo root; change the zip path if you saved it elsewhere):
```powershell
Expand-Archive -Path "$HOME\Downloads\stage8.zip" -DestinationPath . -Force
.\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\.venv\Scripts\python.exe -m streamlit run source\app.py
```

**Check in the app:**
1. Upload two or three real bills and compare the details with the images.
2. Type one question and pick one common question, then edit and copy the draft.
3. On **Generate CSV files**, generate from `data\test\bills`. It should report 10 and 120 rows.

**Then commit and push:**
```powershell
git add .
git status
git commit -m "Stage 8: helpdesk app"
git push
```
Check that `git status` lists no `.env` or bill images before you commit.

**Submit the GitHub link as soon as the push works.** The repo is already public, you can resubmit until 11:59 PM tonight, and only the latest submission is scored. Then start stage 9 in a new chat with "Do stage 9".
