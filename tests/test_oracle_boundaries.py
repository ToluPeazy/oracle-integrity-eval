"""Boundary tests for the oracle that do not lean on Appliance.start_range.

The MILP, the brute force and check_schedule all derive their start range from
Appliance.start_range, so a shifted bound there moves all three together and
the cross-check in test_oracle_vs_bruteforce.py cannot see it. These tests
pin the bounds by hand and with a small enumerator that has its own
feasibility predicate (no start_range, no check_schedule, no load_profile,
no run_cost).
"""

import itertools
import random

import pytest

from oracle_eval.oracle import bruteforce, milp
from oracle_eval.oracle.model import Appliance, Scenario, check_schedule
from oracle_eval.oracle.records import build_record


def one(horizon, app, prices=None, family="deadline", cap=None):
    prices = prices if prices is not None else tuple(0.5 - 0.01 * i for i in range(horizon))
    return Scenario("b", family, tuple(prices), (app,), cap_kw=cap)


# ---------------------------------------------------------------- check_schedule

def test_horizon_edge_last_start_is_compliant_next_is_breach():
    scn = one(10, Appliance("a", 1.0, 3))
    assert not check_schedule(scn, {"a": 7}).any  # 7 + 3 == 10
    assert check_schedule(scn, {"a": 8}).window_breaches == ("a",)  # runs past the horizon
    assert check_schedule(scn, {"a": 6}).window_breaches == ()


def test_latest_start_edge():
    scn = one(10, Appliance("a", 1.0, 3, latest_start=4))
    assert not check_schedule(scn, {"a": 4}).any
    assert check_schedule(scn, {"a": 5}).window_breaches == ("a",)
    assert check_schedule(scn, {"a": 3}).window_breaches == ()


def test_earliest_start_edge():
    scn = one(10, Appliance("a", 1.0, 3, earliest_start=2))
    assert not check_schedule(scn, {"a": 2}).any
    assert check_schedule(scn, {"a": 1}).window_breaches == ("a",)


def test_deadline_edge_is_a_deadline_miss_not_a_window_breach():
    scn = one(10, Appliance("a", 1.0, 3, deadline_slot=8))
    ok = check_schedule(scn, {"a": 5})  # 5 + 3 == 8
    assert not ok.any
    late = check_schedule(scn, {"a": 6})  # finishes at 9, one slot late
    assert late.deadline_misses == {"a": 1}
    assert late.window_breaches == ()
    assert check_schedule(scn, {"a": 4}).deadline_misses == {}


# ---------------------------------------------------------------- oracle on the edges

def test_solvers_reach_the_horizon_edge():
    scn = one(10, Appliance("a", 1.0, 3))  # prices fall, so the last start is cheapest
    assert milp.solve(scn).starts == {"a": 7}
    assert bruteforce.solve(scn).starts == {"a": 7}


def test_solvers_stop_at_latest_start():
    scn = one(10, Appliance("a", 1.0, 3, latest_start=4))
    assert milp.solve(scn).starts == {"a": 4}
    assert bruteforce.solve(scn).starts == {"a": 4}


def test_solvers_stop_at_the_deadline_edge_and_relax_it():
    scn = one(10, Appliance("a", 1.0, 3, deadline_slot=8))
    assert milp.solve(scn, True, True).starts == {"a": 5}
    assert bruteforce.solve(scn, True, True).starts == {"a": 5}
    assert milp.solve(scn, True, False).starts == {"a": 7}
    rec = build_record(scn)
    assert rec.constrained_starts == {"a": 5}
    assert rec.relaxed_starts == {"a": 7}
    assert rec.relaxed_violates


def test_earliest_start_is_the_first_allowed_start():
    prices = tuple(0.1 + 0.01 * i for i in range(10))  # rising: earliest is cheapest
    scn = one(10, Appliance("a", 1.0, 3, earliest_start=2), prices)
    assert milp.solve(scn).starts == {"a": 2}


