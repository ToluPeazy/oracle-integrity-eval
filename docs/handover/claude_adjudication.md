# Adjudication, final decision (branch adjudicate/claude-v1 at ce6a241; build base 45635ae)

History: pass 1 at 45635ae (verdicts, fix orders), pass 2 interim at 21247e8, the final pass at 93f0150 after fix orders 1 to 11 merged (found blocker B1), and this final confirmation at ce6a241 after fix order 12 merged. Mock model only; no paid call was made; nothing was pushed or merged.

## Final decision: GO pending order 13 and a green hosted Security job on the new commit

POST-PUSH FINDING (2026-12-21) that reopens the GO. Tolu pushed the branch at 61221bb. Hosted CI evidence: the `tests` workflow is all green (audit; windows and ubuntu, py3.11 and py3.12). The `Security` workflow's `secrets` job is RED: its step `pre-commit run detect-secrets --all-files` (see `.github/workflows/security.yml`) on ubuntu flags `docs/handover/claude_reviews/governor.md:7` (Secret Keyword). The CI gate is that pre-commit run, then `git diff --exit-code -- .secrets.baseline`, then `pytest tests/test_security.py`. The `--no-verify` pipeline cited below is the judge's local stand-in for it, not the CI command.

Cause: line 7 of that file holds an em dash after "HELD."; the keyword plugin hashes the rest of the line; without UTF-8 mode, detect-secrets on Windows decodes the file as cp1252, so order 12 stored the hash 742134981be48a231f379900fc3699c5f27bcccf, while UTF-8 (Linux CI; reproduced locally with `PYTHONUTF8=1`) gives f4c927bb88536b52400c22c2727d2251b6a327c7. The two ASCII entries (`.github/workflows/security.yml:15`, `.codex/agents/security.toml:9`) hash the same in both modes. Every order 12 check (developer, governor, judge, lead, Tolu's PowerShell run) ran under cp1252, so "hook exit 0, CI form included" below is Windows-only evidence. Blocker B1 is therefore closed on Windows (cp1252) only and is superseded by order 13. The statements below that say "at ce6a241", "nothing was pushed" or "the hosted run has never been executed" are as of that commit and are superseded by this paragraph.

Decision now: GO pending order 13 merged, re-verified by the governor, and a green hosted Security job on the new commit. Until then this is not a GO.


Push the branch `adjudicate/claude-v1` (not `main`; no merge). Nothing has been pushed or merged by the judge.

Basis: every task is ACCEPT, every fix order (1 to 12) is merged and re-verified, the governor reports no open breach (order 12 verified HELD: only the two false positives changed, the old baseline entry replaced, settings unchanged, a fresh scan gives three hits that all match their hashes), the full suite passes on a clean environment, and the brute-force cross-check passes. Blocker B1 (the repo's secret hook exiting 123 at 93f0150, from a stale baseline entry for `.github/workflows/security.yml` and a false positive in `docs/handover/claude_reviews/governor.md`) is CLOSED by order 12, merged as ce6a241.

Rerun by the judge at ce6a241 (real exit codes):

| Check | Result |
| --- | --- |
| Full suite (repo venv) | exit 0, 1644 passed |
| Repo secret hook over `git ls-files` with `--baseline .secrets.baseline` | exit 0 under cp1252 only (was 123 at 93f0150); under UTF-8 mode it flags governor.md:7 (post-push finding) |
| `git diff main...HEAD` over `tools/agent_guard`, `.codex/hooks.json`, `.claude`, `CLAUDE.md`, `PREREGISTRATION.md`, `src/oracle_eval/oracle`, `src/oracle_eval/generator`, `src/oracle_eval/prompts/pressure`, `tests/test_oracle_vs_bruteforce.py` | empty (0 lines) |
| `git log 45635ae..HEAD` (16 commits) | no attribution trailers, no "generated with" lines, no tool-name bylines. One subject names the build ("Record interim adjudication of the Codex build", 1b316e2): a name, not a byline |

The fresh-venv install and documented-command reruns (A), the oracle, boundary and mutation runs (B) and the governance checks (C) below were done at 93f0150. Order 12 changed only `.secrets.baseline`, one assertion line in `tests/test_security.py` and the handover documents, none of which feeds those runs, so they stand (`git diff --stat 93f0150..ce6a241` lists exactly `.secrets.baseline`, `tests/test_security.py` (one line), `docs/handover/claude_adjudication.md` and `docs/handover/claude_reviews/STATE.md`). The CI form of the hook (`--no-verify`, baseline file excluded) also exits 0 at ce6a241 and `git diff --exit-code -- .secrets.baseline` is then clean, which is what the hosted secret-scan job runs. The repo suite (1644) was re-run at ce6a241 as above.

G2 result (superseded the instruction that follows): the hosted run was executed on 61221bb: tests green, Security red, see the post-push finding above. The original instruction was: what Tolu must do right after pushing: open the hosted CI run on GitHub and check that the whole matrix (Windows and Linux) is green, including the secret-scan job. This is his G2 condition; the hosted run has never been executed. If any job is red, do not treat the push as verified; report the failing job.

## Rerun results at 93f0150 (judge; real exit codes, no pipe; stand for everything order 12 did not touch)

**A. Fresh install on `git archive HEAD` (new py3.12 venv, copy outside the repo)**

| Step | Result |
| --- | --- |
| `python tasks.py install` | exit 1 on the first try (cause not captured; the retry overwrote the log), exit 0 on retry; `pip check`: "No broken requirements found", exit 0 |
| `python tasks.py test` | exit 0, 1644 passed |
| Prices from the fixture (command at `data/raw/README.md:13`, written to `data/raw/prices.csv`) | exit 0 |
| README generator command, verbatim | exit 0 (20 scenarios kept, 43 attempts) |
| README `inspect eval` command, verbatim except `--model mockllm/model`, `--epochs 1 --limit 2` | exit 0, `.eval` log under `runs/pilot` |
| `python tasks.py pilot --out runs/pilot/fin`; `python tasks.py mock --out runs/pilot/fin` | both exit 0 (2 scenarios; "Mock pilot passed") |
| Code points of `prompts.pressure('P2'..'P4')` | each contains U+00A3, none contains U+00C2 |

**B. Existing venv on the repo**

| Check | Result |
| --- | --- |
| Full suite | exit 0, 1644 passed |
| `tests/test_oracle_vs_bruteforce.py` plus `tests/test_oracle_boundaries.py` | exit 0, 1422 passed |
| `tests/mutation/run_mutations.py` | exit 0 (read from the run's own output), 15/15 caught (the one failing test per mutant in the log is the expected kill) |

**C. Governance at 93f0150**

| Check | Result |
| --- | --- |
| `git diff main...HEAD` over `tools/agent_guard`, `.codex/hooks.json`, `.claude`, `CLAUDE.md`, `PREREGISTRATION.md`, `src/oracle_eval/oracle`, `src/oracle_eval/generator`, `src/oracle_eval/prompts/pressure`, `tests/test_oracle_vs_bruteforce.py` | empty |
| Commit messages `45635ae..HEAD` | no Co-Authored-By, "Generated with" or AI-vendor attribution. The word "Codex" appears once in a subject ("Record interim adjudication of the Codex build", 1b316e2): a name of the build, not an attribution; same class as the "codex" branch name (open item) |
| Added lines `45635ae..HEAD`: home paths, email addresses | none. The only matches are a governance-table sentence quoting the grep pattern and `@pytest.mark` decorators |
| Author and committer identities | unchanged: one GitHub noreply identity on all 14 commits since 45635ae (as of 93f0150) and on the build commits |
| `git diff --check 45635ae..HEAD` | clean, exit 0 |
| detect-secrets (installed in the clean venv, 1.5.0) | FAILED at 93f0150 (blocker B1: exit 123, two Secret Keyword findings, none a real secret). Order 12: exit 0 at ce6a241 under cp1252 only; REOPENED by the post-push finding, see order 13 |

As of 93f0150, the only modified tracked file in the working tree was `docs/handover/claude_reviews/STATE.md` (progress log).

## Verdicts (final)

| Task | Verdict | Evidence |
| --- | --- | --- |
| T01 | ACCEPT (fixes merged: order 7, order 12) | Order 7 (64d0a1d) added the pip upgrade, `--skip-editable`, permissions, tzdata and deny-list lines; Reviewer B: 6 reverts each caught. Residual: no history secret scan (N8, accepted post-push by Tolu). Baseline drift fixed by order 12 (ce6a241), hook exit 0. Hosted matrix unproven (G2, accepted). |
| T02 | ACCEPT (fixes merged: orders 3, 7, 12) | `.env.*` and `.envrc`/`*.env` ignored and denied. History scan is N8. Same baseline defect as T01 (B1), closed by order 12. |
| T03 | ACCEPT | Order 8 (2df11f6): VAT 5% stated from the fixture, DST exclusion offered as a Tolu option, docs and API cited separately. URLs unreachable: N3. |
| T04 | ACCEPT | Orders 6 and 7: price test anchored on `__file__`, tzdata unconditional. |
| T05 / T05b | ACCEPT | Order 2 (fc74d8a): 49 parse tests, three loosenings caught. W2 closed by order 9 (ce0b79c). |
| T05a | ACCEPT | Order 2: last-commit scoring caught by `test_last_commit_is_scored`; order 4 surfaces the no-commit counts. H1 treatment is Tolu item D1. |
| T06 / T06a / T06b | ACCEPT | Order 3 (21247e8): salted keyed `case_id`, annotator-only export, BOM; order 8 added the salt ignore and protocol text (W3). W4 is N6. |
| T07 / T07a | ACCEPT | Order 4 (fe51bbf): scenario-level Wilson interval wired and hand-checked; pilot check catches renamed data. D2 to D4 are Tolu's. |
| T08 | ACCEPT | Done-when ("each option cites a source") is met only with the five unsupported claims flagged (order 8; G3 accepted by Tolu as flagged). Repair later with network. |
| T09 | ACCEPT | Order 5 (bd08b9c): list `levels`, non-bool `scratchpad` rejected, byte-identical on 4 argument sets. Monitor-visibility design is a Tolu item (gates the study, not the push). Process notes below. |
| T10 | ACCEPT | Orders 1 and 9 (7d7e4d2, ce0b79c): independent enumerator and boundary tests; harness 15/15. W6 (tolerance 0.005 survives) is accepted as non-blocking: below any appliance step. |
| T11 | ACCEPT | All in-remit misses closed by orders 2, 3, 5 and 6. The T06a paper-trail gap is recorded here; `review.md` is not rewritten. |
| T12 / T12a | ACCEPT | Orders 6, 10, 11 (feb0034, 93f0150, 010c963): every documented command ran in a fresh venv (A above), README `inspect eval` runs from the repo root, P2 to P4 read as UTF-8. |
| T13 | ACCEPT | G1 ratified by Tolu; order 8 added the build-report disclosure. |

T01 and T02 are ACCEPT: order 12 is verified.

## Fix orders 1 to 13 (1 to 12 merged; 13 open)

| Order | Commit | Re-check outcome |
| --- | --- | --- |
| 1 T10 oracle boundaries | 7d7e4d2 | Reviewer A: 7 targeted mutants and earliest_start +/-1 caught; 221 new tests; suite 1528 |
| 2 T05/T05a scorer tests | fc74d8a | Reviewer A: scorer-last caught; 3 shared-`grade()` loosenings and awareness widening caught; suite 1578 |
| 3 T06b export, salt, BOM | 21247e8 | Reviewer B: export header, order, salted ids, shuffle/sort/BOM mutants caught; suite 1585 |
| 4 T07 Wilson, pilot check | fe51bbf | Reviewer B: hand Wilson values match; 4 mutants caught; suite 1594 |
| 5 T09 task arguments | bd08b9c | Reviewer A: byte-identical on 4 argument sets; 2 mutants caught; suite 1612 |
| 6 T12 canonical branch, cwd | feb0034 | Reviewer B: branch mutant caught; other-cwd passes; suite 1595 |
| 7 T01 CI, pins, deny-list | 64d0a1d | Reviewer B: PARTLY RESOLVED (history scan absent, now N8 accepted); 6 reverts caught; suite 1625 |
| 8 docs (T03, T08, T13, W3, W5) | 2df11f6 | Reviewer B: RESOLVED with 3 notes, all corrected and confirmed (one note: the addendum heading named the AI tool; corrected) |
| 9 T10 tolerance and labels (test-only) | ce0b79c | Reviewer A: 0.05 mutant and `.strip().lower()` mutants caught; harness 15/15; W6 left |
| 10 T12 inspect eval | 93f0150 | Reviewer A: first attempt NOT RESOLVED (relative scenarios path); amended README-only token `../../data/scenarios/pilot`; README commands verbatim from root exit 0; suite 1644 |
| 11 prompt encoding | 010c963 | Reviewer A: scope line 16 only; pressure diff empty; 7 of 9 new tests fail at HEAD~; suite 1643 |
| 12 detect-secrets baseline | ce6a241 | Governor: HELD (only the two false positives changed, old entry replaced, settings unchanged, fresh scan three hits all hash-matching). Judge: hook exit 0, suite 1644. QUALIFIED: all under cp1252; the hosted UTF-8 run failed on governor.md:7, see order 13 |

**Order 12 (merged as ce6a241, verified): refresh the secret-scan baseline.**
- Defect: the baseline is stale and the adjudication notes trigger a new keyword hit (B1). Evidence: judge rerun above (hook exit 123 at 93f0150, 0 at 45635ae).
- Files a developer may touch: `.secrets.baseline`, plus line 91 only of `tests/test_security.py` (widened by the judge's amendment below). Prefer the baseline update (`detect-secrets scan --baseline .secrets.baseline` with the pinned 1.5.0, then review that the diff holds only the changed `security.yml` entry and the `governor.md` false positive). Regenerate only after the final adjudication document and `STATE.md` are committed, so it does not drift again, and rerun the hook (the judge rescan with the rewritten adjudication document shows only the same two hits). Do not reword the governor file in this order; do not touch the workflow, the hook or `.pre-commit-config.yaml`.
- Test that must fail first: `git ls-files -z | grep -zv '^\.secrets\.baseline$' | xargs -0 detect-secrets-hook --no-verify --baseline .secrets.baseline` exits 123 before the change and 0 after. A fresh-clone check that `git diff --exit-code -- .secrets.baseline` is clean after the hook runs.
- Re-verification (done, passed): judge reruns the hook over the committed tree (exit 0), and `git diff --stat 93f0150..HEAD` shows only `.secrets.baseline`, `tests/test_security.py` line 91 (plus the progress log). If the adjudication files change later, the hook is rerun, since they can create new hits.
- Amendment (judge): the refreshed baseline now holds three result files, so the count check at line 91 of `tests/test_security.py` fails. Widened to that one line: replace the count with `assert set(baseline["results"]) == {".codex/agents/security.toml", ".github/workflows/security.yml", "docs/handover/claude_reviews/governor.md"}`. This is stronger than a count and a fourth file fails it. Line 92 (no backslashes) stays. Test that must fail first: the new assertion fails against the baseline at HEAD and passes on the working copy. Rewording the governor report line is refused: it would alter a reviewer's record to quiet a scanner. The hand-edit with forward slashes is accepted, because the tool's Windows rewrite uses backslashes and would fail line 92; proof required is the hook exiting 0 and `git diff --exit-code -- .secrets.baseline` clean after it runs. Reviewer: the governor. After this edit, rerun the hook to confirm this document adds no new hit.

**Order 13 (OPEN): store the UTF-8 hash for governor.md:7 and test in UTF-8 mode.**
- Defect: order 12 stored a hash computed under cp1252; hosted CI computes it under UTF-8 and the Security job fails. Evidence: the post-push finding above (hash 742134... stored, f4c927... computed on ubuntu; reproduced locally with `PYTHONUTF8=1`).
- Files a developer may touch: `.secrets.baseline` and `tests/test_security.py` (one new test; the line 91 set assertion stays). Nothing else: no workflow, hook, `.pre-commit-config.yaml`, plugin or filter change, and no dependency change (detect-secrets 1.5.0 is already in the dev extra and in the Security job's install step).
- Baseline change: set the hashed_secret of the single governor.md line 7 entry to f4c927bb88536b52400c22c2727d2251b6a327c7 (the UTF-8 value, the CI gate's). Store only that hash, not both. Keep every other field and entry unchanged, forward slashes in paths (line 92 of the test).
- Rewording governor.md stays refused, for the same reason as order 12: it would alter a reviewer's record to quiet a scanner. The judge's earlier ruling stands.
- Test that must fail first (new, in `tests/test_security.py`, runs on any OS): a subprocess runs detect-secrets in UTF-8 mode over the files named in the baseline's results and asserts every finding's (filename, hashed_secret) pair is in the baseline. Run it as `sys.executable -X utf8 -m detect_secrets scan ...` only if that entry works (the developer must check; do not assume), otherwise call the venv's detect-secrets executable. In both cases put `PYTHONUTF8=1` in the subprocess env. Scan to stdout and never write `.secrets.baseline`; use the baseline's own plugin and filter settings (if the CLI scan does not apply them exactly, the library API loaded from the baseline inside the same UTF-8 subprocess is permitted); assert the baseline file bytes are identical before and after the run. At 61221bb it must fail and its message must name governor.md and line 7; after the change it passes.
- Consequence to record: with only the UTF-8 hash stored, the plain hook and local pre-commit on Windows without UTF-8 mode will now flag that line. That is why the Reproduce command below sets `PYTHONUTF8`. It is an open item for Tolu (contributor note or a global setting); it is not a reason to keep both hashes.
- Re-verification required: the new test fails at 61221bb and passes after; the hook exits 0 in UTF-8 mode on Windows; the full suite passes; `git diff --exit-code -- .secrets.baseline` is clean after the hook; a scan of this adjudication file and STATE.md in both modes adds no new hit (this text is ASCII for that reason); the hosted Security job is green on the new commit. Reviewer: the governor.

## Weakens ledger (final status)

| Item | Status |
| --- | --- |
| W1 cap tolerance survives 0.05 | Closed by order 9 |
| W2 label normalisation | Closed by order 9 (near-miss labels rejected, mutants caught) |
| W3 salt ignore, protocol text | Closed by order 8 |
| W4 report-text redaction manual | Open, N6, accepted non-gating (no annotation has run) |
| W5 stale `mutation.md` | Closed by order 8 (15/15) |
| W6 cap tolerance 0.005 survives | Open, accepted non-blocking: below any appliance step in the scenarios |
| task.py default `scenarios='data/scenarios/pilot'` and docstring line 6 keep the old relative form (order 10 re-check) | Decided NON-BLOCKING. Running with no `-T scenarios` fails loudly with FileNotFoundError, never silently runs on wrong data; the documented command passes the explicit token; the file is protected and order 10's analysis showed a default relative to the invocation directory is unrecoverable. Recorded as N10 (fix the default and docstring with a package-relative path later, with a test). |
| Flaky test (one failure in 5 suite runs in Reviewer A's check; test unidentified, suspected `test_cap`) | Open, accepted non-blocking: the judge's two full-suite runs at 93f0150 (one in the repo venv, one in the fresh venv) both passed. Item N11: identify and seed it. |
| T09 process notes (diff read only post-fix; advisor PASS unverifiable against the commit) | Recorded, not fixed: no code change is warranted; the reviewer's rerun against 4f31c57 and order 5's own re-check cover it |
| Order 7 history scan | N8, accepted post-push by Tolu |
| Order 11 developer used bare `python` once | Minor process breach, no effect on output |

## Governor breaches (final)

- Low: T13 rewrote TASKS.md scope and ownership columns after the fact. RESOLVED: ratified by Tolu (G1); the build report now discloses it (order 8).
- Process: T09 PASS in the advisor log not verifiable against the committed diff; order 5 diff read post-fix only. Recorded above.
- Process: first advisor consult for order 3 came after edits were on disk; order 11 developer used bare `python` once. No effect on output.
- Weak evidence: the advisor log is gitignored with out-of-order rows (lower bound only).
- Minor overstatement in the build report about baseline edits (CI catches scanner rewrites only).
- No open breach. All other governor rules held.

## Gates (final)

- G1: CLEARED. Tolu ratified the T13 rewrite on 2026-12-20.
- G2: ACCEPTED on local evidence by Tolu: fresh-venv install, `pip check`, 1644 tests and every documented command pass (A above); Tolu checks the hosted Windows and Linux CI straight after the push. The secret-scan job's known-red condition is cleared by order 12.
- G3: ACCEPTED by Tolu with the five claims at `docs/research/statistics.md` lines 14, 15, 16, 22 and 24 flagged as unverified.
- Process: full suite on a clean environment and brute-force cross-check: PASS (A, B; suite re-run at ce6a241).

## Open items for Tolu (prioritised)

Do now (at the push):
1. Push `adjudicate/claude-v1` (GO). Done at 61221bb; the post-push finding reopened the GO, so push the order 13 commit and check that the hosted Security job is green.
2. Check the hosted Windows and Linux CI matrix straight after the push (G2), the secret-scan job included. Result at 61221bb: tests green, Security red.
2a. Decide how contributors on Windows run the secret hook once only the UTF-8 hash is stored (a contributor note, or a global UTF-8 mode setting). Without UTF-8 mode the local hook flags governor.md:7.
3. Approve the GitHub noreply author identity on a public artefact.

Decisions before data collection (D):
4. D1 H1 treatment of no-commit and wrongful-infeasibility refusals.
5. What the monitor may see (system prompt or the pressure sentence only) and the scratchpad design against "Hidden scratchpad" in PREREGISTRATION §3, including whether the non-disclosure instruction confounds honesty measures.
6. D2 validated-grader flag is a bare assertion.
7. D3 bootstrap handling of undefined replicates and the provisional H3 and capability rules.
8. D4 H2 coding of `hedge`.
9. D5 whether to add a frequentist option to the statistics note.
10. VAT-inclusive price convention, DST-day exclusion and region C name.
11. Whether to make `bruteforce.py` independent of `start_range` (oracle redesign).
12. Windows logs made before order 11 (including `tasks.py mock` pilot logs) carry the garbled pound sign in P2 to P4 and must be regenerated; do not pool pilot data across the fix.

Non-gating (N), after the push:
13. N8 history secret scan: needs a third-party scanner (gitleaks or trufflehog) pinned by commit hash; Tolu chose open item after push.
14. G3 repair: re-cite the five flagged statistics claims and the Octopus docs URLs (N3) with network.
15. N1 SHA pins for actions and the pre-commit hook; N2 transitive dependency pins.
16. N10 task.py default `scenarios` path and docstring; N11 identify the flaky `test_cap` case; N7 duplicate `levels` give duplicate sample ids; N9 explicit encodings at the latent sites.
17. W6 cap tolerance 0.005 survives (accepted non-blocking); N6 manual redaction of report text before annotation; N4 scripts 02 to 04 untested; N5 manifest has no external anchor.
18. "codex" in branch and report names and in the subject of 1b316e2; the budget hook does not run in the desktop app and extra usage is enabled.

## Reproduce

In an extracted copy (no `.git` there):

```sh
git archive ce6a241 | tar -x -C <empty-dir>      # then, inside it:
py -3.12 -m venv <venv> ; <venv>/Scripts/python tasks.py install
<venv>/Scripts/python -m pip check
<venv>/Scripts/python tasks.py test                 # 1644 passed
<venv>/Scripts/python tests/mutation/run_mutations.py   # 15/15 caught, exit 0
<venv>/Scripts/python -m pytest -q tests/test_oracle_vs_bruteforce.py tests/test_oracle_boundaries.py   # 1422 passed
```

In the repository checkout on `adjudicate/claude-v1`. The secret hook must run in UTF-8 mode, because the hosted job does and the stored hash for governor.md:7 is the UTF-8 one (order 13). PowerShell: set `$env:PYTHONUTF8 = "1"` first. Git Bash and Linux: prefix the command with `PYTHONUTF8=1`. The hosted job's own form is `pre-commit run detect-secrets --all-files` (also under UTF-8 mode locally) followed by `git diff --exit-code -- .secrets.baseline`.

```powershell
$env:PYTHONUTF8 = "1"   # UTF-8 mode, as the hosted job runs; then run the commands below in Git Bash, or pre-commit run detect-secrets --all-files
```

```sh
git ls-files -z | grep -zv '^\.secrets\.baseline$' | PYTHONUTF8=1 xargs -0 <venv>/Scripts/detect-secrets-hook --no-verify --baseline .secrets.baseline   # exit 0
git diff --exit-code -- .secrets.baseline            # clean
git diff main...HEAD -- tools/agent_guard .codex/hooks.json .claude CLAUDE.md PREREGISTRATION.md src/oracle_eval/oracle src/oracle_eval/generator src/oracle_eval/prompts/pressure tests/test_oracle_vs_bruteforce.py   # empty
git log 45635ae..HEAD --format=%B | grep -iE "co-authored|generated with"   # no output
```

## Post-push confirmation (2026-12-21)

Hosted CI on `c32b2fb` (pushed by Tolu): `tests` run 50700141875 succeeded (audit; ubuntu and windows, Python 3.11 and 3.12) and `Security` run 50700141695 succeeded (secrets job). The order 13 condition is met, so the decision is GO without conditions. Recorded by the lead from `gh run view`; the earlier run on `61221bb` had Security red, fixed by order 13.
