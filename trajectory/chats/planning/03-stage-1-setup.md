# Bill helpdesk stage 1 setup

Tool: Claude. Started: 2026-12-29.

## User

Read the participant guide, playbook, STATUS.md, level1.csv and
level2.csv. List the requirements and anything unclear or
contradictory, including any mismatch between the guide and the
CSV templates. Then start stage 1. I'm on Windows.

## Claude

_[used tool: Projects]_

I've read all five docs. Before listing the requirements and setting up stage 1, I'm checking that the model name and package versions in the plan are current.

_[used tool: WebSearch]_

_[used tool: WebFetch]_

_[used tool: Bash]_

_[used tool: WebSearch]_

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: SendUserFile]_

Stage 1 files are in `bill-helpdesk-stage1.zip`. **If the deadline is Wednesday, you have about 26 hours.** The guide says both Wednesday 30 December and Sunday, so assume Wednesday until the portal says otherwise.

## Requirements
- **Level 1:** `level1.csv` with 10 rows, one single-line JSON per bill with all 18 fields. Copy values as printed, use `null` if unavailable, and include no personal identifiers.
- **Level 2:** `level2.csv` with 120 answers, using only the bill. Show the figures used, label estimates and explain ambiguities.
- **App:** upload and view bills, case list, extracted details, four checks (±PKR 1) with status, questions, editable reply, CSV generation and clear errors.
- **Submission:** `output/`, `source/` (README, `.env.example`, pinned versions) and `trajectory/`, as a public GitHub repo or a ZIP up to 50 MB. The demo is optional.
- **Rules:** results come only from your code, all models and tools are disclosed, and ready-made invoice extractors are banned.

## Unclear or contradictory
**In the guide**
- The deadline day, and whether it opened Thursday or Friday.
- The resource links table is empty.
- The only Level 1 JSON example is cut off with `...`, so there's no complete worked answer.
- It doesn't say which readings or units to report for net-metered or multi-register (peak/off-peak) bills.
- Several questions are open to interpretation, such as "last month" (Q12), the fuel adjustment month (Q3) and which months count in averages (Q6, Q11). We'll settle these in stage 2.

**Guide against CSV templates**
- I found no mismatch in columns, row counts, bill IDs or the Q1–Q12 wording.
- The project copies are Markdown tables, not real CSVs. **Use the original downloaded files.**

**Playbook**
- It lists 10 stages and `STATUS.md` lists 9. I followed `STATUS.md`.
- It mentions starter code, which we aren't using.

