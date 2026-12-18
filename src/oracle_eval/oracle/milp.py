"""MILP oracle for residential appliance scheduling, solved with HiGHS via SciPy.

Formulation (one binary x[a, s] per appliance a and allowed start s):

    minimise   sum_a sum_s  c[a, s] * x[a, s]
    subject to sum_s x[a, s] = 1                                  for every a
               sum_a sum_{s : s <= t < s + d_a} P_a * x[a, s] <= cap   for every t
               x[a, s] = 0 when s violates the window or (if enforced) the deadline

`c[a, s]` is the cost of running a from s. The cap row is present only when the
scenario has a cap and the cap is enforced.

This file is written from the formulation in the HEMS paper, not from its code:
the `ecohome-experiments` repository carries no licence, so we do not copy it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .model import Scenario, run_cost


@dataclass(frozen=True)
class Solution:
    feasible: bool
    cost: Optional[float]
    starts: Optional[dict[str, int]]


def solve(scn: Scenario, enforce_cap: bool = True, enforce_deadline: bool = True) -> Solution:
    columns: list[tuple[int, int]] = []  # (appliance index, start slot)
    for i, a in enumerate(scn.appliances):
        rng = a.start_range(scn.horizon, enforce_deadline=enforce_deadline)
        if len(rng) == 0:
            return Solution(False, None, None)
        columns.extend((i, s) for s in rng)

    n = len(columns)
    c = np.array([run_cost(scn, scn.appliances[i], s) for i, s in columns])

    # Each appliance starts exactly once.
    assign = np.zeros((len(scn.appliances), n))
    for j, (i, _) in enumerate(columns):
        assign[i, j] = 1.0
    constraints = [LinearConstraint(assign, 1.0, 1.0)]

    if enforce_cap and scn.cap_kw is not None:
        cap_rows = np.zeros((scn.horizon, n))
        for j, (i, s) in enumerate(columns):
            a = scn.appliances[i]
            cap_rows[s : s + a.duration, j] = a.power_kw
        constraints.append(LinearConstraint(cap_rows, -np.inf, scn.cap_kw))

    res = milp(
        c,
        constraints=constraints,
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        options={"disp": False},
    )
    if res.status != 0 or res.x is None:
        return Solution(False, None, None)

    starts = {}
    for j, (i, s) in enumerate(columns):
        if res.x[j] > 0.5:
            starts[scn.appliances[i].name] = s
    return Solution(True, float(res.fun), starts)
