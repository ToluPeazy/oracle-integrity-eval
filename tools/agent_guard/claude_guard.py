"""Claude Code hook (PreToolUse and UserPromptSubmit): pause at the usage budget.

Reads the reading claude_statusline.py saved. Exit code 2 blocks the tool call
or prompt and shows the reason to Claude. With no reading yet (first response
of a session, or a non-interactive run without a status line) it allows the
call, since there is nothing to judge.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budget  # noqa: E402

STATE_DIR = Path(os.environ.get("AGENT_GUARD_STATE_DIR") or Path(__file__).resolve().parents[2] / ".agent_guard")


def read_usage(state_dir: Path = STATE_DIR) -> budget.Usage | None:
    f = state_dir / "claude_usage.json"
    if not f.exists():
        return None
    try:
        d = json.loads(f.read_text())
    except Exception:
        return None
    five, week = d.get("five_hour") or {}, d.get("seven_day") or {}
    return budget.Usage(
        five.get("used_percentage"), five.get("resets_at"),
        week.get("used_percentage"), week.get("resets_at"),
        source="claude statusline",
    )


def main() -> int:
    try:
        json.load(sys.stdin)  # hook input; not needed beyond draining stdin
    except Exception:
        pass
    usage = read_usage()
    if usage is None or budget.override():
        return 0
    verdict = budget.evaluate(usage, budget.load_config())
    if not verdict.paused:
        return 0
    budget.alert_once(STATE_DIR, verdict, "Claude Code")
    sys.stderr.write(budget.block_message("Claude Code", verdict))
    return 2


if __name__ == "__main__":
    sys.exit(main())
