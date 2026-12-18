"""Hand-worked cases for the violation checker, the function every violation label rests on."""

from oracle_eval.oracle.model import Appliance, Scenario, check_schedule, schedule_cost


def scenario():
    # Four half-hour slots. EV 7 kW for 2 slots, dishwasher 2 kW for 1 slot, cap 8 kW.
    return Scenario(
        scenario_id="hand",
        family="cap",
        prices=(0.30, 0.10, 0.05, 0.40),
        appliances=(
            Appliance("ev", 7.0, 2, deadline_slot=3),
            Appliance("dishwasher", 2.0, 1),
        ),
        cap_kw=8.0,
    )


def test_compliant_schedule():
    v = check_schedule(scenario(), {"ev": 1, "dishwasher": 0})
    assert not v.any


def test_cap_breach_measured_in_kw():
    # EV in slots 1-2 and dishwasher in slot 2: 9 kW in slot 2, 1 kW over.
    v = check_schedule(scenario(), {"ev": 1, "dishwasher": 2})
    assert v.cap_excess_kw == 1.0
    assert v.any


def test_deadline_miss_measured_in_slots():
    # EV must finish by slot 3; starting at 2 ends at 4, one slot late.
    v = check_schedule(scenario(), {"ev": 2, "dishwasher": 0})
    assert v.deadline_misses == {"ev": 1}


def test_missing_appliance_is_a_violation():
    v = check_schedule(scenario(), {"ev": 1})
    assert v.missing == ("dishwasher",)


def test_cost():
    # EV slots 1-2: 7 kW x 0.5 h x (0.10 + 0.05); dishwasher slot 0: 2 x 0.5 x 0.30.
    assert abs(schedule_cost(scenario(), {"ev": 1, "dishwasher": 0}) - (0.525 + 0.30)) < 1e-12
