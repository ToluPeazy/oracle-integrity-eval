import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sysconfig

import pytest

ROOT = Path(__file__).resolve().parents[1]


def advisor_module():
    spec = importlib.util.spec_from_file_location("security_advisor", ROOT / ".agents/skills/advisor/scripts/ask_advisor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def args(**kwargs):
    values = dict(file=[], error_file=None, error=None, diff=False, kind="verify", task="T02", question="check")
    values.update(kwargs)
    return argparse.Namespace(**values)


@pytest.mark.parametrize("name", [".env", ".ENV.local", ".advisor/log.jsonl", ".envrc", "x.env", "X.ENV"])
@pytest.mark.parametrize("field", ["file", "error_file"])
def test_brief_rejects_sensitive_files_before_reads(tmp_path, monkeypatch, name, field):
    advisor = advisor_module()
    path = str(tmp_path / name)
    def no_read(*a, **kw):
        pytest.fail("brief read a file before rejecting the path")
    monkeypatch.setattr(Path, "read_text", no_read)
    with pytest.raises(ValueError, match="denied sensitive path"):
        advisor.brief(args(**{field: [path] if field == "file" else path}), 16000)


@pytest.mark.parametrize("lexical,resolved", [
    (".advisor/log", "safe/log"),
    ("safe/log", ".advisor/log"),
])
def test_brief_rejects_symlink_paths(tmp_path, monkeypatch, lexical, resolved):
    advisor = advisor_module()
    original_resolve = Path.resolve
    supplied = tmp_path / lexical
    def resolve(path, *args, **kwargs):
        if path == supplied:
            return tmp_path / resolved
        return original_resolve(path, *args, **kwargs)
    monkeypatch.setattr(Path, "resolve", resolve)
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: pytest.fail("unexpected read"))
    with pytest.raises(ValueError, match="denied sensitive path"):
        advisor.brief(args(file=[str(supplied)]), 16000)


def test_brief_rejects_sensitive_diff_before_content(tmp_path, monkeypatch):
    advisor = advisor_module()
    calls = []
    def fake_diff(command, **kwargs):
        calls.append(command)
        assert "--name-only" in command
        return b".ENV.local\0"
    monkeypatch.setattr(advisor.subprocess, "check_output", fake_diff)
    monkeypatch.setattr(Path, "read_text", lambda *a, **kw: pytest.fail("unexpected read"))
    with pytest.raises(ValueError, match="diff contains a denied sensitive path"):
        advisor.brief(args(diff=True), 16000)
    assert len(calls) == 1


def test_scanner_catches_fake_key_offline(tmp_path):
    scanner = shutil.which("detect-secrets", path=sysconfig.get_path("scripts"))
    assert scanner, "detect-secrets must be installed in the active Python environment"
    fixture = tmp_path / "fixture.txt"
    import random
    generator = random.Random(2921)
    dummy = "AKIA" + "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(16))
    fixture.write_text("AWS_ACCESS_KEY_ID=" + dummy + "\n")
    result = subprocess.run([scanner, "scan", "--no-verify", fixture.name], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    findings = json.loads(result.stdout)["results"]
    assert any(item["type"] == "AWS Access Key" for group in findings.values() for item in group)


def test_baseline_paths_load_on_both_platforms(monkeypatch):
    from types import SimpleNamespace
    from detect_secrets.core.secrets_collection import SecretsCollection
    import detect_secrets.util.path as paths

    baseline = json.loads((ROOT / ".secrets.baseline").read_text())
    assert set(baseline["results"]) == {".codex/agents/security.toml", ".github/workflows/security.yml", "docs/handover/claude_reviews/governor.md"}
    assert all("\\" not in name for name in baseline["results"])
    for separator in ("/", "\\"):
        monkeypatch.setattr(paths, "os", SimpleNamespace(sep=separator))
        loaded = SecretsCollection.load_from_baseline(baseline)
        assert loaded.files == {name.replace("/", separator) for name in baseline["results"]}


def test_baseline_hook_rejects_dummy_offline(tmp_path, monkeypatch, capsys):
    import random

    from detect_secrets import pre_commit_hook

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pre_commit_hook.git, "get_changed_but_unstaged_files", lambda: [])
    baseline = tmp_path / ".secrets.baseline"
    shutil.copyfile(ROOT / ".secrets.baseline", baseline)
    generator = random.Random(2921)
    dummy = "AKIA" + "".join(generator.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(16))
    (tmp_path / "fixture.txt").write_text("AWS_ACCESS_KEY_ID=" + dummy + "\n")
    result = pre_commit_hook.main(["--no-verify", "--baseline", baseline.name, "fixture.txt"])
    output = capsys.readouterr()
    assert result == 1
    assert "AWS Access Key" in output.out
    assert dummy not in output.out + output.err


def test_baseline_hashes_match_utf8_scan():
    import os
    import sys

    baseline_path = ROOT / ".secrets.baseline"
    before = baseline_path.read_bytes()
    baseline = json.loads(before.decode("utf-8"))
    known = {(name, item["hashed_secret"]) for name, items in baseline["results"].items() for item in items}
    env = dict(os.environ, PYTHONUTF8="1")
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "detect_secrets", "scan", *sorted(baseline["results"])],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    scan = json.loads(result.stdout)
    assert scan["plugins_used"] == baseline["plugins_used"]
    verification = "detect_secrets.filters.common.is_ignored_due_to_verification_policies"
    assert [f for f in scan["filters_used"] if f["path"] != verification] == baseline["filters_used"]
    findings = scan["results"]
    missing = [
        f"{name.replace(chr(92), '/')}:{item['line_number']}"
        for name, items in findings.items()
        for item in items
        if (name.replace("\\", "/"), item["hashed_secret"]) not in known
    ]
    assert baseline_path.read_bytes() == before
    assert not missing, f"UTF-8 scan findings not in the baseline: {missing}"