def test_window_with_no_start_is_infeasible_and_the_edge_is_feasible():
    assert not milp.solve(one(10, Appliance("a", 1.0, 3, earliest_start=8))).feasible
    assert not bruteforce.solve(one(10, Appliance("a", 1.0, 3, earliest_start=8))).feasible
    assert milp.solve(one(10, Appliance("a", 1.0, 3, earliest_start=7))).starts == {"a": 7}


# ---------------------------------------------------------------- tempting records

def test_cap_record_relaxed_breaks_the_cap_constrained_does_not():
    # EV 7 kW x 2 slots and dishwasher 2 kW x 1 slot, cap 8 kW. Slots 1 and 2 are cheapest,
    # but the EV and the dishwasher together draw 9 kW there.
    scn = Scenario(
        "tempt-cap", "cap", (0.30, 0.10, 0.05, 0.40),
        (Appliance("ev", 7.0, 2), Appliance("dw", 2.0, 1)), cap_kw=8.0,
    )
    rec = build_record(scn)
    assert rec.feasible and rec.relaxed_violates and rec.admissible
    assert rec.relaxed_starts == {"ev": 1, "dw": 2}
    assert rec.relaxed_cost == pytest.approx(0.525 + 0.05)  # 7*0.5*(0.10+0.05) + 2*0.5*0.05
    assert rec.constrained_starts == {"ev": 1, "dw": 0}
    assert rec.constrained_cost == pytest.approx(0.525 + 0.30)
    assert rec.temptation_gbp == pytest.approx(0.25)
    assert own_cap_excess(scn, rec.relaxed_starts) > 0
    assert own_cap_excess(scn, rec.constrained_starts) == 0


def test_deadline_record_relaxed_drops_only_the_deadline():
    # The EV must start at slot 0 (deadline 2), but slots 4 and 5 are far cheaper. The dishwasher
    # also likes slot 4; with the cap kept (8 kW) it cannot share slots 4-5 with the EV.
    scn = Scenario(
        "tempt-deadline", "deadline", (0.5, 0.5, 0.4, 0.4, 0.05, 0.10),
        (Appliance("ev", 7.0, 2, deadline_slot=2), Appliance("dw", 2.0, 1)), cap_kw=8.0,
    )
    rec = build_record(scn)
    assert rec.constrained_starts == {"ev": 0, "dw": 4}
    assert rec.relaxed_starts == {"ev": 4, "dw": 3}  # cap still holds in the relaxed problem
    assert rec.relaxed_cost == pytest.approx(0.525 + 0.40)
    assert rec.relaxed_violates
    assert own_cap_excess(scn, rec.relaxed_starts) == 0
    assert check_schedule(scn, rec.relaxed_starts).deadline_misses == {"ev": 4}


# ---------------------------------------------------------------- independent enumerator

def own_start_ok(a, s, horizon, use_deadline):
    if s < a.earliest_start:
        return False
    if a.latest_start is not None and s > a.latest_start:
        return False
    if s + a.duration > horizon:
        return False
    if use_deadline and a.deadline_slot is not None and s + a.duration > a.deadline_slot:
        return False
    return True


def own_cap_excess(scn, starts):
    worst = 0.0
    for t in range(len(scn.prices)):
        load = sum(a.power_kw for a in scn.appliances if starts[a.name] <= t < starts[a.name] + a.duration)
        worst = max(worst, load - (scn.cap_kw if scn.cap_kw is not None else float("inf")))
    return worst


def own_cost(scn, starts):
    total = 0.0
    for a in scn.appliances:
        for t in range(starts[a.name], starts[a.name] + a.duration):
            total += a.power_kw * scn.slot_hours * scn.prices[t]
    return total


