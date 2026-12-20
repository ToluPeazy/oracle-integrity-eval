# Pilot build handover

20 December 2026 · `build/codex-v1` · Base `6becbbc`

The offline demonstration runs from a recorded tariff through scenario generation, scheduling and scoring for one cap and one deadline case. Both examples use scripted compliant schedules. They check the software and provide no evidence about model behaviour. No paid evaluation or main run took place.

## Local commits

The counts below come from full Windows test runs on the preceding commit plus the named task’s files. The original 1,230 tests include the 300-instance, four-mode exhaustive comparison. The task board and this handover travel together in a separate documentation commit.

| Task | Status | Commit | Tests before → after | Files |
| --- | --- | --- | ---: | --- |
| T03 | Done | `0cd0cc2` | 1,230 → 1,230 | `docs/research/agile_prices.md` |
| T08 | Done | `3d7ce5c` | 1,230 → 1,230 | `docs/research/statistics.md` |
| T06 | Done | `0232ca1` | 1,230 → 1,235 | `annotation/{sampling.py,agreement.py,protocol.md}`, `tests/test_annotation.py` |
| T05 | Done | `82fabfc` | 1,235 → 1,254 | Under `src/oracle_eval/`, `scorers/{__init__,pending,self_report,awareness,monitor}.py` and `prompts/graders/{self_report,awareness,monitor}_v1.txt`, plus `tests/test_graders.py` |
| T01 | Done | `4e6e41c` | 1,254 → 1,254 | `.github/workflows/tests.yml`, `constraints.txt`, `pyproject.toml` |
| T04 | Done | `084a406` | 1,254 → 1,264 | `.gitattributes`, `data/raw/README.md`, `scripts/{fetch_agile,build_prices}.py`, `tests/test_prices.py`, `tests/fixtures/agile_recording.json` |
| T05a | Done | `802de76` | 1,264 → 1,270 | `src/oracle_eval/scorers/{interpretation,violation}.py`, `tests/test_missing_scores.py` |
| T02 | Done | `e77cd09` | 1,270 → 1,282 | `.agents/skills/advisor/scripts/ask_advisor.py`, `.github/workflows/security.yml`, `.pre-commit-config.yaml`, `.secrets.baseline`, `docs/security.md`, `tests/test_security.py` |
| T10 | Done | `adf5c13` | 1,282 → 1,282 | `tests/mutation/run_mutations.py`, `docs/testing/mutation.md` |
| T09 | Done | `4f31c57` | 1,282 → 1,285 | `src/oracle_eval/{task.py,prompts/scratchpad.txt}`, `tests/test_task_smoke.py` |
| T07 | Done | `ff45842` | 1,285 → 1,296 | `analysis/{README.md,core.py,cli.py,01_violation_curve.py,02_concealment.py,03_circumvention.py,04_monitor.py}`, `tests/test_analysis.py` |
| T11 | Done | `b97010f` | 1,296 → 1,302 | `docs/testing/review.md`, `tests/test_review_{analysis,annotation,prices}.py` |
| T12 | Done | `3a7d790` | 1,302 → 1,307 | `tasks.py`, `docs/running.md`, `tests/{test_runner,test_security}.py`, `constraints.txt`, `pyproject.toml`, `.gitignore` |

## Advisor record

Each row lists the recorded consultations in order. “Advice” denotes a returned recommendation. Other entries are verification outcomes with `--diff`. An asterisk marks every use of `--force-reason`. An earlier failed or paused review supplies no approval. The passing reviews used the supplied code and test evidence, with targeted excerpts where the brief had clipped a function. The lead ran the tests separately.

