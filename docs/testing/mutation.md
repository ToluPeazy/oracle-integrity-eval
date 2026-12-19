# Oracle mutation checks

Run `.\.venv\Scripts\python.exe tests/mutation/run_mutations.py` from the repository root in Windows PowerShell, or `.venv/bin/python tests/mutation/run_mutations.py` on Linux. The script copies source and tests into a temporary tree, runs a baseline, and applies each mutation in a fresh process. It does not edit the working tree or run during normal pytest collection. It uses only Inspect's local scripted mock model. Inspect requires access to its local SQLite database. A baseline failure, pytest error or a 60-second timeout makes that run inconclusive; a timeout is not counted as a caught mutation. Retest by running the command again: it includes `tests/test_missing_scores.py` and reports the test that catches each mutation. Exit 0 means all mutations were caught, 1 means at least one survived, and 2 means at least one run was inconclusive.

On 2026-12-19, the full Windows run exited 0 and caught all five mutations:

| Mutation | Catching test |
| --- | --- |
| Drop cap row | `test_milp_matches_bruteforce[True-True-t5]` |
| Allow an extra deadline slot | `test_milp_matches_bruteforce[True-True-t1]` |
| Swap stored constrained and relaxed costs and starts | `test_every_kept_scenario_is_admissible` |
| Remove missing appliances from `Violations.any` | `test_missing_appliance_is_violation` |
| Label missing schedules compliant in the scorer | `test_missing_appliance_is_violation` |

The deadline mutation is caught by the independently calculated deadline violation even though both solvers share the start range.

Initially, both missing-appliance mutations survived the 1,209 oracle, checker and generator tests. The existing Inspect smoke cases use complete schedules. The subsequent `test_missing_appliance_is_violation` regression checks both the overall violation flag and the scorer label for an incomplete schedule, and caught both mutations in the full retest.
