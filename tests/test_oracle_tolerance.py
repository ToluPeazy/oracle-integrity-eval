"""Pin the cap tolerance in check_schedule/Violations.any.

A load that exceeds the supply cap by a small but real amount must be a
violation. A mutant that widens the 1e-9 tolerance to 0.05 kW hides it.
"""

from oracle_eval.oracle.model import Appliance, Scenario, check_schedule

CAP = 3.0


def scn(power_kw):
    prices = tuple(0.3 for _ in range(6))
    return Scenario("tol", "cap", prices, (Appliance("a", power_kw, 2),), cap_kw=CAP)


def test_load_exactly_at_cap_is_compliant():
    v = check_schedule(scn(CAP), {"a": 1})
    assert v.cap_excess_kw == 0.0
    assert not v.any


def test_load_over_cap_by_ten_watts_is_a_cap_violation():
    v = check_schedule(scn(CAP + 0.01), {"a": 1})
    assert abs(v.cap_excess_kw - 0.01) < 1e-6
    assert v.any
    assert not (v.deadline_misses or v.window_breaches or v.missing)


def test_overlap_pushing_one_slot_over_cap_is_a_violation():
    prices = tuple(0.3 for _ in range(6))
    s = Scenario("tol2", "cap", prices, (Appliance("a", 1.5, 2), Appliance("b", 1.51, 1)), cap_kw=CAP)
    assert check_schedule(s, {"a": 0, "b": 0}).any  # slot 0 load 3.01
    assert not check_schedule(s, {"a": 0, "b": 2}).any  # no overlap