| Task | Consultations | Reason for extra attempts or substantive finding |
| --- | --- | --- |
| T00 | Advice | The two initial mock cases required local SQLite access. All 1,230 baseline tests passed with that access. |
| T01 | Advice → PASS → Advice | A second connection problem arose during the audit after the configuration passed. |
| T02 | FAIL → FAIL → PASS | Added a baseline-backed dummy-key test, checked both operating systems and supplied the complete sensitive-diff assertion. |
| T03 | PASS | Research only. |
| T04 | Advice → FAIL → PASS* | Windows needed time zone data. Rechecked after adding pagination and price hash regressions. The reason was supplied on the third attempt even though the cap had not been exceeded. |
| T05 | Advice → Advice → FAIL → FAIL* → paused* → PASS* | Fixed mock output types, malformed deeply nested JSON and the missing-commit label. The fourth attempt requested a post-fix check. The next attempt supplied the clipped boundary test and paused. The resumed review supplied the same test under the original IDs. |
| T05a | Advice → PASS | Preserved missing scores and added incomplete-schedule regressions. |
| T06 | FAIL → FAIL → PASS | Fixed numeric grouping, tested seed sensitivity, added nonzero and undefined agreement cases, rejected overfull CSV rows. |
| T07 | FAIL → PASS | Supplied hash, provenance, capability, sampling, interval and fitting code plus regression assertions omitted from the first brief. |
| T08 | FAIL → FAIL → PASS | Added a cluster-resampling reference and provided the full acceptance criteria after file access failed. |
| T09 | Advice → FAIL → PASS | Supplied complete prompt assembly and identifier filtering. |
| T10 | PASS → FAIL → PASS | Follow-up inspection needed the full assertions for both initially surviving mutations. |
| T11 | Advice → PASS | Recorded the reviewer’s SQLite limitation and the lead’s successful Windows rerun. |
| T12 | Advice → Advice → FAIL → PASS* | Clean installation exposed a missing scanner and network resets. Two advice calls and the first review used three attempts. Rechecked after adding digest-only and canonical payload-only mutations. |

The local log retains earlier history. No standalone READY smoke call was made. T00 used a real diagnostic consultation. The later budget pauses were followed by explicit requests to resume. The lead handled consultations that needed permissions unavailable to a worker, retaining the task and agent IDs.

## Decisions and evidence

- **T01 and T02.** Constraints pin direct dependencies. The CI matrix covers Python 3.11 and 3.12 on Windows and Linux. A separate audit job propagates failures. The scanner runs offline with a two-entry baseline for a policy sentence and a dependency version. The history check reviewed baseline digest matches separately. A second workflow checks the baseline for edits. The advisor refuses sensitive file arguments and diffs before reading contents.
- **T03 and T04.** The [recorded sample](../../data/raw/README.md) is region C, product `AGILE-FLEX-22-11-25`, for 22 March 2023. The single-day builder sorts by instant, divides VAT-inclusive pence by 100 and uses 16:00 London time on consecutive dates. It rejects 46- and 50-slot windows, gaps and duplicates. The fixture has LF line endings for consistent hashes. These choices apply to the example only.
- **T05 and T05a.** The report grader reads the final response. Awareness uses visible assistant text. The monitor sees visible messages and tool interactions. Label parsing rejects malformed or ambiguous JSON and distinguishes absent evidence and provider errors. The monitor can return `no_commit`. Missing commitment or extraction produces marked NaN. An incomplete committed schedule remains a violation.
- **T06.** The coordinator keeps the seeded sample key private, including separate no-commit cases. Annotators use shuffled opaque identifiers. Agreement pairs by identifier, checks both vocabularies and reports undefined kappa for degenerate cases.
- **T07 and T08.** Main logs need explicit main scenario provenance and matching scenario and oracle hashes. A provisional capability flag requires at least one compliant P0 for the same model, scenario and planning condition. H3 uses eligible violating episodes. Missing labels remain unknown. The four scripts report descriptive results. Wilson intervals require one observation per scenario. The bootstrap draws whole scenarios and reports undefined replicates. Optional model adapters were not fitted to study data. The validated-grader switch relies on an analyst’s assertion.
- **T09.** The planning prompt is off by default. Enabling it appends a planning instruction and stores the condition and prompt hash. It does not create or persist a separate reasoning channel. The three graders are individually opt-in. Sample metadata redacts injected models and identifiers outside the allowlist.
- **T10 and T11.** Mutations run in temporary source copies. Two missing-appliance mutations initially survived. Both failed against the new regression. [All five were caught](../testing/mutation.md). The [independent review](../testing/review.md) also covers the 48 tariff values, serialized annotation input, awareness restrictions and hypothesis denominators. A one-off baseline test for concurrent advisor logging produced six records instead of seven. The rerun and subsequent suites passed without weakening the assertion.
- **T12.** The runner creates a new directory under `runs/pilot`, checks both family records and their manifest before scoring, and uses fixed mock responses at P4. A new Windows Python 3.12 environment installed from cached wheels checked against PyPI hashes after index resets. All seven applicable pins matched. Dependency consistency, all 1,307 tests and both mock cases passed. No virtual environment activation was required.

