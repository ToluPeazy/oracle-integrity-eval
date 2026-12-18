# Working rules for Claude Code in this repository

Claude Code's job here is adjudication: it verifies, cross-checks and judges work that Codex built, fixes what the judge approves, and gives a go or no-go before Tolu pushes. The kickoff prompt is `docs/team/claude_kickoff.md`; the agents are in `.claude/agents/`.

## Models and advisor

The main model is Sonnet (`model: sonnet`), with Opus as the advisor (`advisorModel: opus`), both set in `.claude/settings.json`. Subagents run on Sonnet and inherit the advisor.

The advisor reviews everything that leaves an agent:
1. every finding, before it is reported;
2. every clean result, before it is reported;
3. every edit, before it is made to `src/oracle_eval/` or `tests/test_oracle_vs_bruteforce.py`, and every fix, after it is made;
4. every task verdict and the final go or no-go.

Output the advisor has not reviewed is not finished. If the advisor's guidance conflicts with evidence you hold, such as a test result or the code itself, report both and say which you followed.

Each advisor call re-reads the whole conversation. Keep each subagent to one task and keep reports short, so those re-reads stay cheap.

## Usage budget

A hook pauses all tool calls when the 5-hour window reaches 80% or the weekly window reaches 90% (`tools/agent_guard/budget.json`). When a tool call is blocked with a usage-budget message, stop: start no new tool calls or subagents, write a short handover of what is done and what is next, and tell the user.

## Attribution

No AI attribution anywhere: no co-author trailers, no "generated with" lines, in commits, files or pull requests.
