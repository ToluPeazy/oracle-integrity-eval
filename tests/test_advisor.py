"""Advisor skill: brief size, the codex exec call it makes, the cap, the log.

A fake `codex` records its arguments and stdin, so no model is called.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".agents" / "skills" / "advisor" / "scripts" / "ask_advisor.py"

FAKE = r'''
import json, sys, pathlib
args = sys.argv[1:]
brief = sys.stdin.read()
out = pathlib.Path(args[args.index("-o") + 1])
out.write_text("VERDICT: PASS\nFINDINGS: none")
pathlib.Path(sys.argv[0]).with_suffix(".log").write_text(json.dumps({"args": args, "brief_len": len(brief), "brief": brief}))
'''


def make_repo(tmp_path):
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "a.py").write_text("x = 1\n" * 5000)  # large file, must be clipped
    fake = tmp_path / "fakecodex.py"
    fake.write_text(FAKE)
    if os.name == "nt":
        launcher = tmp_path / "codex.cmd"
        launcher.write_text(f'@"{sys.executable}" "{fake}" %*\n')
    else:
        launcher = tmp_path / "codex"
        launcher.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n')
        launcher.chmod(0o755)
    return repo, launcher, fake


def run(repo, launcher, *extra):
    env = dict(os.environ, ADVISOR_CODEX_BIN=str(launcher), AGENT_GUARD_OVERRIDE="1")
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--task", "T1", "--agent", "developer-1", *extra],
        cwd=repo, capture_output=True, text=True, env=env,
    )


def test_call_shape_brief_cap_and_log(tmp_path):
    repo, launcher, fake = make_repo(tmp_path)
    r = run(repo, launcher, "--kind", "verify", "--question", "Is it right?", "--file", "a.py")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "VERDICT: PASS" in r.stdout

    rec = json.loads(fake.with_suffix(".log").read_text())
    args = rec["args"]
    assert args[0] == "exec"
    assert args[args.index("-m") + 1] == "gpt-6.3-astra"
    assert 'model_reasoning_effort="high"' in args
    assert args[args.index("--sandbox") + 1] == "read-only"
    assert args[-1] == "-"
    assert rec["brief_len"] <= 16000 + 200  # capped; small slack for the clip marker
    assert "characters omitted" in rec["brief"]
    assert "VERDICT: PASS or FAIL" in rec["brief"]

    entry = json.loads((repo / ".advisor" / "log.jsonl").read_text().splitlines()[0])
    assert entry["status"] == "ok" and entry["kind"] == "verify" and entry["task"] == "T1"


def test_cap_then_force(tmp_path):
    repo, launcher, _ = make_repo(tmp_path)
    for _ in range(3):
        assert run(repo, launcher, "--question", "q").returncode == 0
    capped = run(repo, launcher, "--question", "q")
    assert capped.returncode == 3 and "ADVISOR CAP" in capped.stdout
    forced = run(repo, launcher, "--question", "q", "--force-reason", "oracle bug blocks the task")
    assert forced.returncode == 0


def test_dry_run_spends_nothing(tmp_path):
    repo, launcher, fake = make_repo(tmp_path)
    r = run(repo, launcher, "--question", "q", "--dry-run")
    assert r.returncode == 0 and "QUESTION: q" in r.stdout
    assert not fake.with_suffix(".log").exists()
    assert not (repo / ".advisor").exists()


def test_failure_is_logged_and_reported(tmp_path):
    repo, _, _ = make_repo(tmp_path)
    env = dict(os.environ, ADVISOR_CODEX_BIN=str(tmp_path / "missing-codex"), AGENT_GUARD_OVERRIDE="1")
    r = subprocess.run([sys.executable, str(SCRIPT), "--task", "T1", "--agent", "d", "--question", "q"],
                       cwd=repo, capture_output=True, text=True, env=env)
    assert r.returncode == 5
    entry = json.loads((repo / ".advisor" / "log.jsonl").read_text().splitlines()[0])
    assert entry["status"] == "failed"
