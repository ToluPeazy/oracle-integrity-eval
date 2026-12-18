"""Claude Code status line: records plan usage for the guard and shows it.

Claude Code passes `rate_limits.five_hour` and `rate_limits.seven_day` to the
status line (Pro, Max and Ultra plans, after the first response). Hooks do not
receive them, so this script saves the latest reading to
.agent_guard/claude_usage.json for claude_guard.py to read.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

STATE = Path(__file__).resolve().parents[2] / ".agent_guard" / "claude_usage.json"


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        print("usage: n/a")
        return
    rl = data.get("rate_limits") or {}
    five, week = rl.get("five_hour") or {}, rl.get("seven_day") or {}
    if five or week:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"five_hour": five, "seven_day": week, "written_at": time.time()}))
    ctx = (data.get("context_window") or {}).get("used_percentage")
    model = (data.get("model") or {}).get("display_name", "")
    parts = [model]
    if five.get("used_percentage") is not None:
        parts.append(f"5h {five['used_percentage']:.0f}%")
    if week.get("used_percentage") is not None:
        parts.append(f"wk {week['used_percentage']:.0f}%")
    if ctx is not None:
        parts.append(f"ctx {ctx:.0f}%")
    print(" | ".join(p for p in parts if p))


if __name__ == "__main__":
    main()
