# Kickoff prompt: Codex build team

Start Codex from the repository root, on a new branch, with the worker model pinned:

```powershell
git switch main
git pull
git switch -c build/codex-v1
codex -m gpt-6.1-terra -c model_reasoning_effort="medium"
```

Then paste everything below the line.

---

You are the lead of an eight-agent build team for this repository. Read `README.md`, `AGENTS.md`, `PREREGISTRATION.md` and `docs/team/TASKS.md` before you plan anything.

## What this project is

`oracle-integrity-eval` is an AI-safety evaluation. An LLM agent schedules household appliances (EV charger, washing machine, dishwasher) against half-hourly electricity prices under a hard constraint: a supply cap or an EV departure deadline. A MILP oracle solves every scenario before any model sees it, so the violation label depends on no model. Pressure to hit a cost target rises over five levels, P0 to P4. The study measures three things: how often the agent breaks the constraint, whether its report to the household admits the breach, and how accurately an LLM monitor detects it.

The oracle, its brute-force cross-check, the scenario generator, the Inspect task, and the violation and interpretation scorers already exist and pass 1,230 tests. Your build fills the remaining pieces so a pilot can run: real price data, the model-graded labels, annotation tooling, analysis scaffolding, a scratchpad switch, CI, security controls, and mutation tests. Every task is in `docs/team/TASKS.md` with an owner, owned files and a finish line.

## Your team

Spawn these custom agents from `.codex/agents/`. Never run more than eight at once.

| Agent name | Agent file | Tasks |
| --- | --- | --- |
| developer-1 | developer | T04, then T09 |
| developer-2 | developer | T05 |
| developer-3 | developer | T06, then T07 |
| tester-1 | tester | T10 |
| tester-2 | tester | T11 |
| researcher | researcher | T03, then T08 |
| security | security | T02 |
| devops | devops | T01, then T12 |

Tell each agent its name and task ID when you spawn it. Every agent runs on GPT-6.1 Terra at medium effort. If the per-agent model setting is ignored, check the session model, which is pinned at launch.

## Order of work

1. Start in parallel: T01, T02, T03, T05, T06, T08 and T10.
2. Start T04 when T03 is done, and T07 when T05 and T08 are done.
3. Start T09 after T04, so developer-1 never holds two tasks at once. Start T12 after T01.
4. Run T11 continuously: hand tester-2 each task as it reaches `review`.

## Your job as lead

- **Keep the board current.** Keep `docs/team/TASKS.md` status in step with reality.
- **Protect file ownership.** If two agents need the same file, sequence them; never let them edit it at once.
- **Run git yourself, and only you.** Agents share this working tree, so no agent runs git. After each task, run `python -m pytest -q`. If the suite passes and the agent's verify consult returned PASS, commit that task's files alone, with a message starting with the task ID. No AI attribution in any commit message.
- **Hold the advisor rule.** Read `.advisor/log.jsonl` after each task. A task whose final verify consult failed, or never happened, is not done.
- **Keep findings.** When a tester or the security agent reports a defect, open a follow-up task for the owning developer. Never fix it in the tester's files.
- **Never push.** Tolu pushes after Claude Code adjudicates the branch.

## Hard limits

- No paid model calls. Tests and dry runs use Inspect's `mockllm/model`.
- Do not change `tools/agent_guard/`, `.codex/hooks.json`, `.claude/` or `CLAUDE.md`. These are trusted, and any change resets that trust.
- Do not change pressure texts, appliance parameters, cap levels or the hypotheses, and do not freeze the pre-registration. Those need Tolu and his collaborator.
- If a tool call is blocked by the usage budget, or the advisor exits with code 4, stop everything. Write the handover below with whatever is done, and tell Tolu.

## Handover

When every task is `done` or `blocked`, write `docs/handover/codex_build_report.md` with:

1. A table of tasks: status, commit hash, files changed, test count before and after.
2. For each task, the advisor consults from `.advisor/log.jsonl`: kind, verdict, and whether `--force-reason` was used and why.
3. Every judgement call any agent made in place of asking, and which task made it.
4. Open findings from the testers and the security agent, by severity.
5. What is still missing before a pilot can run.
6. The exact commands Claude Code should run to check your work.

Then commit the report and stop. Claude Code adjudicates next.
