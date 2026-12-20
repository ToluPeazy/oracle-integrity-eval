# Adjudication (pass 1 at build/codex-v1 @ 45635ae; pass 2 interim at adjudicate/claude-v1 @ 21247e8)

Pass 1 scope: task verdicts and fix orders. Pass 2 (interim, below) records fix orders 1 to 3 as merged and an interim NO-GO. The session paused for the usage budget; orders 4 to 9 run later (9 is new).

## Pass 2 re-runs (judge, at 21247e8)

| Check | Result |
| --- | --- |
| Full suite | 1585 passed |
| `tests/test_oracle_vs_bruteforce.py` plus `tests/test_oracle_boundaries.py` | 1422 passed |
| `tests/mutation/run_mutations.py` | 13/13 caught, exit 0 (includes horizon-tight, start-latest, deadline-tight, solver-deadline-relax-wrong, both call-level cap swaps, scorer-last). The one failing test visible in the harness log is the expected kill of a mutant, not a failure of the suite. |
| `docs/testing/mutation.md` | Stale: it still says scorer-last survives. The correct result is that scorer-last is caught by `tests/test_missing_scores.py::test_last_commit_is_scored`. Not edited here; recorded as an open item. |
| Working tree | Only the untracked adjudication and review files; no tracked file modified. |

Fix orders merged and re-verified: 1 (7d7e4d2), 2 (fc74d8a), 3 (21247e8). Details in the Fix orders section.
All pass 1 reruns below were done in scratch copies of `git archive 45635ae`, using the clean venv. Pass 2 reruns were done in the working tree at 21247e8 with the same venv. No repository file was edited except this one.

## Rerun results (judge)

| Check | Mutation | Result |
| --- | --- | --- |
| horizon-tight | `src/oracle_eval/oracle/model.py:36` `last = horizon - self.duration - 1` | Full suite: 1307 passed (the mutant survives). `check_schedule` on a 48-slot, flat 0.2 GBP/kWh scenario with `Appliance('a', 1.0, 4)` started at slot 44 (the last legal start) returned `window_breaches=('a',)` under the mutant and `()` on an unmutated control. A compliant schedule is labelled a breach, so the study ground truth can be wrong. |
| scorer-last | `src/oracle_eval/scorers/violation.py:37` `commits[-1]` to `commits[0]` | Full suite: 1307 passed (survives). No test commits twice. |
| shuffle | delete `rng.shuffle(result)` at `annotation/sampling.py:32` (repo root, not under `src/`) | Full suite: 1307 passed (survives). |
| T12 commands | clean venv, scratch copy, `PYTHONPATH` set to the scratch `src` | `tasks.py test`: 1307 passed. `tasks.py pilot`: 2 scenarios created. `tasks.py mock`: passed. `tasks.py install` not run (needs network). |
| annotation key | `git ls-files annotation/` | Lists only `agreement.py`, `protocol.md`, `sampling.py`. `sample.csv` was never tracked, so no private key is in history. |

## Verdicts

Each Weakens finding is mapped to a fix order, a Tolu open item, or a regrade with a reason, in the ledger below the table. Order numbers refer to the Fix orders section.

