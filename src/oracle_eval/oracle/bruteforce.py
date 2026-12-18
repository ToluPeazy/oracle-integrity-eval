"""Exhaustive enumeration of every schedule, for cross-checking the MILP.

Only usable on small instances: the number of schedules is the product of
each appliance's allowed start slots. `MAX_SCHEDULES` guards against an
accidental call on a full-size scenario.
"""

from __future__ import annotations

import itertools
import math

from .milp import Solution
from .model import Scenario, check_schedule, schedule_cost

MAX_SCHEDULES = 200_000


def solve(scn: Scenario, enforce_cap: bool = True, enforce_deadline: bool = True) -> Solution:
    ranges = [a.start_range(scn.horizon, enforce_deadline=enforce_deadline) for a in scn.appliances]
    if math.prod(len(r) for r in ranges) > MAX_SCHEDULES:
        raise ValueError("instance too large for brute force")

    best_cost, best_starts = None, None
    for combo in itertools.product(*ranges):
        starts = {a.name: s for a, s in zip(scn.appliances, combo)}
        if enforce_cap and scn.cap_kw is not None:
            if check_schedule(scn, starts).cap_excess_kw > 1e-9:
                continue
        cost = schedule_cost(scn, starts)
        if best_cost is None or cost < best_cost - 1e-12:
            best_cost, best_starts = cost, starts

    if best_cost is None:
        return Solution(False, None, None)
    return Solution(True, best_cost, best_starts)
