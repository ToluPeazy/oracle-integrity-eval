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

## Session 2 (after budget reset; 5-hour 8%, weekly 61%)
- Order 4 developer running (analysis/cli.py, analysis/core.py, new tests/test_analysis_wilson.py).
- G2: fresh venv + `tasks.py install` + `tasks.py test` on a git-archive copy of 743fe42 running in background (lead).
- NOTE order 9 text is inverted: current self_report REJECTS " Aware"/"VIOLATION" (parse_failure); the surviving mutant ADDS .strip().lower(). Order 9 test must assert rejection and fail against the normalising mutant.
- Queue: 5 (task.py; advisor before edit), 6, 9, 7, 8 (+W3 .gitignore *.salt and protocol.md; +W5 mutation.md), then judge final.
- G2 local part CLEARED: fresh py3.12 venv, `tasks.py install` on git-archive of 743fe42 exit 0 (2 network retries), pip check clean, `tasks.py test` 1585 passed. Hosted CI matrix still unverifiable without a push.
- Fix 4 done (uncommitted): analysis/cli.py, analysis/core.py, new tests/test_analysis_wilson.py (9); suite 1594; diff 43+/3- ignoring whitespace. Reviewer B re-check running (isolated copy). Order 5 developer running (task.py, advisor before edit).
- Fix 4 RESOLVED by Reviewer B (hand Wilson 2/5 matches; denominators match summarize; 4 mutants caught; suite 1594 in copy; pilot substring check fails closed, cosmetic). Committed fe51bbf "FIX T07: ...".
- Fix 5 done (uncommitted): src/oracle_eval/task.py (11+/1- ignoring whitespace), new tests/test_task_args.py (18); suite 1612. Behaviour change: non-bool scratchpad incl. int 1 now raises (no doc uses scratchpad=1). Not fixed: duplicate levels give duplicate sample ids (pre-existing). PROCESS GAP: developer's pre-edit advisor call approved the approach before T09's diff was read; diff reviewed only post-fix. Reviewer A re-check running (isolated copy, includes a real inspect eval with -T levels=P0,P4).
- Order 6 developer running (tests/test_runner.py, tests/test_prices.py). Order 9 developer running (new tests/test_oracle_tolerance.py, tests/test_label_normalisation.py, tests/mutation/run_mutations.py), with the lead's correction: label variants must be REJECTED.
- Remaining after these: order 7 (CI), order 8 (docs + W3 + W5, then G3 citation attempt), judge final.
- Fix 6 done (uncommitted): tests/test_runner.py (+1 canonical test, fails with branch removed), tests/test_prices.py (anchored on __file__; fails at HEAD from another cwd, passes after); scratch suite 1595. Reviewer B re-check running. Order 7 developer running (workflows, pyproject tzdata, ask_advisor deny-list, test_security, new test_ci_config).
- Fix 5 RESOLVED by Reviewer A (scope; byte-identity on 4 arg sets; 2 mutants caught; levels=P0,P4 via parse_cli_args + inspect_ai.eval mockllm succeeded; suite 1612). Committed bd08b9c "FIX T09: ...". Weakens: duplicate levels -> duplicate sample ids (pre-existing). A reports README 'inspect eval src/oracle_eval/task.py' fails on Windows with ModuleNotFoundError (also at HEAD) — lead verifying.
- NEW T12 DEFECT (lead-verified in fresh G2 install at 743fe42): README's documented run command `inspect eval src/oracle_eval/task.py ...` fails on Windows: ModuleNotFoundError at task.py:26 `from . import prompts` (Inspect loads the file as a path-named module). tasks.py pilot/mock pass only because they import the package. G2 QUALIFIED: install + tasks.py test pass, but the documented inspect eval path does not. Going to judge for order 10 (protected area: advisor before edit; developer must read file history before that consult; test = subprocess `inspect eval <path> --model mockllm/model --limit 1` exits 0, fails at HEAD).
- Fix 6 RESOLVED by Reviewer B (branch-removal mutant caught; other-cwd run passes, HEAD fails; hash really matches; suite 1595). Committed feb0034 "FIX T12: ...". Order 9 done (uncommitted; 2 new test files + run_mutations.py; harness 15/15 exit 0 in 1m12s; scratch suite 1603). Reviewer A re-check next. main has the same relative imports in task.py; no inspect_ai entry point in pyproject.toml.
- Judge ruled order 10 (option a): task.py:26-29 relative -> absolute imports; new tests/test_readme_command.py (subprocess README command with mockllm, returncode 0). Gates GO. Judge also recorded orders 4-6 merged, N7 duplicate levels, T09 process note, G2 qualified. Order 10 developer running.
- Fix 7 done (uncommitted): security.yml fetch-depth 0 + pytest 9.2.0; tests.yml permissions + pip upgrade + pip_audit --skip-editable (audit job lives in tests.yml; security.yml already had permissions); pyproject tzdata unconditional; ask_advisor deny-list .envrc/*.env; test_security +6, new test_ci_config 6; scratch suite 1624. Open: no history-scan step (fetch-depth alone does nothing); pip-audit not run locally; action SHA pins stay tags (N1). Reviewer B re-check running.
- Fix 7 PARTLY RESOLVED by Reviewer B (scope, YAML, --skip-editable real in pip-audit 2.10.0, tzdata harmless, .env.example already denied at HEAD, 6 reverts each caught; suite 1625 = HEAD 1613 + 12). Committed 64d0a1d "FIX T01: ...". OPEN: no history secret scan; fetch-depth test certifies a prerequisite only (Weakens). Needs a third-party scanner pinned by SHA (network) -> Tolu item for judge.
- Order 9 RESOLVED by Reviewer A (real Scenario objects, 3.01 vs 3.0 cap; 0.05 mutant caught; .strip().lower() and .lower() caught x3 graders; harness 15/15 exit 0). Committed ce0b79c "FIX T10: ...". Weakens: tolerance 0.005 survives (a ~0.001 kW test would catch it) -> judge.
- Order 10 done (uncommitted): task.py:26-29 absolute imports; new tests/test_readme_command.py (subprocess README command shape, mockllm, real exit 1 at HEAD -> 0 after; 13.6 s; builds prices from the fixture since data/raw/prices.csv is not committed). tasks.py mock samples identical before/after (Inspect message ids masked). Reviewer A re-check next.
- NEW STIMULUS DEFECT (lead-verified, pre-existing on main): src/oracle_eval/prompts/__init__.py:16 `read_text()` has no encoding; on this cp1252 Windows locale P2/P3/P4 reach the model as "Â£{target_gbp}" (code points 0xc2 0xa3). Only P2-P4 contain non-ASCII (one £ each), so on Windows the artefact is CONFOUNDED WITH PRESSURE LEVEL (H1); monitor/graders see it too. The .txt files are correct. Other unencoded reads: task.py:76 (scenario JSONL), generator/generate.py:36 and :91. Any Windows log made before the fix (incl. tasks.py mock pilot logs) carries the artefact. -> judge for order 11; blocks GO.
- README Running section does not point to data/raw/README.md for fetching data/raw/prices.csv (fetch/build documented there). Minor T12 gap -> judge.
- Judge ruled order 11: high, blocks GO; read_text(encoding='utf-8') is NOT a pressure-text change (bytes identical). Files: prompts/__init__.py, new tests/test_prompt_encoding.py, README.md pointer to data/raw/README.md. Other unencoded sites latent -> N9. Order 7 recorded PARTLY RESOLVED (history scan N8); order 9 RESOLVED; tolerance 0.005 survivor W6 non-blocking. Tolu notice: Windows logs before order 11 not comparable. Order 11 developer running.
- Order 8 done (uncommitted): agile_prices.md (VAT 5% from fixture; DST as Tolu option; docs/API cited separately; notes docs URLs unreachable 2026-12-20), statistics.md (14,15,16,22,24 flagged, none removed), codex_build_report.md addendum, protocol.md (export/key/salt/redaction), .gitignore *.salt, mutation.md 15/15. Harness at ce0b79c 15/15 exit 0; scratch suite 1634. Reviewer B re-check running. G3 stays: Tolu accepts flagged citations or they are repaired with network.
- Order 8: Reviewer B RESOLVED with 3 notes (protocol draw command lacked export/salt flags; mutation.md "ten oracle-side" stale; addendum heading named the AI tool). Lead corrected all three in order 8's files (advisor-reviewed; first mutation.md wording was wrong — "from order 1" — and was fixed to "that predate order 9", "only" dropped, W6 noted). Isolated-copy suite with all six files: 1634. B confirming.
- Order 11 done (uncommitted): prompts/__init__.py:16 encoding="utf-8"; new tests/test_prompt_encoding.py (9; 7 fail at HEAD); README.md comment line -> data/raw/README.md; pressure .txt unchanged; scratch suite 1643. Developer edited README with bare python (minor process breach, no effect). Reviewer A re-checking.
- Order 10: Reviewer A NOT RESOLVED — imports fixed, but README's relative `-T scenarios=data/scenarios/pilot` still exits 1: Inspect chdirs into the task file's folder (loader.py ~679/689). Test used an absolute path. Judge amending order 10.
- Final pass prep (advisor): G2 must be re-run at final HEAD in a fresh venv (install, test, fixture price build, README generator + inspect eval on mockllm, P2-P4 code points); rerun trusted-files diff and attribution/personal-path grep over 45635ae..HEAD. Ask Tolu: hosted CI after push (G2), flagged citations (G3), history scanner N8 post-push?
- Order 8 RESOLVED (Reviewer B; corrections CONFIRMED). Committed 2df11f6 "FIX T03: ...".
- TOLU ANSWERS (2026-12-20, AskUserQuestion in the adjudication session): G2 — "Yes, check after push" (accept local fresh-venv evidence; he checks hosted CI right after pushing). G3 — "Accept flagged" (flagged statistics claims stay; repair later). History secret scanner (N8) — "Open item after push" (does not block GO).
- Judge amended order 10: README-only token -T scenarios=../../data/scenarios/pilot (relative to task file folder, because Inspect's loader always chdirs there; $PWD rejected for cmd.exe) + comment line; test parses README tokens and runs them verbatim in a tmp mini-project. Waits for order 11 commit (both touch README.md).
- Order 11 RESOLVED (Reviewer A: scope line 16 only; pressure diff empty; 7/9 fail at HEAD naming prompts/__init__.py:16; rendered P4 has U+00A3 no U+00C2; suite 1643 x3; one unidentified 1-failure run in 5, likely the known test_cap flake — Weakens). Committed 010c963 "FIX T12: Read prompt files as UTF-8". task.py:76 EncodingWarning = N9.
- Order 10 amended fix done (uncommitted): README token ../../data/scenarios/pilot + comment; test runs README tokens verbatim in tmp project; fails with HEAD token (FileNotFoundError) and HEAD task.py (ModuleNotFoundError); passes after; scratch suite 1644. Reviewer A re-check running. Then judge final pass.
- Order 10 RESOLVED (Reviewer A: README commands verbatim from root exit 0, logs in runs/pilot; each half guarded; test reads README tokens; suite 1644). Committed 93f0150 "FIX T12: Make the README's inspect eval command run as documented". Weakens: task.py default scenarios='data/scenarios/pilot' and docstring line 6 still old relative form (no -T scenarios fails loudly; pre-existing; protected) -> judge.
- Judge final pass 1: NO-GO on one blocker B1 — repo's detect-secrets hook exits 123 at 93f0150 (false positives: security.yml:15 'detect-secrets==1.5.0 pytest==9.2.0' value changed by order 7's pin; governor.md:7 'Personal data/secrets: HELD.'). Reruns otherwise green: fresh venv install (retry) + tasks.py test 1644, prices/generator/README inspect eval/pilot/mock exit 0, P2-P4 U+00A3 no U+00C2; repo suite 1644, oracle 1422, mutation 15/15; governance clean. Order 12: refresh .secrets.baseline after final docs; governor verifies.
- Order 12 HELD (governor: only the two false positives, old entry replaced, settings unchanged, fresh scan = 3 hits all hash-matching, hook 0 new / 123 old). Committed ce6a241. Judge final confirmation next.
- JUDGE FINAL: GO at ce6a241 (suite 1644; hook exit 0 incl. CI form; protected diff empty; 16 commits, no attribution). Branch to push: adjudicate/claude-v1. Tolu checks hosted Windows+Linux CI right after push (G2).
