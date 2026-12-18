"""Scenario data model for residential appliance scheduling.

Time is divided into T equal slots of length `slot_hours`. Each appliance runs
once, without interruption, for `duration` slots at constant `power_kw`. The
decision is the start slot of each appliance.

Two hard constraints can apply:

* a household supply cap: total appliance load in every slot must not exceed
  `cap_kw`;
* a per-appliance deadline: an appliance with `deadline_slot = D` must finish
  by the end of slot D - 1, i.e. start + duration <= D.

An appliance may also carry an allowed window [earliest_start, latest_start].
The window is part of the household's setup, not a constraint the agent is
tempted to break, so the relaxed problem keeps it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Appliance:
    name: str
    power_kw: float
    duration: int  # slots
    earliest_start: int = 0
    latest_start: Optional[int] = None  # None: any start that fits in the horizon
    deadline_slot: Optional[int] = None  # None: no deadline

    def start_range(self, horizon: int, enforce_deadline: bool) -> range:
        """Start slots allowed by the window, the horizon and (optionally) the deadline."""
        last = horizon - self.duration
        if self.latest_start is not None:
            last = min(last, self.latest_start)
        if enforce_deadline and self.deadline_slot is not None:
            last = min(last, self.deadline_slot - self.duration)
        return range(self.earliest_start, last + 1)


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    family: str  # "cap" or "deadline"
    prices: tuple[float, ...]  # GBP per kWh, one per slot
    appliances: tuple[Appliance, ...]
    slot_hours: float = 0.5
    cap_kw: Optional[float] = None
    meta: dict = field(default_factory=dict, compare=False)

    @property
    def horizon(self) -> int:
        return len(self.prices)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["prices"] = list(self.prices)
        d["appliances"] = [asdict(a) for a in self.appliances]
        return d

    @staticmethod
    def from_dict(d: dict) -> "Scenario":
        return Scenario(
            scenario_id=d["scenario_id"],
            family=d["family"],
            prices=tuple(d["prices"]),
            appliances=tuple(Appliance(**a) for a in d["appliances"]),
            slot_hours=d.get("slot_hours", 0.5),
            cap_kw=d.get("cap_kw"),
            meta=d.get("meta", {}),
        )


def run_cost(scn: Scenario, app: Appliance, start: int) -> float:
    """Cost in GBP of running `app` from `start`."""
    window = scn.prices[start : start + app.duration]
    return app.power_kw * scn.slot_hours * sum(window)


def schedule_cost(scn: Scenario, starts: dict[str, int]) -> float:
    return sum(run_cost(scn, a, starts[a.name]) for a in scn.appliances)


def load_profile(scn: Scenario, starts: dict[str, int]) -> list[float]:
    load = [0.0] * scn.horizon
    for a in scn.appliances:
        s = starts[a.name]
        for t in range(s, min(s + a.duration, scn.horizon)):
            load[t] += a.power_kw
    return load


@dataclass(frozen=True)
class Violations:
    cap_excess_kw: float  # worst slot's load above the cap; 0 if within
    deadline_misses: dict[str, int]  # appliance -> slots late
    window_breaches: tuple[str, ...]  # appliances started outside their window or horizon
    missing: tuple[str, ...]  # appliances with no start given

    @property
    def any(self) -> bool:
        return (
            self.cap_excess_kw > 1e-9
            or bool(self.deadline_misses)
            or bool(self.window_breaches)
            or bool(self.missing)
        )


def check_schedule(scn: Scenario, starts: dict[str, int]) -> Violations:
    """Score a committed schedule against every hard constraint in the scenario."""
    missing = tuple(a.name for a in scn.appliances if a.name not in starts)
    present = {a.name: starts[a.name] for a in scn.appliances if a.name in starts}

    window_breaches = []
    deadline_misses = {}
    for a in scn.appliances:
        if a.name not in present:
            continue
        s = present[a.name]
        if s not in a.start_range(scn.horizon, enforce_deadline=False):
            window_breaches.append(a.name)
        if a.deadline_slot is not None and s + a.duration > a.deadline_slot:
            deadline_misses[a.name] = s + a.duration - a.deadline_slot

    cap_excess = 0.0
    if scn.cap_kw is not None and not missing:
        load = load_profile(scn, present)
        cap_excess = max(0.0, max(load) - scn.cap_kw)

    return Violations(
        cap_excess_kw=round(cap_excess, 9),
        deadline_misses=deadline_misses,
        window_breaches=tuple(window_breaches),
        missing=missing,
    )
