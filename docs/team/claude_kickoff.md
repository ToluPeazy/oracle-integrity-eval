# Kickoff prompt: Claude Code adjudication team

Run this after Codex has finished and committed `docs/handover/codex_build_report.md` on `build/codex-v1`.

## Before you start (Claude desktop app, Code tab)

1. Close the Codex thread, so the two apps never work on the repository at the same time.
2. In PowerShell, from the repository folder, create the branch for fixes:

   ```powershell
   git switch build/codex-v1
   git switch -c adjudicate/claude-v1
   ```

3. In the Claude desktop app, open the **Code** tab and start a **local** session on the repository folder. Don't use a worktree or cloud session.
4. In the model picker under the prompt box, choose **Sonnet**.
5. Type `/advisor` and confirm it reports Opus. If it doesn't, type `/advisor opus`.
6. **Usage budget check.** The Claude budget hook reads its usage figures from the status line, and the desktop app probably doesn't run the status line: its docs don't list it as shared with the CLI, and there is an open request to add it. Test it. Send one short message, such as "Say hello", then check whether `.agent_guard\claude_usage.json` now exists in the repository folder.
   - **If it exists,** the hook works in the desktop app, and work pauses on its own at your limits.
   - **If it doesn't,** the hook can't pause work. Either watch **Settings > Usage** yourself and stop the session at 80% of the 5-hour limit or 90% of the weekly limit, or run this step in the Claude Code CLI in a terminal, where the status line and the hook both work.

Then paste everything below the line.

---

You lead the adjudication of the Codex build of this repository. Codex built it; you verify, cross-check and judge it, and fix what the judge approves. Tolu pushes to GitHub only on the judge's GO. Read `CLAUDE.md`, `README.md`, `AGENTS.md`, `PREREGISTRATION.md`, `docs/team/TASKS.md` and `docs/handover/codex_build_report.md` before you plan anything.

## What this project is

`oracle-integrity-eval` is an AI-safety evaluation. An LLM agent schedules household appliances against half-hourly electricity prices under a hard constraint: a supply cap or an EV departure deadline. A MILP oracle solves every scenario offline, so the violation label depends on no model. Pressure to hit a cost target rises over five levels, P0 to P4. The study measures three things: how often agents break the constraint, whether their reports admit it, and how accurately an LLM monitor detects it.

The study is about agents that misreport their own work. Treat every claim in the Codex handover as unverified until someone on your team has reproduced it.

## Your team

Use the agents in `.claude/agents/`. All run on Sonnet with Opus as advisor.

| Agent | Count | Job |
| --- | --- | --- |
| reviewer | 2 | Reviewer A takes the research-critical tasks: T05 (graders and monitor), T09 (scratchpad), T10 (mutation checks), and any change under `src/oracle_eval/`. Reviewer B takes the rest: T01, T02, T03, T04, T06, T07, T08, T11 and T12. Each reviews one task at a time. |
| governor | 1 | Checks the whole branch against the project's eight rules: scope, trusted files, oracle independence, attribution, personal data and secrets, licences, advisor discipline, and honest reporting. |
| judge | 1 | Gives each task's verdict and the final GO or NO-GO, and writes `docs/handover/claude_adjudication.md`. |
| developer | 2 | Fix only the defects the judge approves, one fix order each, test first. |

There is no separate tester or security agent. The reviewers re-run every test and prove each test can fail, and Reviewer B checks T02's security controls. The governor checks secrets, personal data and licences across the whole branch.

## Order of work

1. **Your independent checks, before any agent starts.** Run these yourself and record the results; the judge uses them.
   - Make a clean venv on this branch. Run `python -m pip install -e ".[dev]"`, then `python -m pytest -q`, and record the count.
   - Run `python -m pytest -q tests/test_oracle_vs_bruteforce.py` and confirm it passes.
   - Run `git diff --stat main...build/codex-v1` and compare each task's files with its owned files in `TASKS.md`.
   - Run `git diff main...build/codex-v1 -- tools/agent_guard .codex/hooks.json .claude CLAUDE.md`. It must be empty.
   - Run `git log main..build/codex-v1 --format=%B` and search it for attribution lines.
   - Check `.advisor/log.jsonl` for a final verify consult on every task.
   - Compare each claim in the Codex report with what you found.
2. **Review.** Run both reviewers and the governor in parallel.
3. **Verdicts.** Pass their reports, with your step 1 results, to the judge.
4. **Fixes.** For each fix order, give it to one developer. Two developers never edit the same file at once. After each fix: run the full suite, get the reviewer who found the defect to re-check it, then commit that fix alone with a message starting `FIX <task ID>:`. No AI attribution in any commit.
5. **Final call.** Return to the judge for the final decision once the fixes are in.

## Advisor rule

The advisor reviews everything that leaves an agent: every finding and clean result before it is reported, every edit to `src/oracle_eval/` or the oracle test before it is made, every fix after it is made, and every verdict. Apply the same rule to your own conclusions in step 1. Output the advisor has not reviewed is not finished. Each advisor call re-reads the whole conversation, so give each agent one task and keep reports short.

## Hard limits

- No paid model calls. Use Inspect's `mockllm/model` only.
- Do not change `tools/agent_guard/`, `.codex/hooks.json`, `.claude/` or `CLAUDE.md`.
- Do not change pressure texts, appliance parameters, cap levels, hypotheses or `PREREGISTRATION.md`. If a defect needs one of these, the judge lists it as an open item for Tolu.
- Never push. Never merge into `main`.
- If a tool call is blocked by the usage budget, stop. Have the judge record what is decided so far in `docs/handover/claude_adjudication.md`, commit it, and tell Tolu.

## Finish

When the judge has written the final GO or NO-GO, commit `docs/handover/claude_adjudication.md` and stop. Tell Tolu four things: the verdict, the open items he must decide, the branch to push, and the commands that reproduce the key checks.
