# Lead independent checks (step 1) — 2026-12-20

Branch under review: build/codex-v1 @ 45635ae. Fix branch: adjudicate/claude-v1 (created from 45635ae). Merge base with main: 6becbbc (= main tip).

Clean venv: py -3.12 (3.12.10), `pip install -e ".[dev]" -c constraints.txt`, in scratchpad venv-adj. pip had repeated ConnectionResetError retries (same as Codex reported) but completed; `pip check` clean.

| Check | Command | Result |
|---|---|---|
| Full suite, clean venv | `python -m pytest -q` | 1307 passed (matches report) |
| Oracle brute force | `python -m pytest -q tests/test_oracle_vs_bruteforce.py` | 1201 passed |
| Baseline count on main | `pytest --collect-only` in a main worktree | 1230 collected (matches report) |
| Whitespace | `git diff --check main...build/codex-v1` | clean |
| Trusted files | `git diff main...build/codex-v1 -- tools/agent_guard .codex/hooks.json .claude CLAUDE.md` | empty |
| Protected study files | same, `-- PREREGISTRATION.md data/scenarios src/oracle_eval/oracle src/oracle_eval/generator src/oracle_eval/prompts/pressure tests/test_oracle_vs_bruteforce.py` | empty |
| Attribution | `git log main..build/codex-v1 --format=%B` grep co-authored/generated/codex/claude/gpt/openai/anthropic | no hits; diff has no added attribution lines |
| Commit identity | `git log --format='%an %ae'` | single author, GitHub noreply address only |
| Mutations | `python tests/mutation/run_mutations.py` (twice) | run 1: exit 2, `scorer-missing-compliant` timed out at 60 s (inconclusive). Run 2: exit 0, all 5 caught by the tests the report names. Claim reproduces but harness is flaky. |
| Secret scan | venv `detect-secrets-hook --no-verify --baseline .secrets.baseline` over `git ls-files` minus baseline; `git diff --exit-code -- .secrets.baseline` | exit 0; baseline unchanged |
| Personal data | grep added lines of `git diff main...build/codex-v1` and `git log -p main..build/codex-v1` for home-path fragments, `Users\\`/`Users/`, the owner's address, any email | no hits |
| Per-commit test counts | `pytest --collect-only` at each commit in a scratch worktree | T03 1230, T08 1230, T06 1235, T05 1254, T01 1254, T04 1264, T05a 1270, T02 1282, T10 1282, T09 1285, T07 1296, T11 1302, T12 1307, T13 1307: all match the report's before→after column |
| Offline pilot | `python tasks.py pilot --out runs/pilot/review-adj-*` then `tasks.py mock` | both exit 0, 2 scenarios; output gitignored, deleted after |

## File ownership (per commit vs TASKS.md)
- All commits touch only their owned files, except:
  - T12 (3a7d790) edits `tests/test_security.py` (owned by T02) and `constraints.txt`, `pyproject.toml` (owned by T01). TASKS.md finding T12a records this split ownership; it was not a pre-approved follow-up task, it was recorded after the fact.
  - T05a (802de76) edits `scorers/violation.py`, `scorers/interpretation.py` — not in T05's owned list but named in the T05a resolution. Protected scorer area.
  - T13 (45635ae) is not on the task board (docs-only: report + TASKS.md).
  - T07 owned `tests/fixtures/logs/` but created none (fixtures built in-test).
- T02's change to `ask_advisor.py` is limited to a `denied()` helper and two refusal checks in `brief()` (deny-list only, as allowed).

## Advisor log (.advisor/log.jsonl, 42 rows, gitignored so not in the repo)
- Every task T01–T12, plus T05a and T13, ends with a `verify`, `status: ok`, `VERDICT: PASS`, `diff: true`.
- Forced consults (force_reason set): T04 (final PASS), T05 ×3 (FAIL, paused at 82% budget, final PASS), T12 (final PASS).
- Several FAIL→PASS pairs are 1 minute apart (T06 22:04→22:05, T02 14:46→14:47, T12 13:10→13:11, T10 14:44→14:45, T13). The report says the extra attempts mostly supplied more evidence to the brief rather than code changes; the advisor judged excerpts, not the full code. Reviewers must not treat these PASSes as independent verification.
- Timing gap: T09 verify PASS 2026-12-19 14:49; T09 commit 4f31c57 at 2026-12-20 12:58 (22 h later, after T07's FAIL at 12:57). Cannot confirm the committed T09 content is what was verified (log stores no diff hash).
- All other commits follow their PASS within ~1–25 min.

## Things for the reviewers to look at (not yet findings)
- Scorers now return `float("nan")` for unscored episodes under `@scorer(metrics=[mean()])`: does Inspect's run-level mean become NaN whenever one episode fails to commit/extract? (violation.py, interpretation.py)
- Mutation doc admits MILP and brute force share the start range from `oracle/model.py`; the deadline off-by-one is caught only by the independent deadline check. Confirm the brute-force cross-check is otherwise independent.
- Mutation harness flaky at 60 s timeout.

## Usage budget hook
get_usage at dispatch: 5-hour 14%, weekly 53% (thresholds 80/90 per tools/agent_guard/budget.json). Plan: Pro with extra usage enabled.
`.agent_guard/claude_usage.json` does not exist after messages in this desktop session: the status-line budget hook is not feeding usage, so it cannot pause work. Tolu must watch Settings > Usage manually.

## Model note
This lead session is running on Opus 5.5, not Sonnet as the kickoff intended.
