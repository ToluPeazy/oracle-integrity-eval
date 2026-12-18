# Working rules for Codex in this repository

## Models

Work on GPT-6.1 Terra at medium effort. GPT-6.3 Astra at high effort is the advisor and verifier, reached only through the `advisor` skill (`.agents/skills/advisor/`).

## Advisor

Use $advisor only at these points. Consult before changing src/oracle_eval/oracle/, src/oracle_eval/scorers/, src/oracle_eval/generator/, src/oracle_eval/prompts/, PREREGISTRATION.md or tests/test_oracle_vs_bruteforce.py. Consult after the same error twice. Before declaring completion consult in verify mode with --diff. Include new untracked files explicitly with --file. Keep task and agent IDs stable. Never include secrets or transcripts. If paused, stop and give a handover in chat. Never claim verification after a failed or blocked consult.

## Project rules

Preserve oracle independence and exhaustive checks. Keep pilot data out of main analysis. Preserve frozen scenarios and manifest hashes. Date preregistration departures in DEVIATIONS.md.

## Usage budget

A hook pauses tool calls when the 5-hour window reaches 80% or the weekly window reaches 90% (`tools/agent_guard/budget.json`). When a call is blocked, or the advisor exits with code 4, stop: start no new tool calls or agents, write a short handover of what is done and what is next, and tell the user. Start Codex from the repository root: the hook command uses a relative path.

## Attribution

No AI attribution anywhere: no co-author trailers, no "generated with" lines, in commits, files or pull requests.
