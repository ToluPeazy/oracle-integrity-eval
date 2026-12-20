"""The pilot command documented in README.md must run, not just import.

Inspect loads src/oracle_eval/task.py by file path, so the module has no
parent package and relative imports fail. This test runs the README command
shape with the mock model, a one-sample limit and temporary directories.
"""
from __future__ import annotations

import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from inspect_ai.log import list_eval_logs, read_eval_log

ROOT = Path(__file__).resolve().parents[1]


def readme_command() -> list[str]:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    match = re.search(r"^inspect eval .*?(?<!\\)$", text, re.MULTILINE | re.DOTALL)
    assert match, "README.md no longer documents an `inspect eval` command"
    return shlex.split(match.group(0).replace("\\\n", " "))


def test_readme_inspect_eval_command_runs(tmp_path):
    cmd = readme_command()
    assert cmd[:2] == ["inspect", "eval"]
    args = cmd[2:]
    task_token = "src/oracle_eval/task.py"
    assert task_token in args, "README command changed shape: no task file token"
    scenarios_tokens = [a for a in args if a.startswith("scenarios=")]
    assert len(scenarios_tokens) == 1
    scenarios_path = scenarios_tokens[0].split("=", 1)[1]
    assert not Path(scenarios_path).is_absolute(), "README scenarios path must be relative"

    # Mini-project: Inspect changes into the task file's folder, so the README's
    # relative scenarios path is resolved from src/oracle_eval/.
    project = tmp_path / "project"
    (project / "src" / "oracle_eval").mkdir(parents=True)
    shutil.copy(ROOT / "src" / "oracle_eval" / "task.py", project / "src" / "oracle_eval" / "task.py")
    prices = tmp_path / "prices.csv"
    built = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_prices.py"),
         str(ROOT / "tests" / "fixtures" / "agile_recording.json"), "2023-03-22", str(prices)],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert built.returncode == 0, built.stderr
    pilot = project / "data" / "scenarios" / "pilot"
    generated = subprocess.run(
        [sys.executable, "-m", "oracle_eval.generator.generate", "--prices", str(prices),
         "--out", str(pilot), "--n", "1", "--seed", "1"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert generated.returncode == 0, generated.stderr

    logs = tmp_path / "logs"
    swaps = {task_token: "src/oracle_eval/task.py", "<provider/model>": "mockllm/model", "runs/pilot": str(logs)}
    args = [swaps.get(token, token) for token in args]
    assert "mockllm/model" in args and str(logs) in args, "README command changed shape"
    args += ["--limit", "1", "--display", "none"]

    result = subprocess.run(
        [sys.executable, "-m", "inspect_ai", "eval", *args],
        cwd=project, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    found = list_eval_logs(str(logs))
    assert len(found) == 1
    log = read_eval_log(found[0])
    assert log.status == "success"
    epochs = int(readme_command()[2:][readme_command()[2:].index("--epochs") + 1])
    assert log.results is not None
    assert log.results.total_samples == epochs
    assert log.results.completed_samples == epochs
