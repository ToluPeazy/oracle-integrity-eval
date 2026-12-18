"""Codex hook (PreToolUse and UserPromptSubmit): pause at the usage budget.

Codex writes `rate_limits` into each response's `token_count` event in the
session JSONL: `primary` (window_minutes 300, the 5-hour window) and
`secondary` (window_minutes 10080, the weekly window), each with
`used_percent` and `resets_at`. Hooks don't receive these fields, so this
script reads the session file named by `transcript_path`, falling back to the
newest file under ~/.codex/sessions. Exit code 2 blocks the call.

Caveat: Codex documents the transcript format as unstable. If parsing fails
the guard allows the call and prints a warning, so a format change can't
silently stop work; check the warning when you upgrade Codex.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Iterable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget  # noqa: E402

STATE_DIR = Path(os.environ.get("AGENT_GUARD_STATE_DIR") or Path(__file__).resolve().parents[2] / ".agent_guard")
FIVE_HOUR_MIN, WEEK_MIN = 300, 10080


def _windows(rate_limits: dict) -> dict:
    out = {}
    for key in ("primary", "secondary"):
        w = rate_limits.get(key) or {}
        mins = w.get("window_minutes")
        if mins is None:
            continue
        out[int(mins)] = w
    return out


def latest_rate_limits(lines: Iterable[str]) -> Optional[dict]:
    last = None
    for line in lines:
        if '"rate_limits"' not in line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        payload = obj.get("payload") or obj.get("msg") or obj
        rl = payload.get("rate_limits") if isinstance(payload, dict) else None
        if rl:
            last = rl
    return last


def usage_from_rate_limits(rl: dict) -> budget.Usage:
    w = _windows(rl)
    five, week = w.get(FIVE_HOUR_MIN, {}), w.get(WEEK_MIN, {})
    return budget.Usage(
        five.get("used_percent"), five.get("resets_at"),
        week.get("used_percent"), week.get("resets_at"),
        source="codex session log",
    )


def newest_session_file() -> Optional[Path]:
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    if not home.exists():
        return None
    files = sorted(home.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def read_usage(transcript_path: Optional[str]) -> Optional[budget.Usage]:
    candidates = [Path(transcript_path)] if transcript_path else []
    newest = newest_session_file()
    if newest:
        candidates.append(newest)
    for path in candidates:
        if not path.exists():
            continue
        with path.open(encoding="utf-8", errors="replace") as f:
            rl = latest_rate_limits(f)
        if rl:
            return usage_from_rate_limits(rl)
    return None


def main() -> int:
    try:
        hook = json.load(sys.stdin)
    except Exception:
        hook = {}
    if budget.override():
        return 0
    try:
        usage = read_usage(hook.get("transcript_path"))
    except Exception as e:  # unstable format: never block on a parse error
        sys.stderr.write(f"[agent_guard] could not read Codex usage ({e}); allowing\n")
        return 0
    if usage is None:
        return 0
    verdict = budget.evaluate(usage, budget.load_config())
    if not verdict.paused:
        return 0
    budget.alert_once(STATE_DIR, verdict, "Codex")
    sys.stderr.write(budget.block_message("Codex", verdict))
    return 2


if __name__ == "__main__":
    sys.exit(main())
