# Working rules for Codex in this repository

## Models

Work on GPT-6.1 Terra at medium effort. GPT-6.3 Astra at high effort is the advisor and verifier, reached only through the `advisor` skill (`.agents/skills/advisor/`).

## Advisor

Use `$advisor` at exactly three points: before changing a protected area, after the same error twice, and to verify a change before declaring a task done. The skill lists the protected paths, the three-consult cap per agent per task, and the exit codes. Do routine work without it.

## Usage budget

A hook pauses tool calls when the 5-hour window reaches 80% or the weekly window reaches 90% (`tools/agent_guard/budget.json`). When a call is blocked with `USAGE BUDGET REACHED`, or the advisor exits with code 4, stop: start no new tool calls or agents, write a short handover of what is done and what is next, and tell the user.

## Attribution

No AI attribution anywhere: no co-author trailers, no "generated with" lines, in commits, files or pull requests.
