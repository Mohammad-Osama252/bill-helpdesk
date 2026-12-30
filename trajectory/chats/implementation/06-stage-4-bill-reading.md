# Stage 4 bill reader eval

Tool: Claude. Started: 2026-12-30.

## User

Do stage 4: Attaching the 5 training bills, `source/core/llm.py` and `source/core/config.py`.

## Claude

_[used tool: Projects]_

I'll build stage 4 (bill reading and eval). First I'm checking for the stage 3 schema and answer key, which weren't attached.

_[used tool: Bash]_

The repo has stage 3 committed, so I have everything I need. Next I'm installing the pinned SDK to check the exact structured-output call, not writing it from memory.

_[used tool: Bash]_

_[used tool: WebFetch]_

_[used tool: Bash]_

_[used tool: WebSearch]_

_[used tool: Bash]_

The call shape checks out. This workspace can't reach Gemini, so I'll build the reader and test it offline with stand-in model replies, and you'll run the real read on your machine.

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: SendUserFile]_

Stage 4 is built: the bill reader and an eval script that scores it against the answer key. All 15 tests pass here with stand-in model replies, but **nothing has been run against Gemini**, because this workspace can't reach it.

**Run it** (PowerShell, from the repo root). Unzip `bill-helpdesk-stage4.zip` over the repo, replacing files, then:

```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
.\.venv\Scripts\python.exe source\eval.py KESC_0008
.\.venv\Scripts\python.exe source\eval.py
```

The first `eval.py` line tries one bill, so a key or schema problem shows up early. The second scores all five from `data\train\bills\`. **Paste its output back here** and I'll fix the differences.

**What changed**
- `source/core/reader.py` (new): the reading prompt, layout rules applied in code, one retry on a bad reply, and a cache so repeat runs don't use up quota.
- `source/core/llm.py`: now requests structured JSON and retries on rate limits or a busy server. `config.py` is unchanged.
- `source/eval.py` and `source/tests/test_reader.py` (new).
- README, SPEC, the trajectory prompts and, in the project, `STATUS.md` are updated.

**Possible differences in the eval**
- **LESCO_0005, July 2025 units:** the header overlaps the figure, so the answer key says unreadable. The model may read 781.
- **Answer key:** I transcribed it from the images and you haven't checked it, so a difference could be the key's mistake. Compare with the bill before changing anything.

Once the results look right, commit and push:

```powershell
git add source trajectory
git commit -m "Stage 4: bill reading and eval"
git push
```

Today is the deadline (11:59 PM PKT), so run the eval as soon as you can.

## User

PS C:\dev\bill-helpdesk> cd source
PS C:\dev\bill-helpdesk\source> cd ..                                                                                   PS C:\dev\bill-helpdesk> .\.venv\Scripts\python.exe source\eval.py KESC_0008
KESC_0008: Level 1 18/18, other differences 0

Level 1 fields matching the answer key: 18/18
PS C:\dev\bill-helpdesk> .\.venv\Scripts\python.exe source\eval.py

IESCO_0004: Level 1 18/18, other differences 0

KESC_0004: Level 1 18/18, other differences 0

KESC_0008: Level 1 18/18, other differences 0

LESCO_0005: Level 1 18/18, other differences 2
  extra history 2025-07 billed_amount: expected -35552, got None
  extra history 2025-07 unreadable: expected ['units'], got ['billed_amount', 'units']

LESCO_0006: Level 1 18/18, other differences 0

Level 1 fields matching the answer key: 90/90

## Claude

_[used tool: Projects]_

**The reader matched all 90 Level 1 fields on the five training bills**, so stage 4 is done. Expect somewhat lower accuracy on the test bills, because I wrote the prompt with these five in view.

The one difference is harmless. On LESCO_0005, the July 2025 billed amount is overlapped by the column header, and the model marked it unreadable instead of reading -35552. It's a history value, so it doesn't go into `level1.csv`, and I'd leave it rather than tune the prompt to one bill.

The unit tests didn't run, since the output goes from `cd ..` straight to `eval.py`. Run them, then commit:

```powershell
cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..
git add source trajectory
git commit -m "Stage 4: bill reading and eval"
git push
```

You should see 15 tests pass. If they do, start a new chat and say **"Do stage 5"**. No attachments are needed, as the code will be on GitHub. I've updated `STATUS.md` in the project.

You have about 12 hours until the deadline. Stages 5 to 8 come next, and it's worth submitting as soon as both CSVs and a basic app work, since you can resubmit until 11:59 PM.
