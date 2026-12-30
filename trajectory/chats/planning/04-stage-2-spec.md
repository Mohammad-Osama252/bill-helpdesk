# Expand-Archive command on Windows

Tool: Claude. Started: 2026-12-29.

## User

Read the guide and STATUS.md. Do stage 2: AGENTS.md, SPEC.md and the meaning of Q1 to Q12. I'm on Windows.

## Claude

I'll read STATUS.md and the participant guide, then write AGENTS.md, SPEC.md and the Q1–Q12 meanings.

_[used tool: Projects]_

_[used tool: Bash]_

## User

Read the guide and STATUS.md. Do stage 2: AGENTS.md, SPEC.md and the meaning of Q1 to Q12. I'm on Windows.

## Claude

I had drafted AGENTS.md and SPEC.md but hadn't sent them. I'll check that STATUS.md hasn't changed, then finish.

_[used tool: Projects]_

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: SendUserFile]_

Stage 2 is written: `AGENTS.md` and `SPEC.md` are in `bill-helpdesk-stage2.zip`, and I saved copies to the project and updated `STATUS.md`. If the deadline is tonight at 11:59 PM PKT, as the guide's schedule says, you have under 15 hours. The guide also says Sunday, so check the portal.

**What each question will mean**

| Q | Answer we'll give |
| --- | --- |
| 1 Solar or standard? | Net-metered only if the bill prints import/export, a net-metering label or an export credit. A credit balance alone doesn't count. |
| 2 Highest month | From the previous 12 months, noting this month if it's higher |
| 3 FPA/FCA | Amount and printed month, with tax on FPA kept separate. The month is never guessed. |
| 4 Late surcharges | Each printed late amount, and how much more it is than the on-time amount |
| 5 Same month last year | Difference in units and percent |
| 6 Average | Previous months only, then this month against that average |
| 7 Summer vs winter | June–August against December–February, totals and monthly averages |
| 8 Paying every bill? | Blank or short payments are reported as "no payment shown", without accusing |
| 9 Last 3 months | Includes this month: up, down or mixed |
| 10 Next month | Estimate from the same month last year, with averages as a cross-check |
| 11 Monthly set-aside | Average of this bill and the 11 before it |
| 12 Same units as last month | Gives both readings: this bill's units and the previous calendar month's |

For net-metered bills, the readings are the import ones. For peak/off-peak meters with no printed total, the readings are `null` rather than added up. The guide covers neither, so both are my assumptions.

**Install and test (PowerShell, from the repo root)**

Put the zip in the repo root, then run:

```powershell
Expand-Archive bill-helpdesk-stage2.zip -DestinationPath . -Force

# Blank original templates, so a fresh clone has the 12 questions
New-Item -ItemType Directory -Force source\templates | Out-Null
foreach ($f in "level1.csv","level2.csv") {
  Copy-Item (Get-ChildItem data -Recurse -Filter $f | Select-Object -First 1).FullName source\templates\
}

(Import-Csv source\templates\level1.csv).Count      # expect 10
(Import-Csv source\templates\level2.csv).Count      # expect 120
Test-Path source\AGENTS.md, source\docs\SPEC.md     # expect True, True

git add .gitignore .gitattributes source trajectory
git status --short
git ls-files | Select-String '\.env$|^data/'        # expect nothing
git commit -m "Stage 2: spec, agent rules and templates"
```

I haven't run these on Windows, and I haven't checked the spec against the bill images. Your private GitHub repo also still needs confirming, so push after this commit.

**Next:** start stage 3 in a new chat and attach the five training bills.

## User

Am I running the command correctly ?
PS C:\Users\[removed]\Downloads> Expand-Archive bill-helpdesk-stage2.zip -DestinationPath . -Force
PS C:\Users\[removed]\Downloads>

## Claude

The command worked (PowerShell prints nothing when `Expand-Archive` succeeds), but you ran it in `Downloads`. It needs to run in your project folder, the one containing `source\check_setup.py`. Check where that is:

```powershell
Get-ChildItem C:\Users\[removed] -Recurse -Filter check_setup.py -ErrorAction SilentlyContinue | Select-Object FullName
```

The project folder is the one **above** `source`. For example, if it shows `C:\Users\[removed]\Downloads\bill-helpdesk\source\check_setup.py`, run:

```powershell
cd C:\Users\[removed]\Downloads\bill-helpdesk
Expand-Archive C:\Users\[removed]\Downloads\bill-helpdesk-stage2.zip -DestinationPath . -Force
Test-Path source\check_setup.py, source\AGENTS.md, source\docs\SPEC.md   # expect True, True, True
```

Use your own path in the `cd` line. If all three show `True`, continue with the rest of the commands from that folder.

If it shows `C:\Users\[removed]\Downloads\source\check_setup.py`, then `Downloads` is your project folder and you were already in the right place.

Paste the output here if you're unsure.

## User

