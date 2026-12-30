# Stage 5

Tool: Claude. Started: 2026-12-30.

## User

Do stage 5

## Claude

I'll read STATUS.md, the participant guide and the playbook to see what stage 5 covers.

_[used tool: Projects]_

_[used tool: Bash]_

Stage 5 is the bill checks and Q1 to Q12 calculations, with tests. Stage 4 is on GitHub, so I'm building on that.

_[used tool: TaskCreate]_

_[used tool: Bash]_

## User

Do stage 5

## Claude

The 28 tests pass. Before finishing, I'm reading the actual output for the trickier bills and fixing two edge cases I spotted on review.

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: SendUserFile]_

_[used tool: TaskUpdate]_

Stage 5 is built: the four bill checks with case status, and the calculations behind Q1 to Q12. All 30 tests pass on Linux, but I haven't run them on Windows. Nothing is committed or pushed yet.

Unzip `stage5.zip` over your repo root, then run this in PowerShell from there:

```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
git add source trajectory
git commit -m "Stage 5: bill checks and question calculations" -m "Co-Authored-By: Claude Sonnet 5.6 <[removed]>" -m "Claude-Session: [removed]"
git push
```

| File | What it does |
| --- | --- |
| `source/core/checks.py` | Units, charges, taxes and current-bill checks, then Ready or Needs review |
| `source/core/facts.py` | Figures and caveats for each question, or why the bill can't answer it |
| `source/tests/test_facts.py` | Tests against numbers worked out by hand |
| `source/README.md`, `trajectory/prompts/agent-prompts.md` | Updated status line and this stage's prompt |

Things to know:
- **IESCO_0004 shows Needs review.** Its FPA line is printed outside the charges total, so the charges check doesn't match, and the note says why.
- **Monthly set-aside (Q11) can look high.** On LESCO_0006 it comes to PKR 23,272 against a current bill of PKR 5,501, probably because past billed amounts include arrears. This follows our spec, and the answer needs to say so.
- **The tests use the answer key, not live model reads.** A misread bill would still give wrong figures. You haven't spot-checked the key, so compare a few values with the images if you have time.

**Deadline is tonight at 11:59 PM PKT**, with answers, CSVs, the app and submission still to do. After you push, start a new chat with "Do stage 6". Aim to submit a first complete version well before the evening, since you can resubmit until the deadline.
