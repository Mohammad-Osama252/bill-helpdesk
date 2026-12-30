# Bill helpdesk stage 3 schema

Tool: Claude. Started: 2026-12-30.

## User

Do stage 3: data schema and hand-checked answer key. I'm on Windows. And the deadline is Wednesday 30-Dec 11:59 PM.

## Claude

I'll read STATUS.md, the guide and the templates first, then build the schema and answer key from your five bills. You have about 12.5 hours, since the deadline is tonight.

_[used tool: Projects]_

_[used tool: Bash]_

_[used tool: Read]_

_[used tool: Bash]_

_[used tool: Read]_

_[used tool: Bash]_

_[used tool: Read]_

Bills are read. Now writing the schema, the answer key and a test that re-adds every transcribed figure.

_[used tool: Bash]_

_[used tool: Write]_

_[used tool: Projects]_

_[used tool: Bash]_

_[used tool: SendUserFile]_

Stage 3 is ready in `bill-helpdesk-stage3.zip`: the data schema, an answer key for all 5 training bills, its tests and an updated SPEC.md. The 5 tests pass on Linux with Python 3.13, but I haven't run them on Windows or tried the schema with Gemini.

**Run it in PowerShell** (activate your virtual environment first if you use one, and change the zip path if it isn't in Downloads):

```powershell
cd C:\dev\bill-helpdesk
Expand-Archive "$HOME\Downloads\bill-helpdesk-stage3.zip" -DestinationPath . -Force
cd source
python -m unittest discover -s tests -v
```

If you see `OK`, commit and push:

```powershell
cd ..
git add source/core/schema.py source/tests source/docs/SPEC.md
git status
git commit -m "Stage 3: schema and answer key"
git push
```

`git status` should list all five JSON files and no `.env` or bill images.

**Judgment calls that could affect your score**

The guide doesn't settle these, so check that you agree:

| Bill | What I did | Effect |
| --- | --- | --- |
| IESCO_0004 | Counted the FPA of 267 as a charge line, although the printed net charges of 2,770 leave it out | The charges check shows "Doesn't match", so the case is "Needs review" |
| KESC_0004 | Left both readings null, since there are only separate peak and off-peak registers. Units are the printed 901 | The units check shows "Can't check" |
| LESCO_0005 | Left readings and units null, since its four registers have no labels | Scores lower if the organisers expected the first register |

The bills also corrected one planned rule: on KE bills, "Import Energy" is the solar export, not what you drew from the grid. SPEC.md now says so.

**Spot-check before stage 4:** I transcribed the key from the images, so compare a few history rows with the bills yourself, especially on LESCO_0006 with its many blank payments. On LESCO_0005, the July 2025 units may hide a minus sign behind the header, so I marked them unreadable.

**Next:** start stage 4 (bill reading) in a new chat, and attach the 5 bills, `core/llm.py` and `core/config.py`. With the deadline at 11:59 PM tonight, aim to submit a basic complete version early and resubmit as you improve it.

## User

PS C:\dev\bill-helpdesk> Expand-Archive "$HOME\Downloads\bill-helpdesk-stage3.zip" -DestinationPath . -Force
PS C:\dev\bill-helpdesk> cd source
PS C:\dev\bill-helpdesk\source> python -m unittest discover -s tests -v
test_five_files (test_answer_key.AnswerKey.test_five_files) ... ok
test_hand_worked_checks (test_answer_key.AnswerKey.test_hand_worked_checks) ... ok
test_history_order (test_answer_key.AnswerKey.test_history_order) ... ok
test_level1_json (test_answer_key.AnswerKey.test_level1_json) ... ok
test_register_arithmetic (test_answer_key.AnswerKey.test_register_arithmetic) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.014s

OK
PS C:\dev\bill-helpdesk\source> cd ..
PS C:\dev\bill-helpdesk>
>> git add source/core/schema.py source/tests source/docs/SPEC.md
warning: in the working copy of 'source/docs/SPEC.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/core/schema.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/answer_key/IESCO_0004.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/answer_key/KESC_0004.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/answer_key/KESC_0008.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/answer_key/LESCO_0005.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/answer_key/LESCO_0006.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'source/tests/test_answer_key.py', LF will be replaced by CRLF the next time Git touches it
PS C:\dev\bill-helpdesk> git status
On branch main
Your branch is up to date with 'origin/main'.

Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
        new file:   source/core/schema.py
        modified:   source/docs/SPEC.md
        new file:   source/tests/answer_key/IESCO_0004.json
        new file:   source/tests/answer_key/KESC_0004.json
        new file:   source/tests/answer_key/KESC_0008.json
        new file:   source/tests/answer_key/LESCO_0005.json
        new file:   source/tests/answer_key/LESCO_0006.json
        new file:   source/tests/test_answer_key.py

## Claude

That's all as expected: 5 tests pass, the staged list is right, and no `.env` or bill images are in it. The LF/CRLF warnings are harmless line-ending notices from Git on Windows.

Now commit and push:

```powershell
git commit -m "Stage 3: schema and answer key"
git push
```

Then start stage 4 in a new chat, attaching the 5 training bills, `source/core/llm.py` and `source/core/config.py`. You can paste this as the first message:

> Do stage 4: bill reading and eval. I'm on Windows. Deadline is today, 11:59 PM.
