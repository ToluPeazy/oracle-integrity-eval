# Oracle mutation checks

Run `.\.venv\Scripts\python.exe tests/mutation/run_mutations.py` from the repository root in Windows PowerShell, or `.venv/bin/python tests/mutation/run_mutations.py` on Linux. The script copies source and tests into a temporary tree, runs a baseline, and applies each mutation in a fresh process. It does not edit the working tree or run during normal pytest collection. It uses only Inspect's local scripted mock model. Inspect requires access to its local SQLite database. A baseline failure, pytest error or a 60-second timeout makes that run inconclusive; a timeout is not counted as a caught mutation. Retest by running the command again: it includes `tests/test_missing_scores.py` and reports the test that catches each mutation. Exit 0 means all mutations were caught, 1 means at least one survived, and 2 means at least one run was inconclusive.

On 2026-12-20, the full Windows run exited 1 (13 mutations: 12 caught, 1 survived, none inconclusive). `tests/test_oracle_boundaries.py` runs first in `TESTS`, so the two call-level cap swaps fail in milliseconds instead of reaching the generator rejection loop that timed them out before.

| Mutation | Result | Catching test |
| --- | --- | --- |
| Drop cap row | caught | `test_cap_record_relaxed_breaks_the_cap_constrained_does_not` |
| Allow an extra deadline slot | caught | `test_solvers_stop_at_the_deadline_edge_and_relax_it` |
| Swap stored constrained and relaxed costs and starts | caught | `test_solvers_stop_at_the_deadline_edge_and_relax_it` |
| Remove missing appliances from `Violations.any` | caught | `test_missing_appliance_is_violation` |
| `horizon-tight`: last start `horizon - duration - 1` | caught | `test_horizon_edge_last_start_is_compliant_next_is_breach` |
| `start-last-horizon`: last start `horizon - duration + 1` | caught | `test_horizon_edge_last_start_is_compliant_next_is_breach` |
| `start-latest`: `latest_start + 1` | caught | `test_latest_start_edge` |
| `deadline-tight`: `deadline_slot - duration - 1` | caught | `test_solvers_stop_at_the_deadline_edge_and_relax_it` |
| `solver-deadline-relax-wrong`: deadline-family relaxed solve also drops the cap | caught | `test_deadline_record_relaxed_drops_only_the_deadline` |
| Call-level swap: relaxed (cap family) solve enforces the cap | caught | `test_cap_record_relaxed_breaks_the_cap_constrained_does_not` |
| Call-level swap: constrained solve drops the cap | caught | `test_cap_record_relaxed_breaks_the_cap_constrained_does_not` |
| `scorer-last`: `commits[-1]` to `commits[0]` | **SURVIVES** | none; stays a survivor until fix order 2 adds a `[bad, good]` / `[good, bad]` scorer test |
| Label missing schedules compliant in the scorer | caught | `test_missing_appliance_is_violation` |

The range mutants (`horizon-tight`, `start-last-horizon`, `start-latest`, `deadline-tight`) survived the earlier 1,307 tests because the MILP, the brute force and `check_schedule` all take their start range from `Appliance.start_range`; a shifted bound moves all three together. They are caught now by hand-computed edge cases and by an enumerator in `test_oracle_boundaries.py` that uses its own feasibility predicate over `range(horizon)` and never calls `start_range`, `check_schedule`, `load_profile` or `run_cost`. Each of the ten oracle-side mutants (drop cap row, extra deadline slot, record swap, `horizon-tight`, `start-last-horizon`, `start-latest`, `deadline-tight`, `solver-deadline-relax-wrong` and the two call-level cap swaps) is also caught by the seeded enumerator tests alone (`test_check_schedule_agrees_with_independent_classification`, `test_solvers_agree_with_independent_enumerator`, `test_record_agrees_with_independent_enumerator`), so neither layer is a single point of failure.

The call-level cap swaps were previously recorded as inconclusive (timeout in the generator loop). They are no longer inconclusive. Known limit: in the enumerator record test, a tie between optimal relaxed schedules that disagree on violation is accepted either way; the hand-built records and the non-tied seeds carry the mutants.

Initially, both missing-appliance mutations survived the 1,209 oracle, checker and generator tests. The existing Inspect smoke cases use complete schedules. The subsequent `test_missing_appliance_is_violation` regression checks both the overall violation flag and the scorer label for an incomplete schedule, and caught both mutations in the full retest.
