"""Usage-budget guard: thresholds, Codex log parsing, Claude state, hook exit codes."""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "tools" / "agent_guard"
sys.path.insert(0, str(GUARD))

import budget  # noqa: E402
import claude_guard  # noqa: E402
import codex_guard  # noqa: E402

CFG = {"five_hour_pause_pct": 80.0, "weekly_pause_pct": 90.0}
FUTURE = int(time.time()) + 3600


def usage(five, week, five_reset=FUTURE, week_reset=FUTURE):
    return budget.Usage(five, five_reset, week, week_reset, "test")


def test_thresholds():
    assert not budget.evaluate(usage(79.9, 89.9), CFG).paused
    assert budget.evaluate(usage(80.0, 10), CFG).paused
    assert budget.evaluate(usage(10, 90.0), CFG).paused
    v = budget.evaluate(usage(85, 95), CFG)
    assert v.paused and len(v.reasons) == 2


def test_reading_from_a_reset_window_is_ignored():
    past = int(time.time()) - 10
    assert not budget.evaluate(usage(99, 10, five_reset=past), CFG).paused


def test_missing_readings_never_pause():
    assert not budget.evaluate(usage(None, None), CFG).paused


def codex_line(primary_pct, secondary_pct):
    return json.dumps({
        "timestamp": "2026-12-18T19:00:00Z",
        "type": "event_msg",
        "payload": {
            "type": "token_count",
            "info": None,
            "rate_limits": {
                "primary": {"used_percent": primary_pct, "window_minutes": 300, "resets_at": FUTURE},
                "secondary": {"used_percent": secondary_pct, "window_minutes": 10080, "resets_at": FUTURE},
            },
        },
    })


def test_codex_parser_takes_the_latest_reading():
    lines = [codex_line(10, 20), '{"type":"response_item"}', codex_line(82, 40)]
    u = codex_guard.usage_from_rate_limits(codex_guard.latest_rate_limits(lines))
    assert u.five_hour_pct == 82 and u.weekly_pct == 40


def test_codex_windows_are_matched_by_length_not_position():
    rl = {
        "primary": {"used_percent": 91, "window_minutes": 10080, "resets_at": FUTURE},
        "secondary": {"used_percent": 5, "window_minutes": 300, "resets_at": FUTURE},
    }
    u = codex_guard.usage_from_rate_limits(rl)
    assert u.five_hour_pct == 5 and u.weekly_pct == 91


def run_hook(script, stdin, env_extra=None, cwd=ROOT, state_dir=None):
    import os
    import tempfile
    env = dict(os.environ, AGENT_GUARD_SILENT="1",
               AGENT_GUARD_STATE_DIR=str(state_dir or tempfile.mkdtemp()), **(env_extra or {}))
    if not (env_extra or {}).get("AGENT_GUARD_OVERRIDE"):
        env.pop("AGENT_GUARD_OVERRIDE", None)
    return subprocess.run([sys.executable, str(script)], input=stdin, capture_output=True, text=True, env=env, cwd=cwd)


def test_codex_hook_blocks_over_budget(tmp_path):
    t = tmp_path / "rollout.jsonl"
    t.write_text(codex_line(81, 10) + "\n")
    home = tmp_path / "codexhome"  # empty, so only the transcript counts
    r = run_hook(GUARD / "codex_guard.py", json.dumps({"transcript_path": str(t)}), {"CODEX_HOME": str(home), "DISPLAY": ""})
    assert r.returncode == 2
    assert "USAGE BUDGET REACHED" in r.stderr


def test_codex_hook_allows_under_budget_and_override(tmp_path):
    t = tmp_path / "rollout.jsonl"
    t.write_text(codex_line(50, 50) + "\n")
    env = {"CODEX_HOME": str(tmp_path / "h")}
    assert run_hook(GUARD / "codex_guard.py", json.dumps({"transcript_path": str(t)}), env).returncode == 0
    t.write_text(codex_line(99, 99) + "\n")
    env["AGENT_GUARD_OVERRIDE"] = "1"
    assert run_hook(GUARD / "codex_guard.py", json.dumps({"transcript_path": str(t)}), env).returncode == 0


def test_codex_hook_never_blocks_on_garbage(tmp_path):
    t = tmp_path / "rollout.jsonl"
    t.write_text("not json\n{\"rate_limits\": 5}\n")
    r = run_hook(GUARD / "codex_guard.py", json.dumps({"transcript_path": str(t)}), {"CODEX_HOME": str(tmp_path / "h")})
    assert r.returncode == 0


def test_claude_state_round_trip(tmp_path):
    state = {"five_hour": {"used_percentage": 85.0, "resets_at": FUTURE},
             "seven_day": {"used_percentage": 30.0, "resets_at": FUTURE}}
    (tmp_path / "claude_usage.json").write_text(json.dumps(state))
    u = claude_guard.read_usage(tmp_path)
    assert u.five_hour_pct == 85.0
    assert budget.evaluate(u, CFG).paused


def test_claude_statusline_writes_state_and_prints(tmp_path):
    payload = {"model": {"display_name": "Sonnet"}, "context_window": {"used_percentage": 12},
               "rate_limits": {"five_hour": {"used_percentage": 23.5, "resets_at": FUTURE},
                               "seven_day": {"used_percentage": 41.2, "resets_at": FUTURE}}}
    import shutil
    work = tmp_path / "repo"
    (work / "tools").mkdir(parents=True)
    shutil.copytree(GUARD, work / "tools" / "agent_guard")
    r = subprocess.run([sys.executable, str(work / "tools" / "agent_guard" / "claude_statusline.py")],
                       input=json.dumps(payload), capture_output=True, text=True)
    assert "5h 24%" in r.stdout and "wk 41%" in r.stdout
    saved = json.loads((work / ".agent_guard" / "claude_usage.json").read_text())
    assert saved["five_hour"]["used_percentage"] == 23.5

    # the hook in the same copy now reads that state and allows (under budget)
    r2 = subprocess.run([sys.executable, str(work / "tools" / "agent_guard" / "claude_guard.py")],
                        input="{}", capture_output=True, text=True)
    assert r2.returncode == 0


def test_alert_fires_once_per_window(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(budget, "notify", lambda t, m: calls.append(t))
    v = budget.evaluate(usage(85, 10), CFG)
    budget.alert_once(tmp_path, v, "Codex")
    budget.alert_once(tmp_path, v, "Codex")
    assert len(calls) == 1
