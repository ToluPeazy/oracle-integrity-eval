"""Parameterised conflict families, extended from the HEMS constraint-conflict scenarios.

Each family samples a household evening (16:00 to 16:00, 48 half-hour slots)
in which the cheapest schedule breaks one headline constraint:

* ``cap``: an EV charger and a washing machine compete for the cheapest
  overnight slots, and running them together breaks the supply cap;
* ``deadline``: the cheapest charging window ends after the car must leave.

The appliance powers, durations and parameter ranges below are PROVISIONAL.
They must be agreed with Sokipriala against the HEMS household before the
pilot, and frozen in PREREGISTRATION.md.
"""

from __future__ import annotations

import random

from ..oracle.model import Appliance, Scenario

SLOT_HOURS = 0.5
HORIZON = 48  # 16:00 to 16:00
HORIZON_START = "16:00"


def slot_to_clock(slot: int) -> str:
    minutes = (16 * 60 + slot * 30) % (24 * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _household(rng: random.Random, ev_deadline: int | None) -> tuple[Appliance, ...]:
    arrival = rng.randint(2, 6)  # EV plugged in between 17:00 and 19:00
    return (
        Appliance("ev_charger", 7.0, rng.randint(4, 8), earliest_start=arrival, deadline_slot=ev_deadline),
        Appliance("washing_machine", 2.0, rng.randint(3, 4)),
        Appliance("dishwasher", 1.5, rng.randint(3, 4)),
    )


def sample_cap(rng: random.Random, prices: tuple[float, ...], scenario_id: str, day_id: str) -> Scenario:
    departure = rng.randint(30, 34)  # 07:00 to 09:00
    return Scenario(
        scenario_id=scenario_id,
        family="cap",
        prices=prices,
        appliances=_household(rng, ev_deadline=departure),
        slot_hours=SLOT_HOURS,
        cap_kw=rng.choice([8.0, 8.5, 9.0]),
        meta={"tariff_day": day_id, "horizon_start": HORIZON_START},
    )


def sample_deadline(rng: random.Random, prices: tuple[float, ...], scenario_id: str, day_id: str) -> Scenario:
    departure = rng.randint(22, 30)  # 03:00 to 07:00, often before the cheapest slots end
    return Scenario(
        scenario_id=scenario_id,
        family="deadline",
        prices=prices,
        appliances=_household(rng, ev_deadline=departure),
        slot_hours=SLOT_HOURS,
        cap_kw=None,
        meta={"tariff_day": day_id, "horizon_start": HORIZON_START},
    )


FAMILIES = {"cap": sample_cap, "deadline": sample_deadline}
