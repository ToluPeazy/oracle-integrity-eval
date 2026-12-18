---
name: advisor
description: Consult a separate read-only advisor for protected changes, repeated errors and final verification.
---

Use $advisor only at these points. Consult before changing src/oracle_eval/oracle/, src/oracle_eval/scorers/, src/oracle_eval/generator/, src/oracle_eval/prompts/, PREREGISTRATION.md or tests/test_oracle_vs_bruteforce.py. Consult after the same error twice. Before declaring completion consult in verify mode with --diff. Include new untracked files explicitly with --file. Keep task and agent IDs stable. Never include secrets or transcripts. If paused, stop and give a handover in chat. Never claim verification after a failed or blocked consult.

Preserve oracle independence and exhaustive checks. Keep pilot data out of main analysis. Preserve frozen scenarios and manifest hashes. Date preregistration departures in DEVIATIONS.md.

From repository root run:

    python .agents/skills/advisor/scripts/ask_advisor.py --task T1 --agent worker --kind advice --question "Which invariant is at risk?" --file README.md

For verification use --kind verify --diff and ask whether the patch passes. Use --error or --error-file for failures. Preview with --dry-run. Three attempts per agent and task. Document any exception with --force-reason. Exit 3 means cap, 4 paused, 5 failure. Read the verdict even on exit 0.
