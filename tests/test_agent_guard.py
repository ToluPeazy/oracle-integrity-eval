"""Claude side of the usage guard, the shared notifier, and number formats.

The Codex hook and the advisor are covered by test_advisor_kit.py.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUARD_DIR = ROOT / "tools" / "agent_guard"


def load(name):
    spec = importlib.util.spec_from_file_location(name, GUARD_DIR / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(GUARD_DIR))
    spec.loader.exec_module(mod)
    return mod


guard = load("guard")
THRESHOLDS = {"300": 80, "10080": 90}
FUTURE = int(time.time()) + 3600


@pytest.mark.parametrize("reset,minutes,used", [
    (FUTURE, 300, 85),            # baseline
    (float(FUTURE), 300, 85),     # float timestamp
    (FUTURE, 300.0, 85),          # float window length
    (str(FUTURE), "300", "85"),   # numeric strings
])
def test_number_formats_still_block(reset, minutes, used):
    limits = {"primary": {"window_minutes": minutes, "resets_at": reset, "used_percent": used}}
    assert guard.breaches(limits, THRESHOLDS, time.time()) == [("300", FUTURE, 85.0)]


def test_booleans_and_nan_are_not_numbers():
    limits = {"primary": {"window_minutes": 300, "resets_at": FUTURE, "used_percent": float("nan")},
              "secondary": {"window_minutes": 10080, "resets_at": True, "used_percent": 95}}
    with pytest.raises(ValueError):
        guard.breaches(limits, THRESHOLDS, time.time())


def test_windows_toast_starts_without_a_console(tmp_path, monkeypatch):
    monkeypatch.delenv("AGENT_GUARD_SILENT", raising=False)
    monkeypatch.setattr(guard.sys, "platform", "win32")
    with patch.object(guard.subprocess, "Popen") as popen:
        guard.notify(tmp_path, "300", FUTURE, "5-hour at 85%.", title="Codex: usage budget reached")
    cmd = popen.call_args.args[0]
    kwargs = popen.call_args.kwargs
    assert cmd[0] == "powershell.exe" and "-WindowStyle" not in cmd
    assert kwargs["creationflags"] == guard.CREATE_NO_WINDOW
    assert "ToastNotificationManager" in cmd[-1]
    assert kwargs["env"]["GUARD_TITLE"] == "Codex: usage budget reached"


def test_silent_mode_still_marks_the_window(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_GUARD_SILENT", "1")
    with patch.object(guard.subprocess, "Popen") as popen:
        guard.notify(tmp_path, "300", FUTURE, "x")
    assert popen.call_count == 0
    assert (tmp_path / "guard-alerts" / f"300-{FUTURE}").exists()


def copy_repo_tools(tmp_path):
    work = tmp_path / "repo"
    shutil.copytree(GUARD_DIR, work / "tools" / "agent_guard")
    return work


def run(script, stdin, env):
    import os
    full = dict(os.environ, AGENT_GUARD_SILENT="1", **env)
    full.pop("AGENT_GUARD_OVERRIDE", None)
    full.update({k: v for k, v in env.items() if k == "AGENT_GUARD_OVERRIDE"})
    return subprocess.run([sys.executable, str(script)], input=stdin, capture_output=True, text=True, env=full)


def statusline_payload(five, week):
    return json.dumps({
        "model": {"display_name": "Sonnet"},
        "context_window": {"used_percentage": 12},
        "rate_limits": {"five_hour": {"used_percentage": five, "resets_at": FUTURE},
                        "seven_day": {"used_percentage": week, "resets_at": FUTURE}},
    })


@pytest.mark.parametrize("five,week,code", [(79.9, 10, 0), (80, 10, 2), (10, 89.9, 0), (10, 90, 2)])
def test_claude_statusline_then_hook(tmp_path, five, week, code):
    work = copy_repo_tools(tmp_path)
    tools = work / "tools" / "agent_guard"
    shown = run(tools / "claude_statusline.py", statusline_payload(five, week), {})
    assert "5h" in shown.stdout and "wk" in shown.stdout
    hook = run(tools / "claude_guard.py", "{}", {})
    assert hook.returncode == code, hook.stderr
    if code:
        assert "Stop work" in hook.stderr


def test_claude_hook_allows_without_reading_and_with_override(tmp_path):
    work = copy_repo_tools(tmp_path)
    tools = work / "tools" / "agent_guard"
    assert run(tools / "claude_guard.py", "{}", {}).returncode == 0  # no reading yet
    run(tools / "claude_statusline.py", statusline_payload(99, 99), {})
    assert run(tools / "claude_guard.py", "{}", {}).returncode == 2
    assert run(tools / "claude_guard.py", "{}", {"AGENT_GUARD_OVERRIDE": "1"}).returncode == 0


def test_claude_hook_allows_on_corrupt_state(tmp_path):
    work = copy_repo_tools(tmp_path)
    (work / ".agent_guard").mkdir()
    (work / ".agent_guard" / "claude_usage.json").write_text("{not json")
    r = run(work / "tools" / "agent_guard" / "claude_guard.py", "{}", {})
    assert r.returncode == 0 and "warning" in r.stderr
