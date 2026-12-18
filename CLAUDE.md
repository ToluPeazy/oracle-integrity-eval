# Working rules for Claude Code in this repository

## Advisor

This project enables Claude Code's built-in advisor (`advisorModel: opus` in `.claude/settings.json`). Subagents inherit it. Consult the advisor only at these points:

1. Before changing `src/oracle_eval/oracle/`, `src/oracle_eval/scorers/`, `src/oracle_eval/generator/`, `src/oracle_eval/prompts/`, `PREREGISTRATION.md` or `tests/test_oracle_vs_bruteforce.py`.
2. After the same error twice.
3. Before declaring a task done, or before a judge or governor verdict.

Do routine work without it. If the advisor's guidance conflicts with evidence you have (a failing test, the code itself), say so and give the evidence.

## Usage budget

A hook pauses all tool calls when the 5-hour window reaches 80% or the weekly window reaches 90% (`tools/agent_guard/budget.json`). When a tool call is blocked with `USAGE BUDGET REACHED`, stop: start no new tool calls or subagents, write a short handover of what is done and what is next, and tell the user.

## Attribution

No AI attribution anywhere: no co-author trailers, no "generated with" lines, in commits, files or pull requests.