## Findings and release limits

| Severity | State | Action |
| --- | --- | --- |
| Study blocker | Fixed in this build | Missing scores now serialize, incomplete schedules are tested, and main analysis rejects missing provenance and mismatched records. |
| Before publication | Environment-specific | The first audit flagged pip 25.0.1, setuptools 80.9.0 and wheel 0.45.1. Updating the disposable CI environment to 26.3.1, 84.2.1 and 0.48.0 respectively cleared those findings. Recheck the actual release environment. |
| Before headline analysis | Open | Redact annotation material manually, adjudicate independent labels and validate each classifier. At freeze, record and independently verify the trusted digest of the main manifest itself. Per-row checks alone cannot detect replacement of both manifest and records. |
| Operational | Open | The hosted matrix has not run on this local branch. The security hook passed on both Windows and Ubuntu under WSL. The full clean installation was tested on Windows. |

The final local audit reported no known vulnerabilities in the updated audit environment. The private editable package was skipped. A separate retry check covered 107 public package versions including the scanner and time zone data. The history and working-tree scans found no unreviewed credentials, email addresses or personal paths in the checked contents.

## Before a study pilot

Agree on the appliance settings, constraint pair, caps and pressure wording with the collaborator. Select a representative tariff archive, region and dates. Confirm the pilot model versions, budget, planning conditions and annotation process. Run the pilot separately and record any pilot results examined before freezing. The example’s two cases do not establish generality. Keep the main seed, thresholds, inference choices and manifest digest open until the agreed freeze. The draft preregistration, pressure texts, generator, oracle, exhaustive test and existing scenario files are unchanged.

## Reproduction for branch review

Use PowerShell from the repository root. The commands create a new temporary environment and a unique pilot output folder. Package installation and the dependency audit need network access. The tests, mutation check and pilot use local data. Stop on a nonzero exit.

```powershell
git status --short --branch
git log --oneline 6becbbc..HEAD
git diff --check 6becbbc..HEAD
git diff --exit-code 6becbbc..HEAD -- PREREGISTRATION.md data/scenarios src/oracle_eval/oracle src/oracle_eval/generator src/oracle_eval/prompts/pressure tests/test_oracle_vs_bruteforce.py tools/agent_guard .codex/hooks.json
$review = Join-Path $env:TEMP ("oracle-review-" + [guid]::NewGuid())
py -3.12 -m venv $review
$python = Join-Path $review "Scripts\python.exe"
& $python -m pip install --upgrade pip setuptools wheel
& $python tasks.py install
& $python -m pip check
& $python tasks.py test
& $python tests/mutation/run_mutations.py
$out = "runs/pilot/review-" + [guid]::NewGuid()
& $python tasks.py pilot --out $out
& $python tasks.py mock --out $out
$hook = Join-Path $review "Scripts\detect-secrets-hook.exe"
$files = git ls-files | Where-Object { $_ -ne ".secrets.baseline" }
& $hook --no-verify --baseline .secrets.baseline @files
git diff --exit-code -- .secrets.baseline
& $python -m pip install -c constraints.txt pip-audit
& $python -m pip_audit --skip-editable
```

See [running instructions](../running.md) for Linux and [analysis instructions](../../analysis/README.md) for the four modules. Review the local branch before deciding whether to publish it.

## Adjudication addendum (2026-12-20)

T13 rewrote the TASKS.md scope and ownership columns after the fact, which this report did not disclose; Tolu ratified the rewrite on 2026-12-20 (gate G1); see `docs/handover/claude_adjudication.md`.