PS C:\Users\[removed]\Downloads> cd C:\dev\bill-helpdesk
PS C:\dev\bill-helpdesk> Expand-Archive C:\Users\[removed]\Downloads\bill-helpdesk-stage2.zip -DestinationPath . -Force
PS C:\dev\bill-helpdesk> Test-Path source\check_setup.py, source\AGENTS.md, source\docs\SPEC.md   # expect True, True, True
True
True
True
PS C:\dev\bill-helpdesk>

## Claude

All three are `True`, so the files are in the right place. Now add the templates and check them. Run this in the same window:

```powershell
New-Item -ItemType Directory -Force source\templates | Out-Null
foreach ($f in "level1.csv","level2.csv") {
  Copy-Item (Get-ChildItem data -Recurse -Filter $f | Select-Object -First 1).FullName source\templates\
}
(Import-Csv source\templates\level1.csv).Count      # expect 10
(Import-Csv source\templates\level2.csv).Count      # expect 120
```

If you see **10** and **120**, commit:

```powershell
git add .gitignore .gitattributes source trajectory
git status --short
git ls-files | Select-String '\.env$|^data/'        # expect nothing
git commit -m "Stage 2: spec, agent rules and templates"
```

Paste the output here, including any red error text. After that we'll check the private GitHub repo.

## User

PS C:\dev\bill-helpdesk> New-Item -ItemType Directory -Force source\templates | Out-Null
PS C:\dev\bill-helpdesk> foreach ($f in "level1.csv","level2.csv") {
>>   Copy-Item (Get-ChildItem data -Recurse -Filter $f | Select-Object -First 1).FullName source\templates\
>> }
PS C:\dev\bill-helpdesk> (Import-Csv source\templates\level1.csv).Count      # expect 10
10
PS C:\dev\bill-helpdesk> (Import-Csv source\templates\level2.csv).Count      # expect 120
120
PS C:\dev\bill-helpdesk> git add .gitignore .gitattributes source trajectory
warning: in the working copy of 'source/AGENTS.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/docs/SPEC.md', LF will be replaced by CRLF the next time Git touches it
PS C:\dev\bill-helpdesk> git status --short
A  source/AGENTS.md
A  source/docs/SPEC.md
A  source/templates/level1.csv
A  source/templates/level2.csv
PS C:\dev\bill-helpdesk> git ls-files | Select-String '\.env$|^data/'        # expect nothing
PS C:\dev\bill-helpdesk> git commit -m "Stage 2: spec, agent rules and templates"
[main fcd64e4] Stage 2: spec, agent rules and templates
 4 files changed, 296 insertions(+)
 create mode 100644 source/AGENTS.md
 create mode 100644 source/docs/SPEC.md
 create mode 100644 source/templates/level1.csv
 create mode 100644 source/templates/level2.csv

## Claude

_[used tool: Projects]_

Stage 2 is committed (`fcd64e4`). The LF/CRLF warnings are harmless, and the check for `.env` and `data/` found nothing. I've updated `STATUS.md`.

One thing is left, the private GitHub repo. Check whether it's already connected:

```powershell
git remote -v
```

- **If it shows a GitHub address**, run `git push -u origin main`.
- **If it shows nothing**, go to https://github.com/new, name it `bill-helpdesk`, choose **Private**, and leave README, .gitignore and license unticked. Then run this with your GitHub username:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/bill-helpdesk.git
git push -u origin main
```

A browser window may ask you to sign in. The repo has to be **public** before you submit.

Once the push works, open a new chat for stage 3 and attach the five training bills from `data`: IESCO_0004, KESC_0004, KESC_0008, LESCO_0005 and LESCO_0006. With the deadline possibly tonight, start it soon.

## User

PS C:\dev\bill-helpdesk> git push -u origin main
Enumerating objects: 11, done.
Counting objects: 100% (11/11), done.
Delta compression using up to 4 threads
Compressing objects: 100% (8/8), done.
Writing objects: 100% (9/9), 5.40 KiB | 1.08 MiB/s, done.
Total 9 (delta 2), reused 0 (delta 0), pack-reused 0 (from 0)
remote: Resolving deltas: 100% (2/2), completed with 2 local objects.
To https://github.com/Mohammad-Osama252/bill-helpdesk.git
   bba2cc0..fcd64e4  main -> main
branch 'main' set up to track 'origin/main'.

## Claude

_[used tool: Projects]_

The push worked and stage 2 is finished. `main` on GitHub is now at `fcd64e4`, and `STATUS.md` is updated.

Start **stage 3** in a new chat in this project. Attach the five training bills and send:

> Read the guide, STATUS.md and source/docs/SPEC.md. Do stage 3: data schema and hand-checked answer key. I'm on Windows.

The bills should be in `C:\dev\bill-helpdesk\data`: IESCO_0004, KESC_0004, KESC_0008, LESCO_0005 and LESCO_0006.
