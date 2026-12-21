# Running the offline pilot example

Run commands from the repository root with Python 3.11 or 3.12. Create a new virtual environment; these commands use the same Python to install and run every task. The install needs package-index access. The tests and example use local data and a mock model; no model API key is needed.

PowerShell 5.1:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe tasks.py install
.\.venv\Scripts\python.exe tasks.py test
.\.venv\Scripts\python.exe tasks.py pilot --out runs/pilot/example-1
.\.venv\Scripts\python.exe tasks.py mock --out runs/pilot/example-1
```

Linux:

```sh
python3.12 -m venv .venv
./.venv/bin/python tasks.py install
./.venv/bin/python tasks.py test
./.venv/bin/python tasks.py pilot --out runs/pilot/example-1
./.venv/bin/python tasks.py mock --out runs/pilot/example-1
```

Choose a new output name for each pilot. The runner refuses to reuse a pilot directory or mock log directory and only accepts output under `runs/pilot`. The pilot command converts the recorded 2023-03-22 Agile fixture with `scripts/build_prices.py`, then generates one cap and one deadline scenario with seed 5 and the standard inclusion rule. It writes prices, scenarios, and their manifest in the chosen directory. These example scenarios are pilot data, not a main pool or a freeze.

The mock command runs a scripted, compliant agent through the actual Inspect task at P4 for each scenario and checks the violation score. Fixed mock usage avoids tokenizer downloads. Inspect logs can contain full episode details; keep them in the pilot directory. The runner does not call a model provider. A failed command exits nonzero; use a fresh directory to retry the mock after a failure.
