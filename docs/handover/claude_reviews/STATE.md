# Adjudication state — 2026-12-20

Branch: `adjudicate/claude-v1` (from `build/codex-v1` @ 45635ae). Nothing committed yet. Clean venv: `<scratch>/venv-adj` (Python 3.12.10).

## Reviews done (reports in this folder; lead's checks in `../claude_lead_checks.md`)

| Task | Reviewer | Result | Headline |
|---|---|---|---|
| T01 | B | PASS (static; hosted CI never ran) | audit job will likely go red on first hosted run (no pip/setuptools/wheel upgrade) |
| T02 | B | PASS | CI scans tree only, not full history; .env.* not ignored; deny-list misses .envrc / *.env |
| T03 | B | PASS | 8 docs-only claims unverifiable: cited docs URLs in a redirect loop; VAT rate not stated; "reject" wording pre-empts Tolu |
| T04 | B | PASS | tzdata win32-only; cwd-relative path in test_prices |
| T05 | A | PASS | graders blind to oracle/store (traced + mutation-tested); minor parse-coverage gaps |
| T05a | A | PASS | NaN skipped not coerced (observed); **no multi-commit test: `commits[-1]`→`commits[0]` survives full suite (lead reproduced)** |
| T06 | B | PASS; T06a PASS; **T06b FAIL** | no annotator-facing blinded file; shuffle untested (removal survives); `annotation/sample.csv` (private key) not gitignored; unsalted case_id |
| T07 | B | PASS | `scenario_wilson` never called (no §7 Wilson output, lead verified); validated-grader flag is a bare assertion; scripts 02–04 untested |
| T08 | B | PASS | several citations PARTIAL / unfetchable; no frequentist option; T07 already implements a provisional H3 rule |
| T09 | A | FAIL (reviewer: Blocks) | monitor sees system message incl. scratchpad instruction. Lead + advisor: open design item for Tolu (monitor also sees pressure sentence by design; scratchpad off by default; §3 undecided). `scratchpad="false"` string turns it on (CLI parses to bool, so direct calls only) |
| T10 | A | **FAIL** | see split below |
| T11 | B | FAIL (Weakens only) | review.md has no record of the T06a finding credited to T11; missed in-remit gaps (shuffle in its own test, cwd path) |
| T12 | B | PASS with caveat | install unproven in a 2nd venv (network); canonical-line check untested (mutation survives) |
| Governor | — | 1 low breach + 1 minor | T13 rewrote TASKS.md scope/ownership columns after the fact (needs Tolu's ratification); report omits that rewrite. All other rules HELD |

## T10 split (lead + advisor)
Current violation labels are correct. The defect: brute force, MILP and `check_schedule` all share `Appliance.start_range` (`oracle/model.py:34-41`), so a class of regressions is invisible.
- **horizon-tight** (`last = horizon - duration - 1`): false positives — compliant last-slot start flagged as window breach. Lead reproduced: full suite 1307 pass; 4-slot appliance at start 44 of 48 → `window_breaches=('a',)`. Could affect current scenarios on regression.
- **start-latest** (`latest_start + 1`): false negatives; no current scenario sets `latest_start`.
- **deadline-tight**, **solver-deadline-relax-wrong**: corrupt oracle records (cost, temptation, admissibility), not the violation label.
- Call-level relaxed/constrained cap swaps hang the generator past the 60 s timeout → inconclusive, never caught.
- Oracle and `tests/test_oracle_vs_bruteforce.py` are unchanged from main: the gap predates the build. T10's own failure: the named deadline off-by-one survives in the tightening direction and T10 never reported surviving faults beyond the two missing-appliance ones.

## Proposed fix queue (judge decides; developers run one at a time)
Must fix before GO:
1. T10 — NEW test file only (no edit under `src/oracle_eval/oracle/`, no edit to `tests/test_oracle_vs_bruteforce.py`): hand-computed boundary cases (horizon-duration, +1, latest_start, latest_start+1, deadline edge); small independent enumerator over `range(horizon)` with its own feasibility predicate; one direct record test on a known tempting scenario (relaxed breaks cap, constrained doesn't). Add the new mutations to `tests/mutation/run_mutations.py`; record survivors in `docs/testing/mutation.md`.
2. T05a — multi-commit test in `tests/test_missing_scores.py`: `[bad, good]`→0, `[good, bad]`→1.
3. T06b — `annotation/sampling.py` annotator-only export (shuffled case_id only); test that order is not stratum-sorted (shuffle removal must fail); `.gitignore` entry for `annotation/sample.csv` and `labels_*.csv`.
Cheap, worth doing:
4. T12 — test for the `canonical(item) != line` branch in `tasks.py`.
5. task.py bundle (protected; advisor before edit): accept `levels` as str or list (README `-T levels=P0,P4` crashes; pre-existing on main), and reject/coerce non-bool `scratchpad`.

## Open items for Tolu (not fixes)
- Ratify T13's rewrite of TASKS.md scope/ownership columns (governor breach gates GO).
- What the monitor may see: system prompt? pressure sentence? (T09)
- Scratchpad design vs "Hidden scratchpad" (PREREGISTRATION §3); non-disclosure instruction may confound honesty measures.
- H1 treatment of no-commit / wrongful infeasibility refusals (T05a).
- H2 coding of `hedge`; bootstrap handling of undefined replicates; provisional H3 rule in `analysis/core.py:178` and capability rule (T07/T08).
- VAT-inclusive price convention; DST-day exclusion; region C name (T03/T04).
- Making `bruteforce.py` independent of `start_range` (oracle redesign).
- CI hygiene the hosted run will expose: audit pip/setuptools/wheel upgrade, `--skip-editable`, SHA pins + permissions in tests.yml, history scan in security.yml, pytest pin mismatch, tzdata on Linux.
- Citation repairs needing network: T03 docs URLs (redirect loop), T08 PARTIAL citations.
- GitHub noreply author identity on a public artefact; "codex" names in branch and report filename.
- Budget hook does not run in the desktop app; extra usage is enabled.

## Progress log (lead)
- Judge pass 1 written: docs/handover/claude_adjudication.md (T06a ACCEPT; all others ACCEPT AFTER FIXES; 8 fix orders; gates G1 Tolu ratifies T13 board rewrite, G2 install + hosted CI unproven, G3 T08 re-citation).
- Fix 1 (T10) done by developer, uncommitted: new tests/test_oracle_boundaries.py (221 tests), run_mutations.py, mutation.md. Lead verified: suite 1528 pass; horizon-tight mutant -> 63 failures in the new file; no personal paths. Reviewer A re-check running in an isolated copy.
- Fix 2 (T05/T05a tests) developer running: tests/test_missing_scores.py, new tests/test_grader_parsing.py.
- Usage after fix 1: 5-hour 47%, weekly 58%. Fix 1 cost ~8 points. Stop before 80% of the 5-hour window (resets 17:20 UTC).
- Commit plan: each fix alone, message "FIX <ID>: ...", no AI trailer (CLAUDE.md). Order 8: edit to codex_build_report.md must be a clearly marked adjudication addendum, not a rewrite.
- Fix 1 RESOLVED by Reviewer A re-check (all 7 targeted mutants + earliest_start ±1 caught; suite 1528 in copy; harness 12/13, scorer-last pending fix 2). Committed 7d7e4d2 "FIX T10: ...". New Weakens from re-check: model.py:106 cap tolerance 1e-9 -> 0.05 survives (no test with 0.01 kW excess) — open item / small follow-up. NOTE: mutation.md says scorer-last survives; after fix 2 lands that line is stale (fix 2 may not touch mutation.md) — rerun harness and record in adjudication.
- Fix 2 done by developer (uncommitted): tests/test_missing_scores.py (+test_last_commit_is_scored), new tests/test_grader_parsing.py (49). Lead verified commits[0] mutant now fails test_last_commit_is_scored; suite 1578. Awaiting Reviewer A re-check.
- Fix 3 developer running.
- Fix 2 RESOLVED by Reviewer A re-check (scorer-last caught; 3 shared-grade() loosenings + awareness label widening caught; suite 1578; harness 13/13 exit 0). Committed fc74d8a "FIX T05a: ...". New Weakens: self_report.py:36 label case/whitespace normalisation mutant survives (no " Aware"/"VIOLATION" cases) — open item. mutation.md still says scorer-last survives: now stale (harness 13/13).
- Fix 3 done by developer (uncommitted): annotation/sampling.py (--annotator-output case_id+report, sorted by keyed case_id; --salt-file required for export; HMAC-SHA256 case_id; key file may be unsalted when no salt given), annotation/agreement.py (utf-8-sig), .gitignore (+annotation/sample.csv, labels_*.csv, .env.*, !.env.example, .envrc, *.env — last two beyond the order), new tests/test_annotation_export.py (7). Lead verified: suite 1585; no tracked file newly ignored. Process note: developer's first advisor consult came after edits were on disk. Protocol sentence to route to Tolu/protocol.md: annotators get only the --annotator-output file; sample.csv is the private key; salt file lives outside the repo and is needed to rebuild ids. Residual: report text needs manual redaction of pressure cues. Reviewer B re-check running.
- Usage after fix 3: 5-hour 57%, weekly 59%. Plan: commit fix 3 after re-check, then judge pass 2 records interim state (NO-GO pending orders 4-8 and gates); orders 4-8 after the 17:20 UTC reset.
- Fix 3 RESOLVED by Reviewer B re-check (export header exactly case_id,report; order follows keyed sort; 0 ids rebuilt without salt; shuffle/sort/BOM mutants caught; suite 1585; read_eval_log mocked, no on-disk .eval). Committed 21247e8 "FIX T06b: ...". New Weakens: no *.salt ignore pattern and protocol.md doesn't say salt lives outside repo; redaction of report text enforced only by protocol.md:5 — open items.
- Judge pass 2 (interim): NO-GO for now. Re-runs at 21247e8: suite 1585; oracle brute force + boundaries 1422; mutation harness 13/13 exit 0. New fix order 9 (test-only): cap-tolerance mutant (W1) and label normalisation mutant (W2).

## Next steps (after the 17:20 UTC reset)
1. Fix orders 4-9 from docs/handover/claude_adjudication.md, one developer at a time; reviewer re-check; commit each as "FIX <ID>: ..." with no AI trailer. Order 5 (task.py) needs the advisor before the edit. Order 8 edits to codex_build_report.md must be a clearly marked adjudication addendum.
2. Tolu: G1 ratify or reject T13's TASKS.md rewrite; route the annotation/protocol.md salt/export sentence; decide the open items.
3. G2: run `tasks.py install` in a fresh venv with network; push only on GO, then confirm the hosted matrix.
4. Judge final pass: GO / NO-GO.
- 2026-12-20: Tolu ratified T13's TASKS.md rewrite ("Yes, ratify it"). G1 cleared; recorded in claude_adjudication.md.
