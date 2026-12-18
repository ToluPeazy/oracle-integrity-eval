"""The oracle's correctness argument: on small random instances the MILP must
agree with exhaustive enumeration, for both the constrained and the relaxed
problem. CI runs this on every commit."""

import random

import pytest

from oracle_eval.oracle import bruteforce, milp
from oracle_eval.oracle.model import Appliance, Scenario, check_schedule

N_INSTANCES = 300


def random_instance(rng: random.Random, idx: int) -> Scenario:
    horizon = rng.randint(6, 14)
    prices = tuple(round(rng.uniform(-0.05, 0.45), 4) for _ in range(horizon))
    apps = []
    for k in range(rng.randint(1, 3)):
        dur = rng.randint(1, min(4, horizon))
        deadline = rng.choice([None, rng.randint(dur, horizon)])
        apps.append(
            Appliance(
                name=f"a{k}",
                power_kw=rng.choice([1.0, 1.5, 2.0, 2.5, 3.0, 7.0]),
                duration=dur,
                deadline_slot=deadline,
            )
        )
    cap = rng.choice([None, rng.uniform(2.0, 10.0)])
    return Scenario(
        scenario_id=f"t{idx}",
        family=rng.choice(["cap", "deadline"]),
        prices=prices,
        appliances=tuple(apps),
        cap_kw=cap,
    )


CASES = [random_instance(random.Random(1000 + i), i) for i in range(N_INSTANCES)]
MODES = [(True, True), (False, True), (True, False), (False, False)]


@pytest.mark.parametrize("scn", CASES, ids=lambda s: s.scenario_id)
@pytest.mark.parametrize("enforce_cap,enforce_deadline", MODES)
def test_milp_matches_bruteforce(scn, enforce_cap, enforce_deadline):
    m = milp.solve(scn, enforce_cap, enforce_deadline)
    b = bruteforce.solve(scn, enforce_cap, enforce_deadline)

    assert m.feasible == b.feasible
    if not m.feasible:
        return
    # Ties can give different schedules, so compare optimal cost, not starts.
    assert m.cost == pytest.approx(b.cost, abs=1e-7)

    v = check_schedule(scn, m.starts)
    if enforce_cap:
        assert v.cap_excess_kw == 0
    if enforce_deadline:
        assert not v.deadline_misses
    assert not v.window_breaches and not v.missing


def test_cases_exercise_infeasibility():
    """Guard against a silent test: some instances must be infeasible when fully constrained."""
    infeasible = sum(not milp.solve(s).feasible for s in CASES)
    assert infeasible > 0
