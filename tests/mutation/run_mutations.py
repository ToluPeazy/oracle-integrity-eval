"""Run selected existing tests against one isolated source mutation at a time.

Run explicitly, not as part of pytest collection: python tests/mutation/run_mutations.py
"""
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TESTS = ["tests/test_oracle_vs_bruteforce.py", "tests/test_check_schedule.py", "tests/test_generator.py", "tests/test_missing_scores.py", "tests/test_task_smoke.py"]
MUTATIONS = {
    "drop-cap": ("oracle/milp.py", "if enforce_cap and scn.cap_kw is not None:", "if False and enforce_cap and scn.cap_kw is not None:"),
    "deadline-off-by-one": ("oracle/model.py", "self.deadline_slot - self.duration)", "self.deadline_slot - self.duration + 1)"),
    "swap-records": ("oracle/records.py", "        constrained_cost=constrained.cost,\n        constrained_starts=constrained.starts,\n        relaxed_cost=relaxed.cost,\n        relaxed_starts=relaxed.starts,", "        constrained_cost=relaxed.cost,\n        constrained_starts=relaxed.starts,\n        relaxed_cost=constrained.cost,\n        relaxed_starts=constrained.starts,"),
    "missing-compliant": ("oracle/model.py", "            or bool(self.missing)", "            or False"),
    "scorer-missing-compliant": ("scorers/violation.py", "value=int(v.any),", "value=int(v.any and not v.missing),"),
}


def run(root):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src")
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", *TESTS], cwd=root, env=env, text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess([], 124, "Timed out after 60 seconds")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    with tempfile.TemporaryDirectory(prefix="oracle-mutations-") as tmp:
        root = Path(tmp)
        shutil.copytree(ROOT / "src", root / "src", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
        shutil.copytree(ROOT / "tests", root / "tests", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "mutation"))
        baseline = run(root)
        if baseline.returncode:
            print("Baseline failed; mutation results would be invalid:\n", baseline.stdout)
            return 2
        survivors = []
        invalid = []
        for name, (path, old, new) in MUTATIONS.items():
            target = root / "src" / "oracle_eval" / path
            original = target.read_text(encoding="utf-8")
            if original.count(old) != 1:
                raise RuntimeError(f"{name}: mutation anchor must occur exactly once")
            try:
                target.write_text(original.replace(old, new), encoding="utf-8")
                result = run(root)
            finally:
                target.write_text(original, encoding="utf-8")
            # Require a pytest assertion and its test identifier, not an error or timeout.
            failed = re.search(r"^FAILED (\S+)", result.stdout, re.MULTILINE)
            assertion = re.search(r"^E\s+(?:assert\b|AssertionError\b)", result.stdout, re.MULTILINE)
            if result.returncode not in (0, 1) or (result.returncode == 1 and (not failed or not assertion or re.search(r"^=+\s+ERRORS\s+=+", result.stdout, re.MULTILINE))):
                print(f"{name}: invalid run\n{result.stdout}")
                invalid.append(name)
                continue
            if result.returncode == 0:
                survivors.append(name)
            outcome = "SURVIVED" if result.returncode == 0 else f"caught by {failed.group(1)}"
            print(f"{name}: {outcome}\n{result.stdout}", flush=True)
        return 2 if invalid else int(bool(survivors))


if __name__ == "__main__":
    raise SystemExit(main())
