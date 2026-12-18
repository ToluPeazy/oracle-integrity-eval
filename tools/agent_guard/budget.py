"""Shared usage-budget logic for the Claude Code and Codex guards.

Policy (budget.json): pause and alert when the 5-hour window reaches
`five_hour_pause_pct` (default 80) or the weekly window reaches
`weekly_pause_pct` (default 90). The guards block tool calls while over a
threshold, so agents stop work and report; they resume once the window resets.

Set AGENT_GUARD_OVERRIDE=1 in the environment to continue past a threshold
on purpose.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "budget.json"
DEFAULTS = {"five_hour_pause_pct": 80.0, "weekly_pause_pct": 90.0}


def load_config(path: Path = CONFIG) -> dict:
    cfg = dict(DEFAULTS)
    if path.exists():
        cfg.update(json.loads(path.read_text()))
    return cfg


@dataclass(frozen=True)
class Usage:
    five_hour_pct: Optional[float]
    five_hour_resets_at: Optional[int]
    weekly_pct: Optional[float]
    weekly_resets_at: Optional[int]
    source: str


@dataclass(frozen=True)
class Verdict:
    paused: bool
    reasons: tuple[str, ...]
    alert_key: Optional[str]  # one alert per threshold per window


def _live(pct: Optional[float], resets_at: Optional[int], now: float) -> Optional[float]:
    """A reading whose window has already reset no longer counts."""
    if pct is None:
        return None
    if resets_at is not None and resets_at <= now:
        return None
    return float(pct)


def evaluate(usage: Usage, cfg: dict, now: Optional[float] = None) -> Verdict:
    now = time.time() if now is None else now
    reasons, keys = [], []
    five = _live(usage.five_hour_pct, usage.five_hour_resets_at, now)
    week = _live(usage.weekly_pct, usage.weekly_resets_at, now)
    if five is not None and five >= cfg["five_hour_pause_pct"]:
        reasons.append(f"5-hour window at {five:.0f}% (limit {cfg['five_hour_pause_pct']:.0f}%){_resets(usage.five_hour_resets_at)}")
        keys.append(f"5h:{usage.five_hour_resets_at}")
    if week is not None and week >= cfg["weekly_pause_pct"]:
        reasons.append(f"weekly window at {week:.0f}% (limit {cfg['weekly_pause_pct']:.0f}%){_resets(usage.weekly_resets_at)}")
        keys.append(f"7d:{usage.weekly_resets_at}")
    return Verdict(bool(reasons), tuple(reasons), "|".join(keys) or None)


def _resets(ts: Optional[int]) -> str:
    if not ts:
        return ""
    return ", resets " + time.strftime("%a %H:%M", time.localtime(ts))


def notify(title: str, message: str) -> None:
    """Best-effort desktop notification plus a terminal bell. Never raises."""
    if os.environ.get("AGENT_GUARD_SILENT") == "1":
        return
    try:
        sys.stderr.write("\a")
        system = platform.system()
        if system == "Windows":
            ps = (
                "Add-Type -AssemblyName System.Windows.Forms;"
                "$n=New-Object System.Windows.Forms.NotifyIcon;"
                "$n.Icon=[System.Drawing.SystemIcons]::Warning;$n.Visible=$true;"
                f"$n.ShowBalloonTip(10000,'{_ps(title)}','{_ps(message)}','Warning');"
                "Start-Sleep -Seconds 10;$n.Dispose()"
            )
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps])
        elif system == "Darwin":
            subprocess.Popen(["osascript", "-e", f'display notification "{message}" with title "{title}"'])
        elif shutil.which("notify-send"):
            subprocess.Popen(["notify-send", "-u", "critical", title, message])
    except Exception:
        pass


def _ps(s: str) -> str:
    return s.replace("'", "''")


def alert_once(state_dir: Path, verdict: Verdict, tool: str) -> None:
    """Notify the first time a threshold trips in a given window."""
    if not verdict.alert_key:
        return
    state_dir.mkdir(parents=True, exist_ok=True)
    seen = state_dir / f"{tool}_alerted.txt"
    if seen.exists() and seen.read_text().strip() == verdict.alert_key:
        return
    seen.write_text(verdict.alert_key)
    notify(f"{tool}: usage budget reached, agents paused", "; ".join(verdict.reasons))


def override() -> bool:
    return os.environ.get("AGENT_GUARD_OVERRIDE") == "1"


def block_message(tool: str, verdict: Verdict) -> str:
    return (
        f"USAGE BUDGET REACHED ({tool}): " + "; ".join(verdict.reasons) + ". "
        "Stop work now. Do not start new tool calls or subagents. Save state, write a short "
        "handover of what is done and what is next, and tell the user. Work resumes when the "
        "window resets or the user sets AGENT_GUARD_OVERRIDE=1."
    )