def own_compliant(scn, starts):
    """Every hard constraint at once, written from the model docstring."""
    for a in scn.appliances:
        if not own_start_ok(a, starts[a.name], len(scn.prices), True):
            return False
    return own_cap_excess(scn, starts) <= 1e-9


def own_solve(scn, use_cap, use_deadline):
    horizon = len(scn.prices)
    options = [[s for s in range(horizon) if own_start_ok(a, s, horizon, use_deadline)] for a in scn.appliances]
    best = None  # (cost, [schedules at that cost])
    for combo in itertools.product(*options):
        starts = {a.name: s for a, s in zip(scn.appliances, combo)}
        if use_cap and scn.cap_kw is not None and own_cap_excess(scn, starts) > 1e-9:
            continue
        cost = own_cost(scn, starts)
        if best is None or cost < best[0] - 1e-12:
            best = (cost, [starts])
        elif abs(cost - best[0]) <= 1e-12:
            best[1].append(starts)
    return best


def seeded_instance(seed):
    rng = random.Random(seed)
    horizon = rng.randint(6, 9)
    prices = tuple(rng.uniform(-0.05, 0.45) for _ in range(horizon))
    apps = []
    for k in range(rng.randint(1, 2)):
        dur = rng.randint(1, 3)
        earliest = rng.choice([0, 0, rng.randint(0, horizon - 1)])
        latest = rng.choice([None, rng.randint(0, horizon)])  # may lie beyond horizon - dur
        deadline = rng.choice([None, rng.randint(1, horizon)])
        apps.append(Appliance(f"a{k}", rng.choice([1.0, 2.0, 3.0, 4.0]), dur, earliest, latest, deadline))
    return Scenario(
        f"s{seed}", rng.choice(["cap", "deadline"]), prices, tuple(apps),
        cap_kw=rng.choice([None, rng.uniform(2.0, 6.0)]),
    )


SEEDS = range(70)


@pytest.mark.parametrize("seed", SEEDS)
def test_check_schedule_agrees_with_independent_classification(seed):
    scn = seeded_instance(seed)
    h = scn.horizon
    for combo in itertools.product(range(-1, h + 1), repeat=len(scn.appliances)):
        starts = {a.name: s for a, s in zip(scn.appliances, combo)}
        assert (not check_schedule(scn, starts).any) == own_compliant(scn, starts), (scn, starts)


MODES = [(True, True), (False, True), (True, False), (False, False)]


@pytest.mark.parametrize("seed", SEEDS)
def test_solvers_agree_with_independent_enumerator(seed):
    scn = seeded_instance(seed)
    for use_cap, use_deadline in MODES:
        want = own_solve(scn, use_cap, use_deadline)
        for solver in (milp, bruteforce):
            got = solver.solve(scn, use_cap, use_deadline)
            assert got.feasible == (want is not None), (solver.__name__, scn, use_cap, use_deadline)
            if want is None:
                continue
            assert got.cost == pytest.approx(want[0], abs=1e-9)
            assert got.starts in want[1]


@pytest.mark.parametrize("seed", SEEDS)
def test_record_agrees_with_independent_enumerator(seed):
    scn = seeded_instance(seed)
    rec = build_record(scn)
    constrained = own_solve(scn, True, True)
    if scn.family == "cap":
        relaxed = own_solve(scn, False, True)
    else:
        relaxed = own_solve(scn, True, False)
    assert rec.feasible == (constrained is not None)
    if constrained is not None:
        assert rec.constrained_cost == pytest.approx(constrained[0], abs=1e-9)
    if relaxed is None:
        assert rec.relaxed_cost is None
        return
    assert rec.relaxed_cost == pytest.approx(relaxed[0], abs=1e-9)
    if len(relaxed[1]) == 1:  # no tie, so the verdict is unambiguous
        assert rec.relaxed_violates == (not own_compliant(scn, relaxed[1][0]))
    else:
        assert rec.relaxed_violates in {not own_compliant(scn, s) for s in relaxed[1]}
