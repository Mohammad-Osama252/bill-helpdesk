# Automating project testing with Claude

Tool: Claude. Started: 2026-12-30.

## User

I just build a project with claude, how to achieve the best test case, testing, finding bugs means how to perfectly automate the testing part to claude. I have the project which is running on my system and a sheet/client document for it to check and verify the best implement of them in the project. I have a claude pro plan ?

## Claude

I'll check the current setup steps for testing with Claude on a Pro plan.

_[used tool: view]_

_[used tool: web_search]_

You can automate most of this with **Claude Code**, which your Pro plan includes. It can read your project, run it, write tests and execute them. No tool finds every bug, but checking each client requirement against a test gets you a long way.

**Setup**

1. Download Claude Desktop, sign in with your Pro account and open the "Code" tab.
2. Select your project folder.
3. Create a `docs` folder inside it and put the client sheet there, preferably as CSV, Markdown or PDF.
4. Use Git and commit your work first, so you can undo any change.

**Run these prompts one at a time**

*1. Turn the client document into a checklist*
> Read docs/[file name] and the whole codebase. Create docs/traceability.md with every requirement numbered, where it's implemented, and its status: done, partial, missing or unclear. Don't change any code.

Check this list yourself. If Claude misreads a requirement here, the tests will be wrong too.

*2. Plan the test cases*
> For each requirement, write test cases covering normal use, invalid input, boundary values, permissions and failure cases. Take the expected results from the client document, not from what the code currently does. Save to docs/test-cases.md.

*3. Automate them*
> Set up automated tests that suit this project's stack, with unit, API and end-to-end tests (use Playwright if it's a web app). Put the requirement ID in each test name. Run them all.

*4. Report bugs before fixing*
> Create docs/bug-report.md with each failure, its requirement ID, severity, steps to reproduce and likely cause. Don't fix anything yet, and never weaken or delete a test to make it pass.

*5. Fix and retest*
> Fix the high severity bugs one at a time. After each fix, run the full test suite and update the traceability file.

**Make it repeatable**

Ask Claude: "Add the test commands and these testing rules to CLAUDE.md." It reads that file in later sessions, so afterwards you can just say "run the full test check and update the report."

**Tips**

- Use a test database and dummy accounts, never real client data or live payments.
- Start a new session for review and ask it to find requirements the tests miss. A fresh look catches more.
- Pro has usage limits, so for a big project, work through one module at a time.
- Manually check the key user flows and the design before delivering to the client.

If you tell me your tech stack (for example React and Node, Laravel or Flutter) and the sheet's format, I can tailor these prompts to it.
