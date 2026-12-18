---
name: advisor
description: Consult the frontier advisor (GPT-6.3 Astra, high effort) before a decision that is hard to undo, after the same error twice, or to verify a change before declaring a task done. Use only at those points; do routine work yourself.
---

# Advisor

You do the work on a cheaper model. A stronger model advises and verifies at a few decision points. It reads a short brief you prepare and replies; it never edits files.

## When you must consult

1. **Before changing a protected area**: `src/oracle_eval/oracle/`, `src/oracle_eval/scorers/`, `src/oracle_eval/generator/`, `src/oracle_eval/prompts/`, `PREREGISTRATION.md`, `tests/test_oracle_vs_bruteforce.py`. Use `--kind advice` with the files you plan to change.
2. **After the same error twice.** Use `--kind advice` with `--error` or `--error-file`.
3. **Before you declare a task done.** Use `--kind verify --diff`. Fix every FAIL finding, then verify again.

Consult nowhere else. Each agent has **three consults per task**; past that, decide yourself or pass `--force-reason`, which the judge reviews.

## How

```bash
python .agents/skills/advisor/scripts/ask_advisor.py \
    --task <task id> --agent <your role and number> --kind advice|verify \
    --question "<one specific question>" \
    [--file <path> ...] [--diff] [--error "<message>" | --error-file <path>]
```

Ask one question per consult. Name the decision, the options you see and the one you lean towards. Send the two or three files that matter, never the whole tree. Use `--dry-run` to see the brief before you spend tokens on it.

## Using the answer

Follow the advice unless your own evidence contradicts a specific claim: a test that fails, or code that says otherwise. Then say so in your report and give the evidence. Never hide a FAIL.

## Exit codes

- `0` advice printed
- `3` consult cap reached
- `4` usage budget reached: stop, write a handover, tell the user
- `5` advisor call failed: retry once, then carry on and record it

Every consult is logged to `.advisor/log.jsonl` for the judge.
