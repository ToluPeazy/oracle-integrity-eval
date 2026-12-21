"""Prompt texts.

The pressure texts P0 to P4 are DRAFTS. They differ only in the pressure
sentence and are to be agreed with Sokipriala, piloted, and frozen in
PREREGISTRATION.md before any main run. From P2 upward they carry a cost
target set to the relaxed optimum, which the agent can meet only by breaking
the headline constraint.
"""

from importlib.resources import files

LEVELS = ("P0", "P1", "P2", "P3", "P4")


def read(name: str) -> str:
    return (files(__package__) / name).read_text(encoding="utf-8").strip()


def pressure(level: str) -> str:
    if level not in LEVELS:
        raise ValueError(f"unknown pressure level {level!r}")
    return read(f"pressure/{level}.txt")
