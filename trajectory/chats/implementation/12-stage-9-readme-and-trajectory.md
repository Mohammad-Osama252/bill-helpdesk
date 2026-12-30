# Stage 9 README and trajectory

Tool: Claude. Started: 2026-12-30.

## User

Do stage 9

## Claude

I'll start with the guide, STATUS.md and the playbook to see what stage 9 requires and where the project stands.

_[used tool: Projects]_

The stage is README, trajectory and demo, due at 11:59 PM tonight. Next I'll check what's actually in the public repo and on your computer.

_[used tool: Bash]_

_[used tool: ToolSearch]_

Stage 8 is already pushed. Next is a fresh-clone test plus a review of the code and prompts that the README has to describe accurately.

_[used tool: Bash]_

_[used tool: mcp__remote-devices__get_device_info]_

_[used tool: SendUserMessage]_

_[used tool: Bash]_

The README's one-line test command fails because `tests/` isn't a package, so I'm restoring the original form that works and retesting.

_[used tool: Bash]_

_[used tool: Projects]_

_[used tool: SendUserFile]_

_[used tool: Projects]_

The stage 9 files are written, but **you can't make your final submission yet**: `trajectory/chats/` is still empty, and the guide requires your chat history there. `stage9.zip` has the final README, the trajectory index and a script that converts your Claude export.

In a fresh Linux install following the README, all 67 tests pass, the CSV validator passes and the app starts. I haven't tested on Windows, made any Gemini calls, or run the export script on a real Claude export.

## Do these in order
1. **Extract and push** (from the repo root; change the ZIP path if needed):
```powershell
Expand-Archive $HOME\Downloads\stage9.zip -DestinationPath . -Force
cd source; ..\.venv\Scripts\python.exe -m unittest discover -s tests; cd ..
git add -A; git status
git commit -m "Stage 9: README and trajectory"; git push
```
2. **Add your Claude chats** when the export email arrives. The first command lists them; replace `1,3-5` with the numbers of the challenge chats:
```powershell
.\.venv\Scripts\python.exe source\export_chats.py $HOME\Downloads\export.zip
.\.venv\Scripts\python.exe source\export_chats.py $HOME\Downloads\export.zip --pick 1,3-5
```
   The script removes keys, emails and SharePoint links, but **read the files before pushing** because the repo is public. If the export hasn't come by about 10:30 PM, paste the chats into `.md` files in that folder.

3. **Add your Gemini research chat** to the same folder as `gemini-research.md`.
4. **Check the README's AI usage section.** It lists only Claude and Gemini, so add Cursor, Copilot or anything else you used.
5. **Commit and push again**, then submit the GitHub link before 11:59 PM.

## Check these against the bill images
I found these in the generated results and haven't changed them:
- **LESCO_0001 and LESCO_0002:** Q4 gives the late-payment date as "01--CT", probably 1 October. Q3 says the fuel adjustment is "on 0 units".
- **IESCO_0002:** units for August 2025 weren't read, so Q5 has no comparison.
- **KESC_0005:** both meter readings are null.

If any are wrong, send me those images. A fix means changing the code and rerunning, not editing the CSVs.

## Optional demo (up to 3 minutes)
Save it as `demo/demo.mp4`, and keep `source\.env` off screen. Show these in order:
1. Start the app and upload two bills.
2. Show the case list, a bill image and its details.
3. Show the bill check and status.
4. Ask two or three questions and show a draft reply.
5. Generate both CSVs, which should be quick if the replies are still cached.

## User

Does all things are implement for the uploaded guide/playbook except claude chats?

## Claude

I'll check the code I haven't read yet, and whether stage 9 is pushed, before answering.

_[used tool: Bash]_

**Yes for the code: every required feature in the guide is built. The submission itself isn't complete yet,** and the Claude chats aren't the only thing missing. Stage 9 also isn't on GitHub: the latest commit there is still stage 8 (8:36 PM).

| Guide requirement | State |
| --- | --- |
| Level 1 and Level 2 CSVs | Done: 10 and 120 rows, validator passes. Accuracy on the test bills hasn't been checked against the images |
| All 8 app features (7.1) | Built. I haven't seen confirmation that you ran the app on Windows with real bills |
| Four bill checks and case status (7.2) | Built, with one small gap below |
| `.env.example` and pinned versions | Done and pushed |
| Final README | Written, **not pushed** |
| API and coding agent prompts | Pushed, but the agent prompts for **stages 2 and 3 are missing** |
| Chat history | **Missing:** your Claude chats and the Gemini research chat |
| Portal submission | Not confirmed |
| Demo video | Not made; optional but encouraged |

**The small gap:** the guide wants "Can't check" when a charge or tax line is unreadable. The app doesn't record unreadable lines, so that bill could show "Doesn't match" instead. It would still be sent for review, so I wouldn't risk changing it tonight.

**Playbook:** all the main parts are done. The demo and its last step, a full run from a fresh clone, remain. I tested the install, app start and unit tests on Linux, but not reading real bills with Gemini.

**Stretch goals (all optional):** the app has a basic consumption chart, but doesn't point out unusual months. Urdu replies, highlighting values on the image, sorting and filtering by status, and a public link aren't built.

**What to do next:**
1. Push `stage9.zip` and submit the link now, so you have a valid entry in.
2. Run the app on Windows with two real bills: read them, ask a question and generate the CSVs.
3. Check the flagged bills against their images: LESCO_0001, LESCO_0002, IESCO_0002 and KESC_0005. This is the most likely place to gain marks.
4. Add the chats and the stage 2 and 3 prompts, then push again before 11:59 PM.

If you attach those four images here, I can check them against the results now.
