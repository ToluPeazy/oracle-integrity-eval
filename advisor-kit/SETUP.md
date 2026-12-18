# Windows setup

Start PowerShell at the repository root. Extract the zip into advisor-kit if needed.
Use Python 3.11+ and a signed-in Codex CLI supporting both models. Check /model for account access.

~~~powershell
python --version
codex --version
python -B advisor-kit/tests/test_advisor_kit.py
python advisor-kit/install.py .
git status --short
python .agents/skills/advisor/scripts/ask_advisor.py --task smoke --agent worker --kind advice --question "Which invariant matters?" --file README.md --dry-run
codex -m gpt-6.1-terra -c 'model_reasoning_effort="medium"'
~~~

Trust the checkout if appropriate. Open /hooks and review and trust both commands.
Restart from the root and check /hooks again. Use $advisor at the three points in AGENTS.md.
If pytest is installed, run python -m pytest tests/test_advisor_kit.py after installation.
Keep the kit outside the checkout after installing to avoid duplicate test discovery.
If existing files conflict, merge the rules, hooks and config as a unit. The original budget schema differs.
Never enable both guards together.

ADVISOR_MODEL changes the advisor. ADVISOR_CODEX_BIN selects a trusted executable or test Python script.
For an intentional bypass set $env:AGENT_GUARD_OVERRIDE='1' before starting Codex.
Exit Codex and run Remove-Item Env:AGENT_GUARD_OVERRIDE to restore checks for new processes.

# Comparison with the GitHub default branch

| Area | Existing version | Independent version and recommendation |
|---|---|---|
| Cap | Reads JSONL before launching | SQLite reserves attempts atomically. Prefer this for parallel workers. Crashed launches consume an attempt. Existing counts are not migrated. |
| Audit | Early returns skip logging | Log previews, pauses and refusals too. Prefer this for auditability. Keep .advisor private. |
| Brief | Embedded project rules, error first, shared file allowance | Reads AGENTS.md and redistributes unused space, error last. Prefer this for freshness. Keep rules short to avoid clipping. |
| Verification | More explicit severity ordering | Prefer original ordering plus the new insufficient-evidence rule. Both rely on model compliance. |
| Execution | Temporary output outside repo, longer answer log | New version fails on empty output, uses UTF-8 and shorter logs. Prefer original external temp location if concurrent tools scan the checkout. |
| Budget | Separate shared policy module for Claude and Codex | Retain the original module for multiple clients. New single script is simpler for Codex alone. |
| Alerts | One last alert key per tool | Exclusive marker per length and reset avoids duplicate concurrent alerts. Prefer this, but failed delivery consumes the marker. |
| Fallback | Finds newest file even with valid transcript, missing usage may be silent | Prefer lazy fallback with warnings. Malformed hook JSON allows immediately. |
| Hooks | POSIX git root lookup and explicit timeout | Prefer original POSIX lookup for subdirectories. Both Windows commands assume root. |
| Configuration | Descriptive keys including reasoning_effort and timeout_seconds | Prefer original key names for compatibility. Replace paired scripts and configs together. |

# Limits

Session JSONL is undocumented as a stable contract. Newest may belong to another account or task.
A full transcript scan per hook can be slow. Missing readings allow work. Stale readings and in-flight
requests can overshoot. Blocking a prompt can prevent a chat handover. Notifications depend on OS settings.
A separate process still loads project instructions. The three-file limit is a prompt instruction.
Read-only workers may lack permission to log or launch Codex. Never submit sensitive diffs, files or errors.
Logs include questions, answer excerpts and diagnostics. A zero exit means output arrived, even for FAIL.
No real model, live hook trust or native notification delivery was exercised.
