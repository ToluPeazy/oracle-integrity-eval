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


def _number(value):
    """Accept ints, floats and numeric strings; Codex has used more than one."""
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None


def breaches(limits, thresholds, now):
    hits = []
    valid = False
    for key in ("primary", "secondary"):
        window = limits.get(key)
        if not isinstance(window, dict):
            continue
        minutes = _number(window.get("window_minutes"))
        if minutes is None:
            continue
        length = str(int(minutes))
        if length not in thresholds:
            continue
        reset, used = _number(window.get("resets_at")), _number(window.get("used_percent"))
        if reset is None or used is None:
            continue
        valid = True
        if reset > now and used >= thresholds[length]:
            hits.append((length, int(reset), used))
    if not valid:
        raise ValueError("no recognised usage windows")
    return hits


# Windows: a toast from the Windows PowerShell app ID, which Windows 10 and 11 show
# without any module. Started with CREATE_NO_WINDOW rather than -WindowStyle Hidden,
# because a hidden PowerShell that shares the user's console hides that console too.
WINDOWS_TOAST = r"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null
$t = [Security.SecurityElement]::Escape($env:GUARD_TITLE)
$m = [Security.SecurityElement]::Escape($env:GUARD_MESSAGE)
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml("<toast><visual><binding template='ToastGeneric'><text>$t</text><text>$m</text></binding></visual></toast>")
$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""
CREATE_NO_WINDOW = 0x08000000


def notify(home, length, reset, message, title="Codex: usage budget reached"):
    """Alert once per window: the marker file makes repeat calls no-ops."""
    try:
        folder = home / "guard-alerts"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{length}-{reset}").touch(exist_ok=False)
        if os.getenv("AGENT_GUARD_SILENT") == "1":
            return
        flags = 0
        if sys.platform == "win32":
            cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", WINDOWS_TOAST]
            flags = CREATE_NO_WINDOW
        elif sys.platform == "darwin":
            cmd = ["osascript", "-e",
                   'display notification (system attribute "GUARD_MESSAGE") with title (system attribute "GUARD_TITLE")']
        else:
            cmd = ["notify-send", "-u", "critical", title, message]
        subprocess.Popen(cmd, env=dict(os.environ, GUARD_MESSAGE=message, GUARD_TITLE=title),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags)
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
