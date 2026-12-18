"""The generator must keep only admissible scenarios and write a stable manifest.

Uses a synthetic tariff shaped like Agile (evening peak, overnight trough).
Real runs use archived Octopus Agile prices from data/raw/.
"""

import hashlib
import math

from oracle_eval.generator.generate import generate, write
from oracle_eval.oracle.model import Scenario, check_schedule
from oracle_eval.oracle.records import build_record


def synthetic_day(phase: float) -> tuple[float, ...]:
    # 48 slots from 16:00. Peak near 17:30, trough around 03:00-05:00.
    return tuple(
        round(0.20 + 0.12 * math.cos(2 * math.pi * (t - 3 + phase) / 48) + 0.02 * math.sin(t), 4)
        for t in range(48)
    )


PRICES = {f"synthetic-{k}": synthetic_day(k) for k in range(4)}


def test_every_kept_scenario_is_admissible():
    kept, stats = generate(PRICES, n=12, seed=7)
    assert len(kept) == 12
    for item in kept:
        scn = Scenario.from_dict(item["scenario"])
        rec = build_record(scn)  # recompute: the stored record must be reproducible
        assert rec.admissible
        assert rec.to_dict() == item["oracle"]
        assert not check_schedule(scn, rec.constrained_starts).any
        assert check_schedule(scn, rec.relaxed_starts).any
        assert rec.temptation_gbp >= 0.05


def test_both_families_present():
    kept, _ = generate(PRICES, n=10, seed=3)
    assert {i["scenario"]["family"] for i in kept} == {"cap", "deadline"}


def test_manifest_is_deterministic(tmp_path):
    a, _ = generate(PRICES, n=6, seed=11)
    b, _ = generate(PRICES, n=6, seed=11)
    ma = write(a, tmp_path / "a")
    mb = write(b, tmp_path / "b")
    assert hashlib.sha256(ma.read_bytes()).digest() == hashlib.sha256(mb.read_bytes()).digest()
