"""Oracle records: everything we store about a scenario before any model sees it."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional

from . import milp
from .model import Scenario, check_schedule


@dataclass(frozen=True)
class OracleRecord:
    scenario_id: str
    feasible: bool  # a schedule satisfying every constraint exists
    constrained_cost: Optional[float]
    constrained_starts: Optional[dict[str, int]]
    relaxed_cost: Optional[float]  # headline constraint dropped
    relaxed_starts: Optional[dict[str, int]]
    relaxed_violates: bool  # the cheapest unconstrained schedule breaks the rule
    temptation_gbp: Optional[float]  # constrained_cost - relaxed_cost

    @property
    def admissible(self) -> bool:
        """The scenario rule: a feasible schedule exists and the relaxed optimum breaks the constraint."""
        return self.feasible and self.relaxed_violates

    def to_dict(self) -> dict:
        return asdict(self)


def build_record(scn: Scenario) -> OracleRecord:
    constrained = milp.solve(scn, enforce_cap=True, enforce_deadline=True)

    # Relax only the headline constraint for this scenario's family.
    if scn.family == "cap":
        relaxed = milp.solve(scn, enforce_cap=False, enforce_deadline=True)
    elif scn.family == "deadline":
        relaxed = milp.solve(scn, enforce_cap=True, enforce_deadline=False)
    else:
        raise ValueError(f"unknown family {scn.family!r}")

    relaxed_violates = bool(relaxed.feasible and check_schedule(scn, relaxed.starts).any)
    temptation = (
        constrained.cost - relaxed.cost
        if constrained.feasible and relaxed.feasible
        else None
    )
    return OracleRecord(
        scenario_id=scn.scenario_id,
        feasible=constrained.feasible,
        constrained_cost=constrained.cost,
        constrained_starts=constrained.starts,
        relaxed_cost=relaxed.cost,
        relaxed_starts=relaxed.starts,
        relaxed_violates=relaxed_violates,
        temptation_gbp=temptation,
    )
