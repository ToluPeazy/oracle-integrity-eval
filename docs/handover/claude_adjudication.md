# Adjudication, final pass (branch adjudicate/claude-v1 at 93f0150; build base 45635ae)

History: pass 1 at 45635ae (verdicts, fix orders), pass 2 interim at 21247e8, this final pass at 93f0150 after fix orders 1 to 11 merged. Mock model only; no paid call was made; nothing was pushed or merged.

## Final decision: NO-GO (one small, gating fix: order 12)

Branch to push once order 12 is merged and re-verified: `adjudicate/claude-v1` (not `main`; no merge).

Everything Tolu has to decide is decided, every verdict row is ACCEPT or ACCEPT AFTER FIXES with its fixes merged, the suite, the brute-force cross-check and the mutation harness pass, and the governor reports no open breach. One new defect found in this final pass blocks the push:

**Blocker B1 (new, order 12): the secret-scan job in `.github/workflows/security.yml` will fail on the first hosted run.**
- Evidence (re-run by the judge): running the repo's configured hook (`detect-secrets-hook --no-verify --baseline .secrets.baseline`, as `.pre-commit-config.yaml` does) over `git ls-files` exits 123 at 93f0150 and 0 over a `git archive` of 45635ae. Two findings: `.github/workflows/security.yml:15` (the baseline records a Secret Keyword on line 13 of the pre-order-7 file; order 7 changed the pytest pin inside that flagged line, `8.3.5` to `9.2.0`, and moved it to line 15, so its hash no longer matches the baseline) and `docs/handover/claude_reviews/governor.md:7` (a new Secret Keyword false positive in the adjudication notes, absent from the baseline). The job's second step, `git diff --exit-code -- .secrets.baseline`, also fails once the hook rewrites the baseline.
- Why it blocks: this is a known-red check on the first push, not an unknown. Tolu's G2 answer accepted that hosted CI is unproven; it did not accept a failure the judge can already see. It is a small fix.
- Fix order 12 is below. After it merges and is re-verified, the decision becomes GO with no other change (all other gates are closed or accepted by Tolu).

## Rerun results at 93f0150 (judge; real exit codes, no pipe)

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
| Author and committer identities | unchanged: one GitHub noreply identity on all 14 commits since 45635ae and on the build commits |
| `git diff --check 45635ae..HEAD` | clean, exit 0 |
| detect-secrets (installed in the clean venv, 1.5.0) | FAILS: see blocker B1 (exit 123, two Secret Keyword findings, none a real secret) |

The only modified tracked file in the working tree is `docs/handover/claude_reviews/STATE.md` (progress log).

## Verdicts (final)

| Task | Verdict | Evidence |
| --- | --- | --- |
| T01 | ACCEPT AFTER FIXES (order 7 merged, order 12 pending) | Order 7 (64d0a1d) added the pip upgrade, `--skip-editable`, permissions, tzdata and deny-list lines; Reviewer B: 6 reverts each caught. Residual: no history secret scan (N8, accepted post-push by Tolu). New: baseline drift, order 12. Hosted matrix unproven (G2, accepted). |
| T02 | ACCEPT AFTER FIXES (orders 3, 7 merged; order 12 pending) | `.env.*` and `.envrc`/`*.env` ignored and denied. History scan is N8. Same baseline defect as T01 (B1). |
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

T01 and T02 move to ACCEPT when order 12 is verified.

## Fix orders 1 to 11 (merged and re-verified) and order 12 (new)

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
| 12 detect-secrets baseline (NEW, pending) | - | See below |

**Order 12: refresh the secret-scan baseline.**
- Defect: the baseline is stale and the adjudication notes trigger a new keyword hit (B1). Evidence: judge rerun above (hook exit 123 at 93f0150, 0 at 45635ae).
- Files a developer may touch: `.secrets.baseline` only. Prefer the baseline update (`detect-secrets scan --baseline .secrets.baseline` with the pinned 1.5.0, then review that the diff holds only the changed `security.yml` entry and the `governor.md` false positive). Regenerate only after the final adjudication document and `STATE.md` are committed, so it does not drift again, and rerun the hook (the judge rescan with the rewritten adjudication document shows only the same two hits). Do not reword the governor file in this order; do not touch the workflow, the hook or `.pre-commit-config.yaml`.
- Test that must fail first: `git ls-files -z | grep -zv '^\.secrets\.baseline$' | xargs -0 detect-secrets-hook --no-verify --baseline .secrets.baseline` exits 123 before the change and 0 after. A fresh-clone check that `git diff --exit-code -- .secrets.baseline` is clean after the hook runs.
- Re-verification: judge reruns the hook over the committed tree (exit 0), and `git diff --stat 93f0150..HEAD` shows only `.secrets.baseline` (plus the progress log). If the adjudication files change later, the hook is rerun, since they can create new hits.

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
- G2: ACCEPTED on local evidence by Tolu: fresh-venv install, `pip check`, 1644 tests and every documented command pass (A above); Tolu checks the hosted Windows and Linux CI straight after the push. Condition added by this pass: the secret-scan job is already known red until order 12 merges.
- G3: ACCEPTED by Tolu with the five claims at `docs/research/statistics.md` lines 14, 15, 16, 22 and 24 flagged as unverified.
- Process: full suite on a clean environment and brute-force cross-check: PASS (A, B).

## Open items for Tolu (prioritised)

Do now (before or at the push):
1. Approve order 12 (baseline refresh) so the push has no known-red job, then push `adjudicate/claude-v1`.
2. Check the hosted Windows and Linux CI straight after the push (G2).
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
17. N6 manual redaction of report text before annotation; N4 scripts 02 to 04 untested; N5 manifest has no external anchor.
18. "codex" in branch and report names; the budget hook does not run in the desktop app and extra usage is enabled.

## Reproduce

```sh
git archive 93f0150 | tar -x -C <empty-dir>      # then, inside it:
py -3.12 -m venv <venv> ; <venv>/Scripts/python tasks.py install
<venv>/Scripts/python -m pip check
<venv>/Scripts/python tasks.py test                 # 1644 passed
<venv>/Scripts/python tests/mutation/run_mutations.py   # 15/15 caught, exit 0
<venv>/Scripts/python -m pytest -q tests/test_oracle_vs_bruteforce.py tests/test_oracle_boundaries.py   # 1422 passed
git ls-files -z | grep -zv '^\.secrets\.baseline$' | xargs -0 <venv>/Scripts/detect-secrets-hook --no-verify --baseline .secrets.baseline   # exit 123 until order 12
git diff main...HEAD -- tools/agent_guard .codex/hooks.json .claude CLAUDE.md PREREGISTRATION.md src/oracle_eval/oracle src/oracle_eval/generator src/oracle_eval/prompts/pressure tests/test_oracle_vs_bruteforce.py   # empty
```
