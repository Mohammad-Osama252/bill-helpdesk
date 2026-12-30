# Stage 6 answering build

Tool: Claude. Started: 2026-12-30.

## User

Do stage 6

## Claude

Starting stage 6: I'll read the status file and playbook to see what it covers.

_[used tool: Projects]_

_[used tool: mcp__claude-code-remote__add_repo]_

_[used tool: Bash]_

Stage 5 is on GitHub. Reading the code now, then I'll build the answering step.

_[used tool: Bash]_

_[used tool: SendUserFile]_

_[used tool: Projects]_

Stage 6 is written and the 44 tests pass on Linux. I haven't run it against real Gemini (no API key here) or on Windows.

**How answering works:** Python calculates the figures and writes a plain answer to each question, then Gemini rewords it. If the rewording adds an unknown number, drops a key figure or says the customer didn't pay, the plain answer is used instead. Typed questions for the app are handled too.

**To test,** download `stage6.zip` and run this from the repo root (change the zip path if yours differs):

```powershell
Expand-Archive "$HOME\Downloads\stage6.zip" -DestinationPath . -Force

cd source
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..

.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png
.\.venv\Scripts\python.exe source\ask.py data\train\bills\IESCO_0004.jpg
.\.venv\Scripts\python.exe source\ask.py data\train\bills\LESCO_0006.png
.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png --question "What am I paying before taxes?"
```

Check the answers against the bills, and look at the last line of each full run, which shows how many answers used Gemini's wording. If many say `[built-in]`, paste me the output. Then commit and push:

```powershell
git add source trajectory
git commit -m "Stage 6: answering Q1 to Q12"
git push
```

**Check one answer:** for LESCO_0006, Q11 says to set aside PKR 23,272 a month, while this month's bill is only PKR 5,501. It follows our rule of averaging the billed amounts, and the answer warns that earlier amounts may include arrears.

**Time:** the deadline is 11:59 PM tonight, and the CSVs, app and submission are still to do. Once you've pushed, start a new chat with "Do stage 7".

## Claude

Results look good: the typed answer matches the guide's own sample figures (PKR 2,860.62 and 83.4%). I'm fixing three small things it showed.

_[used tool: Bash]_

_[used tool: SendUserFile]_

_[used tool: Projects]_

Stage 6 works on your machine: Gemini's wording was used for 32 of the 36 answers, and the other 4 safely fell back to the plain answer. I didn't check these against the bill images, so give them a quick look.

**Fixed in the new `stage6.zip`:**
- **Summer/winter (Q7):** it fell back on all three bills only because Gemini wrote "three" as "3".
- **Payments (Q8):** the plain answer now opens with a direct response before the figures.
- **Typed questions:** answers should now stick to what was asked, without extras like your "PKR -0.53" arrears.

The 44 tests pass here, but I haven't rerun these fixes against Gemini. Unzip again and commit (if your browser saved it as `stage6 (1).zip`, use that name):

```powershell
Expand-Archive "$HOME\Downloads\stage6.zip" -DestinationPath . -Force
.\.venv\Scripts\python.exe source\ask.py data\train\bills\KESC_0008.png
git add source trajectory
git commit -m "Stage 6: answering Q1 to Q12"
git push
```

On that run, Q7 should now show `[model]`. After pushing, start a new chat with **"Do stage 7"** (the two CSVs).
