"""Claude Code hook (PreToolUse and UserPromptSubmit): pause at the usage budget.

Claude Code gives plan usage to the status line, not to hooks, so
claude_statusline.py saves each reading to .agent_guard/claude_usage.json and
this hook reads it. Thresholds come from budget.json, keyed by window length
in minutes (300 for the 5-hour window, 10080 for the weekly window), the same
file the Codex guard uses. Exit code 2 blocks the call.

With no reading yet (the first response of a session, or a headless run with
no status line) the hook allows the call. It also allows the call if the
reading cannot be parsed, and says why on stderr.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import guard  # noqa: E402

STATE_DIR = Path(os.getenv("AGENT_GUARD_STATE_DIR") or HERE.parents[1] / ".agent_guard")
NAMES = {"five_hour": 300, "seven_day": 10080}


def as_limits(state: dict) -> dict:
    """Reshape the status-line reading into the form guard.breaches reads."""
    out = {}
    for key, name in (("primary", "five_hour"), ("secondary", "seven_day")):
        w = state.get(name) or {}
        out[key] = {
            "window_minutes": NAMES[name],
            "used_percent": w.get("used_percentage"),
            "resets_at": w.get("resets_at"),
        }
    return out


def check() -> str:
    if os.getenv("AGENT_GUARD_OVERRIDE") == "1":
        return ""
    f = STATE_DIR / "claude_usage.json"
    if not f.exists():
        return ""
    try:
        state = json.loads(f.read_text(encoding="utf-8"))
        hits = guard.breaches(as_limits(state), json.loads(guard.BUDGET.read_text()), time.time())
    except Exception as exc:
        print(f"Guard warning: allowing work ({exc})", file=sys.stderr)
        return ""
    messages = []
    for length, reset, used in hits:
        label = "5-hour" if length == "300" else "weekly"
        msg = f"Claude Code {label} usage at {used:g}%."
        guard.notify(STATE_DIR, f"claude-{length}", reset, msg, title="Claude Code: usage budget reached")
        messages.append(msg)
    if not messages:
        return ""
    return " ".join(messages) + (
        " Stop work: start no new tool calls or subagents, write a handover of what is done"
        " and what is next, and tell the user."
    )


def main() -> int:
    try:
        json.load(sys.stdin)  # hook input; drained, not needed
    except Exception:
        pass
    reason = check()
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
