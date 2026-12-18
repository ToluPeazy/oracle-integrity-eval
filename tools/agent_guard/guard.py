"""Best-effort session budget check shared by hooks and advisor."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

BUDGET = Path(__file__).with_name("budget.json")


def latest(path):
    result = None
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            try:
                event = json.loads(line)
                payload = event.get("payload", event)
                if payload.get("type") == "token_count" and payload.get("rate_limits"):
                    result = payload["rate_limits"]
            except (ValueError, AttributeError):
                continue
    return result


def breaches(limits, thresholds, now):
    hits = []
    valid = False
    for key in ("primary", "secondary"):
        window = limits.get(key)
        if not isinstance(window, dict):
            continue
        length = str(window.get("window_minutes"))
        if length not in thresholds:
            continue
        reset, used = window.get("resets_at"), window.get("used_percent")
        if type(reset) is not int or type(used) not in (int, float) or not math.isfinite(used):
            continue
        valid = True
        if reset > now and used >= thresholds[length]:
            hits.append((length, reset, used))
    if not valid:
        raise ValueError("no recognised usage windows")
    return hits


def notify(home, length, reset, message):
    try:
        folder = home / "guard-alerts"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{length}-{reset}").touch(exist_ok=False)
        if sys.platform == "win32":
            cmd = ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", """
Add-Type -AssemblyName System.Windows.Forms
$n = New-Object System.Windows.Forms.NotifyIcon
$n.Icon = [System.Drawing.SystemIcons]::Warning
$n.Visible = $true
$n.ShowBalloonTip(4500,'Codex',$env:GUARD_MESSAGE,'Warning')
Start-Sleep -Seconds 5
$n.Dispose()
"""]
        elif sys.platform == "darwin":
            cmd = ["osascript", "-e", 'display notification (system attribute "GUARD_MESSAGE") with title "Codex"']
        else:
            cmd = ["notify-send", "Codex", message]
        subprocess.Popen(cmd, env=dict(os.environ, GUARD_MESSAGE=message),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except FileExistsError:
        pass
    except Exception as exc:
        print(f"Notification warning: {exc}", file=sys.stderr)


def check(transcript=None):
    if os.getenv("AGENT_GUARD_OVERRIDE") == "1":
        return ""
    try:
        home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
        limits = None
        if transcript and Path(transcript).is_file():
            limits = latest(Path(transcript))
        if not limits:
            if transcript:
                print("Guard warning: using newest session", file=sys.stderr)
            path = max((home / "sessions").rglob("*.jsonl"), key=lambda p: p.stat().st_mtime_ns)
            limits = latest(path)
        hits = breaches(limits, json.loads(BUDGET.read_text()), time.time())
        messages = []
        for length, reset, used in hits:
            msg = f"{length}-minute Codex usage at {used}%."
            notify(home, length, reset, msg)
            messages.append(msg)
        if messages:
            return " ".join(messages) + " Stop work, write a handover in chat and tell the user."
    except Exception as exc:
        print(f"Guard warning: allowing work ({exc})", file=sys.stderr)
    return ""


def main():
    try:
        reason = check(json.load(sys.stdin).get("transcript_path"))
    except Exception as exc:
        print(f"Guard warning: allowing work ({exc})", file=sys.stderr)
        return 0
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
