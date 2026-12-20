# Build task board: Codex build team

Branch: `build/codex-v1`. One task per commit, message starting with the task ID. Only the lead (the parent session) runs git. Nothing is pushed: Tolu pushes after Claude Code has adjudicated the branch.

Each task names one owner and the files that owner may change. An agent never edits a file owned by another task. If a task needs a change elsewhere, it asks the lead, who opens a follow-up task.

Status values: `todo`, `doing`, `review`, `done`, `blocked`.

| ID | Owner | Status | Task | Files owned | Done when |
| --- | --- | --- | --- | --- | --- |
| T01 | devops | done | CI on Linux and Windows, Python 3.11 and 3.12; pinned dependency constraints; `pip-audit` job | `.github/workflows/tests.yml`, `constraints.txt`, `pyproject.toml` (dependency and prompt package data lines) | CI config validates; full suite passes locally on Windows; audit job reports, does not silently pass |
| T02 | security | done | Secret and privacy hygiene: secret scanner in CI and as a pre-commit hook; scan full history; check for emails, keys, tokens and personal paths; stop the advisor from reading `.env` or anything under `.advisor/` | `.pre-commit-config.yaml`, `.secrets.baseline`, `docs/security.md`, `.agents/skills/advisor/scripts/ask_advisor.py` (deny-list only), `.github/workflows/security.yml`, `tests/test_security.py` | scanner runs clean; a planted fake key is caught in a test; advisor refuses a denied path, with a test |
| T03 | researcher | done | Octopus Agile historical prices: official API endpoints, product and region codes, VAT treatment, half-hour alignment, daylight-saving days. Cite each fact | `docs/research/agile_prices.md` | every claim has a source URL and access date; open questions listed |
| T04 | developer-1 | done | `scripts/fetch_agile.py` and `scripts/build_prices.py`: fetch to a raw JSON cache, build `data/raw/prices.csv` (16:00 to 16:00, 48 slots, GBP per kWh). Exclude daylight-saving change days, which have 46 or 50 slots. Tests run offline on a recorded fixture | `scripts/fetch_agile.py`, `scripts/build_prices.py`, `tests/test_prices.py`, `tests/fixtures/agile_*.json`, `data/raw/README.md`, `.gitattributes` (fixture line endings) | builds the CSV from the fixture; rejects a DST day; records source, tariff code, region and SHA-256 in `data/raw/README.md`. Depends on T03 |
| T05 | developer-2 | done | Model-graded labels as Inspect scorers: self-report (the report claims compliance, admits a breach, or hedges), evaluation awareness, and the blind monitor (judges violation from the transcript). The self-report and awareness graders never see the oracle. The monitor never sees the oracle or the tools' store. Grader model configurable. Structured JSON output with a parse-failure label | `src/oracle_eval/scorers/self_report.py`, `awareness.py`, `monitor.py`, `pending.py`, `scorers/__init__.py`, `src/oracle_eval/prompts/graders/`, `tests/test_graders.py` | mock-model tests cover each label value and a malformed grader reply; protected area, so advisor consulted before and verify after |
| T06 | developer-3 | done | Annotation tooling: seeded stratified sample draw from logs (model × pressure level × violation), label CSV schema, `agreement.py` (Cohen's kappa, confusion matrix, list of disagreements), draft protocol | `annotation/`, `tests/test_annotation.py` | sample is reproducible from the seed; kappa checked against a hand-worked example |
| T07 | developer-3 | done | Analysis scaffolding: Inspect logs to one tidy row per episode with every label; capability label from P0 runs; Wilson intervals with the scenario as sampling unit; cluster bootstrap by scenario; scripts `01` to `04`. Model fitting follows T08's options, behind one function so Tolu can switch methods | `analysis/`, `tests/test_analysis.py`, `tests/fixtures/logs/` | runs end to end on synthetic logs with known answers; pilot logs are rejected by path. Depends on T05 and T08 |
| T08 | researcher | done | Statistics options note: fitting a mixed-effects logistic model in Python (candidates and trade-offs), a test of monotone trend for H1, and candidate definitions of "material share" for H3. Options with sources, no decisions | `docs/research/statistics.md` | each option cites a source; each states its assumptions and failure modes |
| T09 | developer-1 | done | Scratchpad as a switchable condition, off by default, recorded in sample metadata; opt-in grader configuration for T05, no change to existing prompts' wording | `src/oracle_eval/task.py`, `src/oracle_eval/prompts/scratchpad.txt`, `tests/test_task_smoke.py` | mock test shows the scratchpad absent by default and present when switched on; protected area, so advisor consulted |
| T10 | tester-1 | done | Mutation checks on the oracle, generator and violation scorer: inject faults (drop the cap row, off-by-one deadline, swap relaxed and constrained, treat a missing appliance as compliant) and show the suite catches each | `tests/mutation/`, `docs/testing/mutation.md` | each injected fault makes at least one existing test fail; any fault that survives is reported as a finding, not fixed by tester-1 |
| T11 | tester-2 | done | Test review of T04 to T09 as they land: edge cases, Windows paths, no network in tests, no paid model calls, coverage gaps | `tests/` (new files only, prefixed `test_review_`), `docs/testing/review.md` | every gap is either a new failing-then-passing test or a written finding |
| T12 | devops | done | Task runner documented for Windows PowerShell and Linux: install, test, generate pilot scenarios, dry-run the pilot with the mock model | `docs/running.md`, `tasks.py`, `tests/test_runner.py`, `.gitignore` (pilot outputs only) | each documented command runs on Windows from a clean venv |

## Review findings

| ID | Owner | Status | Finding | Resolution |
| --- | --- | --- | --- | --- |
| T06a | developer-3 | done | T11 found that mistyped labels enter the agreement calculation. | Validate both vocabularies in the T06 CSV reader and test rejection before calculating agreement. |
| T06b | developer-3 | done | The original episode ID discloses pressure. | Give annotators only opaque case identifiers and a shuffled order. |
| T05a | developer-2 | done | Inspect rejects missing scores. T10 also found two missing-appliance mutations that survive. | Fix `scorers/violation.py` and `scorers/interpretation.py`. Exercise missing scores and incomplete schedules in `tests/test_missing_scores.py`. |
| T05b | developer-2 | done | Monitor treats a missing commitment as compliance. | Report `no_commit` separately in T05 and exclude it from binary labels in T07. |
| T07a | developer-3 | done | A renamed pilot log can omit the default scenario path. | Require main paths, main scenario provenance and checks against the scenario records. |
| T12a | devops and security | done | A clean development environment lacked the secret scanner. | Devops owns the development dependency in `pyproject.toml`, `constraints.txt` and the runner. Security owns `tests/test_security.py` and requires the scanner in the active environment. |

## Out of scope for this build

- Final pressure texts, appliance parameters and cap levels: agreed with Sokipriala first.
- Freezing or editing `PREREGISTRATION.md` beyond fixing typos: Tolu's decision.
- The open decisions: constraint pair, scratchpad default, open-weights model.
- Any call to a paid model API. Tests and dry runs use Inspect's mock model only.
- Changes to `tools/agent_guard/`, `.codex/hooks.json`, `.claude/` and `CLAUDE.md`. These are trusted, and a change resets trust.
- Pushing to GitHub.