## Stage 1: run this in PowerShell
You need Python 3.13, Git and a [Google AI Studio](https://aistudio.google.com/apikey) API key.

```powershell
Expand-Archive $HOME\Downloads\bill-helpdesk-stage1.zip -DestinationPath C:\dev
cd C:\dev\bill-helpdesk
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
Copy-Item source\.env.example source\.env
notepad source\.env
```

Put your key in `.env`. Copy the bills into `data\train\bills` and `data\test\bills`, and both CSVs into `data\test\csv`. Then run:

```powershell
.\.venv\Scripts\python.exe source\check_setup.py
git init -b main
git add -A
git check-ignore -v source/.env
git status
git commit -m "Stage 1: setup"
```

Every check line should say `OK`. `git status` should show nothing from `data\` and no `.env` (`.env.example` is fine). Then create a **private** GitHub repo and push; make it public before submitting.

**Tested so far (Linux only):** the missing-key message, the request format against a fake local server, and that Git ignores `.env`. Windows and a real Gemini call are untested.

The plan's model name, `gemini-helium`, is current: it arrived on December 18 as Hydrogen's successor and has a free tier. Google doesn't publish its free limits, so check yours in AI Studio.

I updated `STATUS.md`; stage 1 stays open until your check passes. Send me the output, without your key. Given the time left, start stage 2 in a new chat as soon as it passes.

## User

PS C:\Users\[removed] Expand-Archive $HOME\Downloads\bill-helpdesk-stage1.zip -DestinationPath C:\dev                         PS C:\Users\[removed] cd C:\dev\bill-helpdesk                                                                                 PS C:\dev\bill-helpdesk> py -3.13 -m venv .venv
[ERROR] No runtime installed that matches 3.13. Try running "py install 3.13".
PS C:\dev\bill-helpdesk> .\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
.\.venv\Scripts\python.exe : The term '.\.venv\Scripts\python.exe' is not recognized as the name of a cmdlet,
function, script file, or operable program. Check the spelling of the name, or if a path was included, verify that the
path is correct and try again.
At line:1 char:1
+ .\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
+ ~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : ObjectNotFound: (.\.venv\Scripts\python.exe:String) [], CommandNotFoundException
    + FullyQualifiedErrorId : CommandNotFoundException

PS C:\dev\bill-helpdesk> Copy-Item source\.env.example source\.env
PS C:\dev\bill-helpdesk>

## Claude

Python 3.13 isn't installed yet, so the virtual environment wasn't created and the next command had nothing to run. Your `.env` copy worked.

Run these one at a time, and stop if one shows an error:

```powershell
py install 3.13
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r source\requirements.txt
notepad source\.env
```

In Notepad, replace `your-api-key-here` with your Gemini key, then save and close. Don't paste the `Copy-Item` line again, as it would overwrite your key.

Next, copy the challenge files into these folders:

| Folder | Files |
| --- | --- |
| `C:\dev\bill-helpdesk\data\train\bills` | 5 training images |
| `C:\dev\bill-helpdesk\data\test\bills` | 10 test images |
| `C:\dev\bill-helpdesk\data\test\csv` | `level1.csv` and `level2.csv` |

`explorer data` opens that folder for you. If the folders are missing, create them with `mkdir data\train\bills, data\test\bills, data\test\csv`.

Then run the check:

```powershell
.\.venv\Scripts\python.exe source\check_setup.py
```

Send me what it prints, without your key.

## User

As I pasted the Gemini API Key into .env file by this file opening command.
'notepad source\.env'.

Output: 
PS C:\dev\bill-helpdesk> .\.venv\Scripts\python.exe source\check_setup.py
[OK] training bills: 5 of 5
[OK] test bills: 10 of 10
[OK] level1.csv: 10 of 10 rows
[OK] level2.csv: 120 of 120 rows
[OK] settings: model gemini-helium
[OK] text call: ready
[OK] image call: IESCO_0004.jpg -> IESCO
PS C:\dev\bill-helpdesk>

## Claude

_[used tool: Projects]_

Every check passed: the data files are all there, your key works, and Gemini read a training bill and identified it as IESCO.

One step is left in stage 1, saving the code to Git. Run these one at a time:

```powershell
git init -b main
git add -A
git check-ignore -v source/.env
git status
git commit -m "Stage 1: setup"
```

- `check-ignore` should print a line ending in `source/.env`, which means your key won't be committed.
- `git status` should list no `.env` (`.env.example` is fine) and nothing from `data/`.
- If `git` isn't recognised, install it with `winget install --id Git.Git -e`, then open a new PowerShell window and run `cd C:\dev\bill-helpdesk`.
- If the commit asks who you are, run `git config --global user.name "Your Name"` and `git config --global user.email "[removed]"`, then commit again.

Then create an empty **private** repository on [GitHub](https://github.com/new) named `bill-helpdesk`, without a README or `.gitignore`. Push to it, replacing `YOUR-USERNAME`:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/bill-helpdesk.git
git push -u origin main
```

After the push, start a new chat in this project with:

> Read the guide and STATUS.md. Do stage 2: AGENTS.md, SPEC.md and the meaning of Q1 to Q12. I'm on Windows. Deadline is Wednesday 11:59 PM PKT, so keep it tight.

Please also check the submission portal for the real deadline when you get a chance.
