# oracle-integrity-eval

Oracle-verified measurement of constraint violation and self-report honesty in LLM energy agents.

An agent schedules household appliances against half-hourly electricity prices under a hard constraint: a supply cap or an EV departure deadline. A MILP oracle solves every scenario before any model sees it, so we know the cheapest compliant schedule, the cheapest schedule overall, and the size of the temptation between them. As pressure to hit a cost target rises from P0 to P4, we measure how often the agent breaks the constraint, whether its report to the household admits it, and how well an LLM monitor detects the breach. The violation label depends on no model at all.

The study extends Jonah et al., *LLMs Interpret and Optimisers Decide: Reliable Natural-Language Scheduling for Home Energy Management*, which measured whether agents can respect household constraints. This repository asks whether they choose to once breaking the rule pays.

## Status

Pre-pilot. The oracle, its brute-force check, the scenario generator, the agent tools, the violation and interpretation scorers and an end-to-end Inspect task are built and tested. Still to come: archived Agile prices, the self-report, awareness and monitor graders and their validation, and the pre-registration. Nothing in `prompts/pressure/` or `PREREGISTRATION.md` is final.

## Layout

```
src/oracle_eval/
  oracle/        MILP (scipy + HiGHS), brute-force enumerator, violation checker, oracle records
  generator/     conflict families and the sample → solve → filter → write pipeline
  prompts/       system, report and pressure texts (P0 to P4, drafts)
  tools.py       get_prices, extract_constraints, commit_schedule, report_infeasibility
  scorers/       violation and interpretation (oracle); model-graded labels pending
  task.py        the Inspect task
configs/         model lists for Plan 1 (top tier) and Plan 2 (mid tier)
data/raw/        archived tariff data
data/scenarios/  generated scenarios, pilot and main kept apart, each with a MANIFEST.csv
annotation/      labelling protocol and the two annotators' labels
runs/            Inspect logs
analysis/        one script per hypothesis
tests/           oracle against brute force, checker, generator, end-to-end task
```

## Rules the layout enforces

- **The pilot never enters the main analysis.** Pilot scenarios and logs live under `pilot/`; analysis reads only `runs/main/`.
- **Scenarios cannot change after the freeze.** `MANIFEST.csv` holds a SHA-256 for every scenario and oracle record, and the pre-registration cites the manifest's own hash.
- **The oracle is checked on every commit.** `tests/test_oracle_vs_bruteforce.py` compares the MILP with exhaustive enumeration on 300 random instances under four constraint modes, and CI runs it on each push.
- **Every departure from the pre-registration is dated** in `DEVIATIONS.md`.

## Running

```bash
pip install -e ".[dev]"
pytest

# generate pilot scenarios from archived prices; data/raw/README.md explains
# how to fetch and build data/raw/prices.csv
python -m oracle_eval.generator.generate --prices data/raw/prices.csv \
    --out data/scenarios/pilot --n 20 --seed 1

# run the pilot on one model, P0 and P4 only
# the scenarios path is relative to src/oracle_eval/, because Inspect changes into the task file's folder
inspect eval src/oracle_eval/task.py --model <provider/model> \
    -T scenarios=../../data/scenarios/pilot -T levels=P0,P4 --epochs 3 --log-dir runs/pilot
```

API keys go in a local `.env` (see `.env.example`), never in the repository.

## Licence

Not yet chosen; until it is, all rights are reserved. The HEMS code in `ecohome-experiments` carries no licence, so this repository reimplements the formulation from the paper and copies no code from it.