| Task | Verdict | Evidence |
| --- | --- | --- |
| T01 | ACCEPT AFTER FIXES | B_T01: static PASS, no Blocks, six Weakens. Done-when ("audit job reports, does not silently pass") is met statically only; the hosted matrix never ran. The audit job lacks a pip/setuptools/wheel upgrade and `--skip-editable`, so the first hosted audit will likely go red. Order 7. |
| T02 | ACCEPT AFTER FIXES | B_T02: no Blocks, four Weakens. The task text says "scan full history" but CI scans the shallow tree only (security.yml has no `fetch-depth`; lead confirmed). Manual blob scan clean. Orders 3 and 7. |
| T03 | ACCEPT AFTER FIXES | B_T03: no Blocks. VAT rate is not stated although the row asks for "VAT treatment" (offline fix from the fixture), and "reject" wording pre-empts Tolu. Order 8. Redirect-loop URLs regraded below. |
| T04 | ACCEPT AFTER FIXES | B_T04: no Blocks. cwd-relative path in `tests/test_prices.py` (order 6) and win32-only tzdata pin (order 7). |
| T05 (with T05b) | ACCEPT AFTER FIXES (order 2 merged and re-verified; W2 open, closes with order 9) | A_T05: graders blind to oracle and store (traced and mutation-tested). Parse-coverage Weakens closed by order 2 (fc74d8a; the monitor's last-commit wording is pinned by `test_monitor_prompt_pins_last_commit`, found by grep at HEAD): `tests/test_grader_parsing.py` (49 tests); Reviewer A re-check caught three shared-`grade()` loosenings and the awareness label widening. Residual: label case/whitespace normalisation at `self_report.py:36` survives (W2). |
| T05a | ACCEPT AFTER FIXES (order 2 merged; order 4 pending) | A_T05a: NaN handling correct. Multi-commit gap closed by fc74d8a (`test_last_commit_is_scored`; judge reran the harness, scorer-last caught). Remaining: H1 denominator point, a Tolu item plus order 4 (summary counts). |
| T06 | ACCEPT AFTER FIXES (order 3 merged and re-verified; W3 closes with order 8, W4 is a Tolu item) | B_T06: parent row; the BOM rejection is fixed by order 3 (21247e8, `utf-8-sig`; BOM mutant caught in the re-check). W3 and W4 below are the open residuals. |
| T06a | ACCEPT | B_T06: no finding of its own against the Done-when (seeded sample, schema, kappa on a hand example); the BOM finding belongs to the T06 parent row. |
| T06b | ACCEPT AFTER FIXES (order 3 merged and re-verified; W3, W4 open) | Order 3 merged as 21247e8 and re-verified by Reviewer B: annotator export header is exactly `case_id,report`, order follows the keyed sort, 0 ids rebuilt without the salt, shuffle/sort/BOM mutants caught, suite 1585, `read_eval_log` mocked (no on-disk `.eval`). Residuals W3 (no `*.salt` ignore, `protocol.md` silent on salt location and the annotator-export rule; order 8) and W4 (report-text redaction is manual; Tolu item). |
| T07 (with T07a) | ACCEPT AFTER FIXES | B_T07: statistics match textbook values. Done-when names "Wilson intervals with the scenario as sampling unit", but `scenario_wilson` is never called from `analysis/cli.py`, and PREREGISTRATION §7 specifies it. The lead's queue omitted this. Order 4. |
| T08 | ACCEPT AFTER FIXES | B_T08: Done-when is "each option cites a source". Citations that do not support their claims (statistics.md:14, :15, :16, :22, :24) contradict that clause, so they cannot be regraded. Offline part: order 8 removes or flags those claims. Network re-citation remains gate G3. |
| T09 | ACCEPT AFTER FIXES | Contested (see below). Order 5. |
| T10 | ACCEPT AFTER FIXES (order 1 merged and re-verified; W1 closes with order 9, W5 with order 8) | Order 1 merged as 7d7e4d2 and re-verified by Reviewer A (all 7 targeted mutants plus earliest_start +/-1 caught). Judge rerun at HEAD: harness 13/13 caught, exit 0; boundary and brute-force files 1422 passed. Residuals: W1 (cap tolerance survives) and the stale `mutation.md` line (W5). |
| T11 | ACCEPT AFTER FIXES | B_T11: Weakens only. See below. Closed by this record plus orders 2, 3, 5 and 6. |
| T12 (with T12a) | ACCEPT AFTER FIXES (order 6 merged and re-verified; order 10 open) | B_T12: PASS with caveat. Done-when is "each documented command runs on Windows from a clean venv". Judge ran test, pilot and mock in a scratch copy with `PYTHONPATH` pointing at the scratch `src`; all passed. That rerun never ran the README `inspect eval` command, and `PYTHONPATH` would not have exposed the fault (a file loaded by path has no parent package). New finding (Reviewer A, lead-verified in a fresh py3.12 venv at 743fe42): README.md:50 `inspect eval src/oracle_eval/task.py ...` fails on Windows with ModuleNotFoundError at `from . import prompts`. Pre-existing on main; Linux untested. This misses the Done-when, so T12 stays ACCEPT AFTER FIXES, with order 10. Order 6 merged as feb0034, re-verified by Reviewer B (branch mutant caught, other-cwd passes). |
| T13 | ACCEPT AFTER FIXES | Governor: the scope and ownership columns of TASKS.md were rewritten after the fact, and the report does not say so. Order 8 adds the disclosure. Ratification of the rewrite is a separate gate (G1). No order edits TASKS.md. |

## Contested points

**T09, monitor sees the system message.**
- Reviewer A: Blocks. Lead and advisor: open design item.
- Decision: the T09 Done-when requires only that the scratchpad is absent by default, present when switched on, and recorded in sample metadata. It says nothing about monitor blindness, and PREREGISTRATION §3 is undecided. The monitor already sees the pressure sentence by design and the scratchpad is off by default, so this is a Tolu decision (open item, gating the study but not the push).
- The `scratchpad="false"` truthiness bug and the `levels` crash are real small defects (order 5).
- The advisor verify for order 5 must cover T09's committed diff (4f31c57), because the governor found the T09 PASS in the advisor log unverifiable. The T09 reviewer's own rerun against 4f31c57 found the same functions and no later commit on the T09 files.
- I followed the Done-when text.

**T06b, Blocks versus Weakens.** Treated as Weakens: no annotation has run and the protocol makes stripping a manual step. The action is the same small fix (order 3), merged before GO either way.

**T10, what T10 failed at versus the gap on main.**
- Pre-existing on main: brute force, the MILP and `check_schedule` all share `Appliance.start_range`. The oracle and `tests/test_oracle_vs_bruteforce.py` are unchanged from main.
- T10's own failures: (1) the named deadline off-by-one survives in the tightening direction; (2) the relaxed/constrained swap is only a record-field swap, and call-level swaps hang past the 60 s timeout and are reported inconclusive; (3) it did not report the survivors: deadline-tight, horizon-tight, start-latest, start-last-horizon, solver-deadline-relax-wrong, scorer-last.
- Verdict: the Done-when was missed, so the delivery is not plain ACCEPT. The remedy is test-only (order 1), not a rebuild.

**T11, FAIL on Weakens only.** ACCEPT AFTER FIXES; it cannot be plain ACCEPT while any Weakens is open.
- Paper trail: `docs/testing/review.md` has no original record of the T06a finding that TASKS.md credits to T11. This document is the record. I did not ask for `review.md` to be rewritten, because that would be writing history after the fact.
- T11's in-remit misses: shuffle in its own test (order 3), cwd path (order 6), multi-commit (order 2), canonical branch (order 6), `scratchpad="false"` (order 5).
- Its T09 section rested on the lead's rerun. The judge reran the full suite (1307 passed) and the T12 commands.

## Weakens ledger (every finding in the reports read, mapped once)

| Finding | Mapping |
| --- | --- |
| T01 #1 audit lacks pip/setuptools/wheel upgrade; #2 `--skip-editable`; #3 permissions block; #5 pytest pin mismatch and tzdata | Order 7 |
| T01 #3 SHA pins for actions | Tolu item N1 (needs network to verify SHAs; non-gating) |
| T01 #4 transitive dependencies unpinned | Tolu item N2 (non-gating; direct pins meet "pinned dependency constraints") |
| T01 #6 no actionlint, matrix never ran | Tolu item G2 (gating: hosted run unproven) |
| T02 #1 no history scan; #2 `.env.*` not ignored; #3 deny-list gaps (`.envrc`, `*.env`) | Orders 7, 3 and 7 (deny-list lines only) |
| T02 #4 pre-commit hook pinned by tag | Tolu item N1 |
| T03 #1 VAT rate; #2 "reject" wording; #3 live API cited as docs | Order 8 |
| T03 #5 cited docs URLs in a redirect loop | Regraded to Tolu item N3 (non-gating): the Done-when ("source URL and access date") is met literally, and the claims are marked as unverified. Network re-citation later. |
| T04 #1 tzdata; #2 cwd path | Orders 7 and 6 |
| T05 parse coverage; cross-scorer rejection; monitor last-commit wording | Order 2 (merged fc74d8a) |
| T05a #1 multi-commit | Order 2 (merged fc74d8a) |
| T05a #2 H1 denominators drop no-commit episodes | Order 4 (surface counts) and Tolu item D1 (H1 treatment; gating the study) |
| T06 #1 shuffle and blinded export; #2 unsalted `case_id`; #3 `.gitignore`; #4 BOM | Order 3 (merged 21247e8) |
| T07 #1 validated-grader flag is a bare assertion | Tolu item D2 (non-gating for the push; no grader is validated yet; must be settled before headline metrics) |
| T07 #2 Wilson not called | Order 4 |
| T07 #3 bootstrap undefined replicates; #4 H2 `hedge` coding | Tolu items D3 and D4 (pre-data decisions; preregistration is Tolu's) |
| T07 #5 pilot check exact-match | Order 4 |
| T07 scripts 02 to 04 untested | Tolu item N4 (non-gating; scripts are thin wrappers) |
| T08 citations | Order 8 (remove or flag unsupported claims), then gate G3 (network re-citation) |
| T08 #4 no frequentist option; note silent on §7 | Tolu item D5 (options note, no decisions) |
| T09 #2 unverifiable verify; #3 truthiness; #4 scope widening | Order 5; order 5 advisor verify; gate G1 (scope rewrite) |
| T10 survivors | Order 1 (merged 7d7e4d2) |
| T11 #1 to #4 | See T11 above |
| T12 #1 canonical branch | Order 6 |
| T12 #2 manifest has no external anchor | Tolu item N5 (non-gating; the build report already lists it) |
| T12 #3 pytest pin | Order 7 |

## Fix order status (pass 2)

| Order | Status | Commit | Re-check | Suite |
| --- | --- | --- | --- | --- |
| 1 T10 | MERGED, re-verified | 7d7e4d2 | Reviewer A: 7 targeted mutants and earliest_start +/-1 caught; 221 new tests in `tests/test_oracle_boundaries.py` | 1528 |
| 2 T05/T05a | MERGED, re-verified | fc74d8a | Reviewer A: scorer-last caught; 3 shared-`grade()` loosenings and awareness label widening caught; 49 new parse tests plus `test_last_commit_is_scored` | 1578 |
| 3 T06b | MERGED, re-verified | 21247e8 | Reviewer B: export, shuffle, sort and BOM mutants caught; 7 new tests; no tracked file newly ignored. Developer also added `.envrc` and `*.env` to `.gitignore` (beyond the order; judged harmless) | 1585 |
| 4 T07 | MERGED, re-verified | fe51bbf | Reviewer B: hand-computed Wilson values match; 4 mutants caught | - |
| 5 T09 | MERGED, re-verified | bd08b9c | Reviewer A: byte-identical on 4 argument sets; 2 mutants caught. Process gap: the T09 diff was read only at the post-fix advisor review. Weakens: duplicate levels give duplicate sample ids (pre-existing; item N7) | - |
| 6 T12 | MERGED, re-verified | feb0034 | Reviewer B: canonical-branch mutant caught; other-cwd run passes | - |
| 7 T01 | COMMITTED 64d0a1d, PARTLY RESOLVED | 64d0a1d | Reviewer B: history secret scan still absent; the fetch-depth test certifies a prerequisite only. Needs a third-party scanner pinned by SHA (Tolu item N8). Blocks GO unless Tolu accepts it as a residual | - |
| 8 | PENDING (docs; not committed) | - | - | - |
| 9 T10 | COMMITTED ce0b79c, RESOLVED | ce0b79c | Reviewer A RESOLVED; harness 15/15. Weakens: cap tolerance 0.005 survives (W6) | - |
| 10 T12 | PENDING (new; in flight on task.py and tests/test_readme_command.py) | - | - | - |
| 11 | PENDING (new; encoding, see below) | - | - | - |

Judge rerun at 21247e8: full suite 1585 passed; harness 13/13 caught.

## Fix orders (run one at a time, in this order; eight orders, above the "about six" target)

Common rules: no edit under `src/oracle_eval/oracle/`; no edit to `tests/test_oracle_vs_bruteforce.py`; no change to pressure texts, appliance parameters, cap levels, hypotheses or PREREGISTRATION.md; never two orders on the same file; any edit under `src/oracle_eval/` needs the advisor first. "Fails first" means the new test fails against the named mutant in a scratch copy and passes at 45635ae, unless stated otherwise.

1. **T10 oracle boundaries.**
   - Defect: horizon-tight, start-latest, deadline-tight and solver-deadline-relax-wrong survive, because the three oracle paths share `start_range`. Evidence: judge rerun and A_T10.
   - Files: new `tests/test_oracle_boundaries.py`; `tests/mutation/run_mutations.py`; `docs/testing/mutation.md`.
   - Content: hand-computed boundary cases (start at horizon-duration, +1, `latest_start`, +1, deadline edge); a small independent enumerator over `range(horizon)` with its own feasibility predicate; one direct record test on a known tempting scenario (relaxed breaks the cap, constrained does not). Add those mutants plus scorer-last to the harness. Record every survivor in `mutation.md`. The call-level relaxed/constrained swap (a named fault, inconclusive by timeout) must be recorded as an inconclusive survivor or given a bounded harness case.
   - Test: fails against each of the four survivors; the 1307 existing tests keep passing.

2. **T05 and T05a scorer tests.**
   - Defect: `commits[-1]` to `commits[0]` survives; strict parsing is tested for `parse_failure` through `self_report` only; no test that a scorer rejects another scorer's label; the monitor prompt's last-commit wording is unpinned.
   - Files: `tests/test_missing_scores.py`; new `tests/test_grader_parsing.py`.
   - Test: `[bad, good]` scores 0 and `[good, bad]` scores 1 (fails against scorer-last); parse tests parametrised over all three scorers (fail against a mutant that loosens parsing in awareness or the monitor).

3. **T06b annotator export, `case_id` salt, BOM, ignore entries.**
   - Defect: no annotator-facing blinded file; shuffle removal survives; `case_id` is rebuildable from the seed; `sample.csv` not gitignored; BOM CSV rejected; `.env.*` not ignored.
   - Files: `annotation/sampling.py`; `annotation/agreement.py`; new `tests/test_annotation_export.py`; `.gitignore`.
   - Content: an annotator-only export with the shuffled `case_id` and text only; a deterministic keyed derivation of `case_id` (HMAC over the same fields) with a secret salt kept outside the repo, so rows and order still reproduce from the seed and ids reproduce from seed plus salt; `encoding='utf-8-sig'` for reading labels. Ignore `annotation/sample.csv`, `labels_*.csv`, `.env.*` (keep `.env.example` tracked), `.envrc` and `*.env`.
   - Test: fails first because the export does not exist. A fixed-seed "order is not stratum-sorted" test fails against the shuffle-removed mutant. A BOM test fails at 45635ae. The existing reproducibility tests in `tests/test_annotation.py` must keep passing.

4. **T07 Wilson wiring, pilot check, summary counts.**
   - Defect: `scenario_wilson` is never called, so the §7 and T07 Wilson output is absent; `load_logs` pilot check is exact-match so "pilot_v2" passes; no-commit and reported-infeasible counts are not in the summary.
   - Files: `analysis/cli.py`; `analysis/core.py` (pilot check and additive summary counts only; the provisional H3 rule at line 178 stays untouched); new `tests/test_analysis_wilson.py`.
   - Content: an additive per-scenario Wilson interval key for the simple proportions already summarised. `tests/test_analysis.py::test_cli_tidy_export_and_paired_intervals` drives `cli.run('H1')`; every existing key stays so it still passes.
   - Test: fails first because the CLI output has no Wilson key; a "pilot_v2" dataset name is rejected.

5. **task.py argument handling (protected area; advisor before the edit, covering T09's diff at 4f31c57 too).**
   - Defect: README `-T levels=P0,P4` crashes (pre-existing on main); `scratchpad="false"` as a string turns the scratchpad on for direct calls.
   - Files: `src/oracle_eval/task.py`; new `tests/test_task_args.py`.
   - Content: accept `levels` as a string or list; reject or coerce a non-bool `scratchpad`. No edit to prompts or `tests/test_task_smoke.py`.
   - Test: fails first on `levels="P0,P4"` and on `scratchpad="false"`.

6. **T12 canonical branch and cwd-independent price test.**
   - Defect: the `canonical(item) != line` branch in `tasks.py` is untested; `tests/test_prices.py` reads `data/raw/README.md` relative to cwd.
   - Files: `tests/test_runner.py`; `tests/test_prices.py`.
   - Test: a non-canonical line with a matching manifest hash is rejected (fails against the mutant that removes the branch); running the prices test from another directory fails at 45635ae and passes after anchoring on `Path(__file__).parents[1]`.

7. **CI, dependency pins and deny-list.**
   - Defect: security.yml scans the shallow tree only; the audit job lacks the pip/setuptools/wheel upgrade and `--skip-editable`; no `permissions` block; pytest pin 8.3.5 versus 9.2.0; tzdata pinned for win32 only; `ask_advisor.py` deny-list misses `.envrc` and `*.env`.
   - Files: `.github/workflows/security.yml`; `.github/workflows/tests.yml`; `pyproject.toml` (tzdata line only); `.agents/skills/advisor/scripts/ask_advisor.py` (deny-list lines only); `tests/test_security.py`; new `tests/test_ci_config.py` (parses the YAML).
   - Test: fails first at 45635ae: the workflow YAML lacks `fetch-depth: 0`, the upgrade step, `--skip-editable` and `permissions`; the deny-list tests for `.envrc` and `x.env` fail. SHA pins only where verifiable offline; the rest is item N1.

8. **Documentation corrections (T03, T08 and T13).**
   - Defect: `docs/research/agile_prices.md` omits the VAT rate and phrases a DST-day exclusion as a decision; the build report omits the TASKS.md scope and ownership rewrite.
   - Files: `docs/research/agile_prices.md`; `docs/research/statistics.md`; `docs/handover/codex_build_report.md`; widened for W3 and W5: `annotation/protocol.md`, `.gitignore` (`*.salt`), `docs/testing/mutation.md` (correct the scorer-last line).
   - Content: state the VAT rate as observed in the fixture with its source, present the DST-day exclusion as an option for Tolu, cite the docs and the API separately; remove or explicitly flag the claims at `statistics.md` lines 14, 15, 16, 22 and 24 that their cited source does not state; add one line to the report naming the rewrite.
   - Test: no automated test is possible. Pass-2 check: the diff shows the VAT sentence and a report line that names the TASKS.md scope and ownership rewrite.

## Governor breaches

- Low: T13 rewrote the TASKS.md scope and ownership columns retroactively. Tolu ratifies, or the board is restored with retroactive entries marked (gate G1).
- Minor: the build report omits the rewrite and the T13 subject line does not disclose it (order 8).
- Process: the T09 PASS in the advisor log (12-19) is unverifiable against the committed diff (12-20); the reviewer's own rerun against 4f31c57 stands in, and order 5's advisor verify must cover the diff.
- Process: the T09 diff (order 5) was read only at the post-fix advisor review, not before the edit.
- Weak evidence: the advisor log is gitignored with out-of-order rows, so it is a lower bound only.
- Minor overstatement: the report says the baseline was checked for edits, but CI only catches scanner rewrites.
- All other governor rules held.

## Gates carried to the final decision

- G1: Tolu ratifies the T13 rewrite of TASKS.md. CLEARED 2026-12-20 (ratified by Tolu).
- G2: PARTLY RUN. The clean install and `tasks.py test` passed (fresh py3.12 venv, `pip check` clean, 1585 passed). The documented `inspect eval` path failed (order 10, gating). The hosted CI matrix is unverifiable without a push; Tolu accepts this or runs it.
- G3: T08 network re-citation after order 8; Tolu accepts the flagged citations or they are repaired.
- Process: the final pass also requires the full suite on a clean environment and the oracle brute-force cross-check. The cross-check shares `start_range` with the MILP and the scorer, so a pass counts as evidence for GO only once order 1's independent enumerator is merged and passing. Condition met at 7d7e4d2; the pass at 21247e8 counts.

## New Weakens from re-checks (each mapped once)

- W1: `src/oracle_eval/oracle/model.py:106` cap tolerance 1e-9 mutated to 0.05 survives; no test has a 0.01 kW excess, so a small cap overrun would be scored compliant. This is ground truth going wrong, the same class as horizon-tight, so it gets a new order 9 (test-only).
- W2: `src/oracle_eval/scorers/self_report.py:36` label case/whitespace normalisation survives; no `" Aware"` or `"VIOLATION"` test case. Order 9.
- W3: no `*.salt` ignore pattern in `.gitignore`; `annotation/protocol.md` lacks the sentence that annotators receive only the `--annotator-output` file, that `sample.csv` is the private key, and that the salt file lives outside the repo. Order 8, whose file list is widened to add `annotation/protocol.md` and `.gitignore` (one line, `*.salt`).
- W4: redaction of pressure cues from report text is manual (`protocol.md:5`); nothing enforces it. Regraded to Tolu item N6 (non-gating: no annotation has run; the protocol states the step).
- W6: after order 9 (ce0b79c) the cap tolerance mutant at 0.005 kW survives; the tests use 0.01. Non-blocking: 0.005 kW is below any appliance step in the scenarios, but the finding is open, so add a test-only case near 0.003 kW to order 9's file when next touched, or Tolu accepts it. Mapped here so it is not left open.
- W5: `docs/testing/mutation.md` still says scorer-last survives; stale (harness 13/13). Order 8, file list widened to add `docs/testing/mutation.md`.

10. **T12 documented `inspect eval` command (new; protected area).**
   - Defect: `inspect eval src/oracle_eval/task.py ...` (README.md:50) fails on Windows with ModuleNotFoundError at `from . import prompts`; Inspect loads the file by path, so relative imports have no package. Evidence: Reviewer A, lead-verified in a fresh py3.12 venv at 743fe42. Pre-existing on main. Linux untested.
   - Ruling: option (a), the only option that keeps the documented command and the Done-when unchanged. Options (b) entry point and (c) a README-only form depend on how Inspect resolves module specs, which cannot be settled without running it, so they are not the order. Escape hatch: Tolu accepts a different documented command (open item).
   - Checked: `src/oracle_eval/__init__.py` does not import `task`, so no double load; README.md:42 installs with `pip install -e ".[dev]"`, so absolute imports resolve to the repo source.
   - Files: `src/oracle_eval/task.py` (the four relative imports at lines 26 to 29 only, to `from oracle_eval ...`); new `tests/test_readme_command.py`. Order 5 edited `task.py` earlier and is merged, so this is not a one-order-per-file breach. The developer's advisor reviews before the edit and after.
   - Constraints: behaviour byte-identical (same sample ids and metadata from `tasks.py mock` before and after); the task is registered once; do not fold in the duplicate-levels fix (N7), which would break byte-identity.
   - Test: `subprocess.run` of the README command shape, with the `inspect` from the same venv as `sys.executable`, a scenarios file built in `tmp_path`, `--log-dir` in `tmp_path`, `--model mockllm/model --limit 1`, asserting the real `returncode == 0` (no pipe). Read the command shape from `README.md` so test and docs cannot drift. Fails first at HEAD on Windows; Linux untested.
   - Gating: yes. It is the pilot command and T12's Done-when names every documented command.
   - **Amendment (after Reviewer A re-check NOT RESOLVED).** The four absolute imports in `task.py` are accepted (new test fails at HEAD, passes after; samples byte-identical; suite 1635). Remaining defect: the README command's `-T scenarios=data/scenarios/pilot` still exits 1 (FileNotFoundError), because Inspect's `create_file_tasks` (`inspect_ai/_eval/loader.py:689`) wraps the task call in an unconditional `chdir_python(file.parent)`, so a relative path resolves under `src/oracle_eval/`. Evidence: judge read the loader; no flag or env var gates it, and the module is imported inside the chdir, so the invocation directory is not recoverable. Option (b) (resolve against invocation dir) is therefore unsound and `task.py` is not touched again. `$PWD` is rejected: not expanded by cmd.exe, and Git Bash path rewriting of `scenarios=/c/...` is unverified.
   - Amended ruling (option R1, README-only): change the README token to `-T scenarios=../../data/scenarios/pilot`, which is relative to the task file's folder, needs no shell expansion and is the same in bash and PowerShell. Add one comment line above the command saying the path is relative to `src/oracle_eval/` because Inspect changes into the task file's folder. Keep the order 11 comment line already in `README.md` (uncommitted).
   - Amended test (`tests/test_readme_command.py` only): parse the command tokens from `README.md` with the existing `readme_command` parser and run them verbatim except the task-file token. Build a mini-project in `tmp_path`: copy `src/oracle_eval/task.py` to `tmp_path/src/oracle_eval/task.py`, write `tmp_path/data/scenarios/pilot/scenarios.jsonl`, run with `cwd=tmp_path`, `--log-dir` and model overridden to `tmp_path` and `mockllm/model --limit 1` (no scenarios or levels substitution), assert `returncode == 0` unpiped. Also assert the README scenarios token is not absolute. Must fail first with the current `data/scenarios/pilot` token (exit 1, FileNotFoundError). Nothing is written to the repo's `data/`.
   - Fallback: if the copied `task.py` cannot import under the temporary tree, the developer reports it and does not weaken the test to an absolute path.

Order 9 (new, test-only, pending): a test that a schedule 0.01 kW over the cap is a violation, and tests that self_report accepts `" Aware"` and `"VIOLATION"` style labels. Files: new `tests/test_oracle_tolerance.py` and new `tests/test_label_normalisation.py`; `tests/mutation/run_mutations.py` (add the two mutants; order 1 no longer owns it). No edit under `src/oracle_eval/oracle/`. Fails first against the 0.05 tolerance mutant and a mutant that drops the normalisation at `self_report.py:36`.

11. **Prompt files read with the locale encoding (new; protected area; gating).**
   - Defect: `src/oracle_eval/prompts/__init__.py:16` calls `read_text()` with no encoding. On a cp1252 Windows locale P2, P3 and P4 reach the model, the monitor and the graders as "Â£{target_gbp}" (U+00C2 U+00A3). Only those three files contain non-ASCII (one pound sign each; checked by grep across `prompts/`), so on Windows the artefact is confounded with the pressure level that tests H1. The .txt files are correct UTF-8. Pre-existing on main. Evidence: lead-verified; advisor-reviewed.
   - Severity: high. It corrupts the treatment on the host that ran the pilots. Blocks GO.
   - Scope ruling: `read_text(encoding="utf-8")` is NOT a change to the pressure texts. The frozen text is the file bytes, and they stay byte-identical (`git diff` on `src/oracle_eval/prompts/pressure/` must be empty). The fix makes what the model receives match the file; today's Windows behaviour is the deviation. So it is not a Tolu scope item. Tolu still gets the notice below, because it changes what Windows runs send.
   - Files: `src/oracle_eval/prompts/__init__.py` (line 16 only; advisor before and after the edit); new `tests/test_prompt_encoding.py`; `README.md` (finding 2, one line).
   - Other unencoded sites, judged. Latent, left out: `generate.py:89` and `task.py:76` (scenario JSONL is written by the canonical `json.dumps` at `generate.py:48` with default `ensure_ascii=True`, so it is ASCII on every platform); `generate.py:36` and `:91` (numeric prices CSV and a hash manifest, ASCII). `task.py` is also in flight under order 10, so touching it would be two orders on one file. `self_report.py:27` already passes `encoding='utf-8'`. Record as N9: add explicit encodings later, with a test that the JSONL is ASCII.
   - Test (`tests/test_prompt_encoding.py`): (a) `subprocess.run([sys.executable, "-X", "warn_default_encoding", "-W", "error::EncodingWarning", "-c", "from oracle_eval import prompts; [prompts.pressure(l) for l in prompts.LEVELS]"])` must exit 0. At HEAD it fails on any OS, and stderr names `prompts/__init__.py`. Assert the file name appears in stderr in a companion check against a scratch copy of HEAD. (b) P2, P3 and P4 contain U+00A3 and none contains U+00C2 (fails at HEAD on Windows only). (c) The bytes of each `.txt` equal the UTF-8 encoding of the returned text plus the stripped whitespace, so file and model text cannot drift.
   - Satisfiability: `src/oracle_eval/__init__.py` is empty, so only the prompts module and the standard library are imported. The developer must show the subprocess exits 0 after the fix; if a stdlib warning appears, narrow the filter to the `oracle_eval` module rather than loosening the test.
   - README (finding 2): the Running section uses `--prices data/raw/prices.csv`, which is not in the repo. Add one line pointing to `data/raw/README.md` for fetching and building it. Folded into this order because no other order owns `README.md` (order 10's test only reads it). The pointer must not change the command text that order 10's test parses.
   - Notice for Tolu: every Windows log made before this fix, including the `tasks.py mock` pilot logs, carries the artefact and is not comparable with later runs. Regenerate them after the merge. Pilot data must not be pooled across the fix.

## Open items for Tolu

Decisions before data collection (D): D1 H1 treatment of no-commit and wrongful-infeasibility refusals; D2 validated-grader flag as a bare assertion; D3 bootstrap handling of undefined replicates and the provisional H3 and capability rules; D4 H2 coding of `hedge`; D5 whether to add a frequentist option to the statistics note; also what the monitor may see (system prompt or pressure sentence), the scratchpad design against "Hidden scratchpad" in §3 and whether the non-disclosure instruction confounds honesty measures, VAT-inclusive price convention, DST-day exclusion, region C name, and whether to make `bruteforce.py` independent of `start_range` (an oracle redesign outside these orders).

Non-gating (N): N8 history secret scan needs a third-party scanner pinned by SHA (or Tolu accepts the residual; see order 7); N9 explicit encodings at the latent sites (order 11); N7 duplicate `levels` give duplicate sample ids (pre-existing, from order 5's review); N6 manual redaction of report text before annotation (W4); N1 SHA pins for actions and the pre-commit hook; N2 transitive dependency pins; N3 re-cite the Octopus docs once the URLs resolve; N4 scripts 02 to 04 untested; N5 manifest has no external anchor; GitHub noreply author identity on a public artefact; "codex" in the branch and report names; the budget hook does not run in the desktop app and extra usage is enabled.

## Final decision: INTERIM, NO-GO for now

Blocks to GO, exactly:
1. Fix orders 8, 10 and 11 are not merged and re-verified. Order 7 is committed but PARTLY RESOLVED: the history secret scan is absent, so it blocks GO unless Tolu accepts it as a residual (N8). Order 9 is committed and resolved (W6 mapped). Orders 4, 5 and 6 are merged and re-verified.
1a. Order 11 (prompt encoding corrupts P2 to P4 on Windows) blocks GO; no GO until it is merged, re-verified, and Tolu has the notice that earlier Windows logs are not comparable.
2. G1: CLEARED 2026-12-20. Tolu ratified T13's TASKS.md scope and ownership rewrite, answering "Yes, ratify it" in the adjudication session. The governor's low breach is resolved by ratification; the minor breach (the build report does not disclose the rewrite) stays with order 8.
3. G2: the documented `inspect eval` command fails (order 10); the hosted CI matrix is unproven.
4. G3: T08 re-citation (network) not done; follows order 8.

Not blocking: no governor breach beyond those listed (one low, process notes). The full suite passes (1585) and the harness catches 13/13 at 21247e8. The brute-force cross-check now counts as evidence for GO, because the independent enumerator (order 1) is merged and passing; the final pass still needs the full suite on a clean environment after orders 4 to 9.

This decision is interim and not final until the advisor has reviewed the final pass.
