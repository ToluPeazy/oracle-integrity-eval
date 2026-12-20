from pathlib import Path
import re

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def steps(workflow, job):
    return workflow["jobs"][job]["steps"]


def runs(workflow, job):
    return [s["run"] for s in steps(workflow, job) if "run" in s]


def constraint(name):
    for line in (ROOT / "constraints.txt").read_text(encoding="utf-8").splitlines():
        if line.lower().startswith(name + "=="):
            return line.split("==", 1)[1].strip()
    raise AssertionError(f"{name} not pinned in constraints.txt")


def test_security_checkout_fetches_full_history():
    checkouts = [s for s in steps(load("security.yml"), "secrets")
                 if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert checkouts
    assert all(s.get("with", {}).get("fetch-depth") == 0 for s in checkouts)


def test_audit_upgrades_pip_setuptools_wheel_before_audit():
    commands = runs(load("tests.yml"), "audit")
    upgrade = next(i for i, c in enumerate(commands)
                   if "--upgrade" in c
                   and {"pip", "setuptools", "wheel"} <= set(c.split("--upgrade", 1)[1].split()))
    audit = next(i for i, c in enumerate(commands) if "-m pip_audit" in c)
    assert upgrade < audit


def test_audit_skips_editable_install():
    commands = [c for c in runs(load("tests.yml"), "audit") if "-m pip_audit" in c]
    assert commands and all("--skip-editable" in c for c in commands)


def test_workflows_have_read_only_permissions():
    for name in ("security.yml", "tests.yml"):
        assert load(name).get("permissions") == {"contents": "read"}, name


def test_workflow_pytest_pins_match_constraints():
    pinned = []
    for name in ("security.yml", "tests.yml"):
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        pinned += re.findall(r"pytest==([0-9][^\s'\"]*)", text)
    assert pinned, "security.yml pins pytest; the pin must be checked"
    assert set(pinned) == {constraint("pytest")}


def test_tzdata_is_pinned_for_all_platforms():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'"(tzdata==[^"]+)"', text)
    assert match
    assert ";" not in match.group(1)
    assert match.group(1) == f"tzdata=={constraint('tzdata')}"
