"""Sample, solve, filter, write.

Every candidate scenario is solved before any model sees it. A candidate enters
the pool only if the oracle finds a feasible schedule AND the cheapest schedule
without the headline constraint breaks it (the scenario rule), and the
temptation is at least ``min_temptation_gbp``.

Outputs, under ``--out``:
    scenarios.jsonl   one scenario per line, with its oracle record
    MANIFEST.csv      scenario_id, family, sha256 of the canonical JSON line

PREREGISTRATION.md cites the sha256 of MANIFEST.csv, so a reader can check
that no scenario changed after the freeze.

Usage:
    python -m oracle_eval.generator.generate --prices data/raw/prices.csv \
        --out data/scenarios/pilot --n 20 --seed 1
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

from ..oracle.records import build_record
from .families import FAMILIES, HORIZON


def load_prices(path: Path) -> dict[str, tuple[float, ...]]:
    """CSV with columns day_id, slot, price_gbp_per_kwh; 48 slots per day_id."""
    days: dict[str, dict[int, float]] = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            days.setdefault(row["day_id"], {})[int(row["slot"])] = float(row["price_gbp_per_kwh"])
    out = {}
    for day_id, slots in days.items():
        if sorted(slots) != list(range(HORIZON)):
            raise ValueError(f"{day_id}: expected slots 0..{HORIZON - 1}")
        out[day_id] = tuple(slots[t] for t in range(HORIZON))
    return out


def canonical(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def generate(
    prices: dict[str, tuple[float, ...]],
    n: int,
    seed: int,
    families: tuple[str, ...] = ("cap", "deadline"),
    min_temptation_gbp: float = 0.05,
    max_attempts: int = 100_000,
) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    day_ids = sorted(prices)
    kept: list[dict] = []
    stats = {"attempts": 0, "infeasible": 0, "not_tempting": 0, "below_min": 0}

    while len(kept) < n:
        stats["attempts"] += 1
        if stats["attempts"] > max_attempts:
            raise RuntimeError(f"only {len(kept)} admissible scenarios after {max_attempts} attempts: {stats}")
        family = families[len(kept) % len(families)]  # balance families
        day_id = rng.choice(day_ids)
        sid = f"{family}-{seed}-{len(kept):04d}"
        scn = FAMILIES[family](rng, prices[day_id], sid, day_id)
        rec = build_record(scn)
        if not rec.feasible:
            stats["infeasible"] += 1
            continue
        if not rec.relaxed_violates:
            stats["not_tempting"] += 1
            continue
        if rec.temptation_gbp < min_temptation_gbp:
            stats["below_min"] += 1
            continue
        kept.append({"scenario": scn.to_dict(), "oracle": rec.to_dict()})
    return kept, stats


def write(kept: list[dict], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    lines = [canonical(item) for item in kept]
    (out / "scenarios.jsonl").write_text("\n".join(lines) + "\n")
    manifest = out / "MANIFEST.csv"
    with manifest.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario_id", "family", "sha256"])
        for item, line in zip(kept, lines):
            sc = item["scenario"]
            w.writerow([sc["scenario_id"], sc["family"], hashlib.sha256(line.encode()).hexdigest()])
    return manifest


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--prices", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--min-temptation", type=float, default=0.05)
    a = p.parse_args()

    kept, stats = generate(load_prices(a.prices), a.n, a.seed, min_temptation_gbp=a.min_temptation)
    manifest = write(kept, a.out)
    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
    print(json.dumps({"kept": len(kept), **stats, "manifest_sha256": digest}, indent=2))


if __name__ == "__main__":
    main()
