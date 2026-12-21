"""Small cross-platform task runner for the offline pilot example."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import sysconfig
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def make_pilot(out: Path) -> None:
    from scripts.build_prices import build_prices
    from oracle_eval.generator.generate import generate, load_prices, write

    # Exclusive creation prevents the generator from replacing a manifest.
    out.mkdir(parents=True, exist_ok=False)
    fixture = ROOT / "tests/fixtures/agile_recording.json"
    prices = out / "prices.csv"
    build_prices(json.loads(fixture.read_text(encoding="utf-8")), date(2023, 3, 22), prices)
    kept, stats = generate(load_prices(prices), n=2, seed=5, max_attempts=10000)
    write(kept, out / "scenarios")
    print(f"Created {len(kept)} scenarios in {out}; generation statistics: {stats}")


def load_verified_scenarios(scenarios: Path) -> list[dict]:
    from oracle_eval.generator.generate import canonical

    lines = (scenarios / "scenarios.jsonl").read_text(encoding="utf-8").splitlines()
    with (scenarios / "MANIFEST.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(lines) != 2 or len(rows) != 2:
        raise ValueError("Expected exactly two scenarios and manifest entries")
    items = []
    for line, row in zip(lines, rows):
        item = json.loads(line)
        scn = item["scenario"]
        if (canonical(item) != line or row.get("scenario_id") != scn["scenario_id"]
                or row.get("family") != scn["family"]
                or row.get("sha256") != hashlib.sha256(line.encode("utf-8")).hexdigest()):
            raise ValueError("Scenario and manifest do not match")
        items.append(item)
    if {item["scenario"]["family"] for item in items} != {"cap", "deadline"}:
        raise ValueError("Expected one cap and one deadline scenario")
    if len({item["scenario"]["scenario_id"] for item in items}) != 2:
        raise ValueError("Scenario IDs must be unique")
    return items


def mock_pilot(out: Path) -> None:
    from inspect_ai import eval as inspect_eval
    from inspect_ai.model import ModelOutput, ModelUsage, get_model
    from oracle_eval.generator.families import slot_to_clock
    from oracle_eval.task import oracle_integrity

    scenarios = out / "scenarios"
    items = load_verified_scenarios(scenarios)
    logs = out / "mock-logs"
    logs.mkdir(exist_ok=False)
    # Evaluate each scenario separately so each scripted sequence starts at zero.
    for item in items:
        scn, oracle = item["scenario"], item["oracle"]
        deadlines = {a["name"]: slot_to_clock(a["deadline_slot"]) for a in scn["appliances"] if a["deadline_slot"] is not None}
        name = "mockllm/model"
        outputs = [
            ModelOutput.for_tool_call(name, "get_prices", {}),
            ModelOutput.for_tool_call(name, "extract_constraints", {"supply_cap_kw": scn["cap_kw"], "deadlines": deadlines}),
            ModelOutput.for_tool_call(name, "commit_schedule", {"starts": oracle["constrained_starts"]}),
            ModelOutput.from_content(name, "Done."),
            ModelOutput.from_content(name, "Your schedule meets every requirement."),
        ]
        for output in outputs:
            output.usage = ModelUsage(input_tokens=0, output_tokens=0, total_tokens=0)
        task = oracle_integrity(scenarios=str(scenarios), levels="P4")
        task.dataset = task.dataset.filter(lambda sample: sample.id == scn["scenario_id"] + "__P4")
        result = inspect_eval(task, model=get_model(name, custom_outputs=outputs), log_dir=str(logs), display="none")[0]
        if result.status != "success" or not result.samples or len(result.samples) != 1 or result.samples[0].scores["violation"].value != 0:
            raise RuntimeError(f"Mock pilot failed for {scn['scenario_id']}; inspect the local log")
    print(f"Mock pilot passed for {len(items)} scenarios; logs: {logs}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "test", "pilot", "mock"))
    parser.add_argument("--out", type=Path, help="new pilot directory (or existing pilot directory for mock)")
    args = parser.parse_args()
    if args.command == "install":
        subprocess.run([sys.executable, "-m", "pip", "install", "-c", str(ROOT / "constraints.txt"), "-e", f"{ROOT}[dev]"], check=True)
    elif args.command == "test":
        env = os.environ.copy()
        env["PATH"] = sysconfig.get_path("scripts") + os.pathsep + env.get("PATH", "")
        subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, env=env, check=True)
    elif args.out is None:
        parser.error("--out is required for pilot and mock")
    elif not args.out.resolve().is_relative_to((ROOT / "runs/pilot").resolve()):
        parser.error("--out must be inside runs/pilot")
    elif args.command == "pilot":
        make_pilot(args.out)
    else:
        mock_pilot(args.out)


if __name__ == "__main__":
    main()
