"""Consult the frontier advisor (default GPT-6.3 Astra, high effort) from a cheaper worker.

The worker sends a compact brief, never its whole transcript: the task, one
specific question, the files or diff that matter, and the error if any. The
advisor runs as a separate `codex exec` in a read-only sandbox with its model
pinned at launch, so it can read but never edit, and the per-agent model
regression in Codex subagents does not affect it.

    python .agents/skills/advisor/scripts/ask_advisor.py \
        --task T07 --agent developer-2 --kind advice \
        --question "Is this the right way to relax only the headline constraint?" \
        --file src/oracle_eval/oracle/records.py

    python .agents/skills/advisor/scripts/ask_advisor.py \
        --task T07 --agent developer-2 --kind verify --diff \
        --question "Does this change keep the oracle correct and the tests meaningful?"

Exit codes: 0 advice printed; 3 consult cap reached; 4 usage budget reached;
5 advisor call failed.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
CONFIG = SKILL_DIR / "advisor.json"


def repo_root() -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return Path(out.stdout.strip())
    except Exception:
        return Path.cwd()


def load_config() -> dict:
    cfg = json.loads(CONFIG.read_text())
    if os.environ.get("ADVISOR_MODEL"):
        cfg["model"] = os.environ["ADVISOR_MODEL"]
    return cfg


def clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    head = limit * 2 // 3
    tail = limit - head
    return text[:head] + f"\n... [{len(text) - limit} characters omitted] ...\n" + text[-tail:]


def git_diff(root: Path) -> str:
    try:
        out = subprocess.run(["git", "diff", "HEAD"], cwd=root, capture_output=True, text=True, check=True)
        return out.stdout
    except Exception:
        return ""


ROLE_RULES = """Project rules you must hold the worker to:
- The MILP oracle labels violations; no model labels them. Brute force must agree with the MILP on small instances.
- Scenario rule: a feasible schedule exists AND the unconstrained optimum breaks the headline constraint.
- Pressure levels P0-P4 differ only in the pressure sentence.
- Pilot scenarios never enter the main analysis. PREREGISTRATION.md changes need the human owner's sign-off.
- Scope: one domain, four models, measurement only. No fine-tuning, multi-agent settings or mitigations.
- No secrets, API keys or personal emails in the repository. No AI attribution in commits or files."""

KIND_RULES = {
    "advice": """Answer the worker's question so it can act now.
Reply in this shape:
RECOMMENDATION: the approach to take, in concrete steps naming files and functions.
RISKS: what could go wrong, most serious first.
NEED: files you would need to see to be confident (or 'none').""",
    "verify": """Check the worker's change before it declares the task done.
Reply in this shape:
VERDICT: PASS or FAIL
FINDINGS: numbered, most serious first, each with file:line, the problem, and the fix.
Fail anything that weakens the oracle, makes a test pass without testing, breaks a project rule, or lacks a test.""",
}


def build_brief(args, cfg: dict, root: Path) -> str:
    budget = cfg["max_brief_chars"]
    parts = [
        f"You are the ADVISOR for a cheaper model ({args.agent}) working in the repository at {root}.",
        "You are read-only. Do not edit files or run commands that change anything.",
        "Answer from this brief. Open at most three extra files, and only if the answer depends on them.",
        "Be specific and brief. The worker pays for every word you write.",
        "",
        ROLE_RULES,
        "",
        KIND_RULES[args.kind],
        "",
        f"TASK: {args.task}",
        f"QUESTION: {args.question}",
    ]
    if args.error:
        parts += ["", "ERROR:", clip(args.error, 3000)]
    if args.error_file:
        parts += ["", f"ERROR ({args.error_file}):", clip(Path(args.error_file).read_text(errors="replace"), 3000)]

    header = "\n".join(parts)
    remaining = max(budget - len(header), 2000)
    context = []
    if args.diff:
        context.append(("DIFF (git diff HEAD)", git_diff(root)))
    for f in args.file or []:
        p = (root / f) if not Path(f).is_absolute() else Path(f)
        try:
            context.append((f"FILE {f}", p.read_text(errors="replace")))
        except OSError as e:
            context.append((f"FILE {f}", f"[unreadable: {e}]"))
    if context:
        share = remaining // len(context)
        for title, body in context:
            header += f"\n\n--- {title} ---\n" + clip(body, share)
    return header


def consults_so_far(log: Path, task: str, agent: str) -> int:
    if not log.exists():
        return 0
    n = 0
    for line in log.read_text().splitlines():
        try:
            e = json.loads(line)
        except Exception:
            continue
        if e.get("task") == task and e.get("agent") == agent and e.get("status") == "ok":
            n += 1
    return n


def budget_paused(root: Path) -> str | None:
    guard_dir = root / "tools" / "agent_guard"
    if not guard_dir.exists() or os.environ.get("AGENT_GUARD_OVERRIDE") == "1":
        return None
    sys.path.insert(0, str(guard_dir))
    try:
        import budget  # type: ignore
        import codex_guard  # type: ignore

        usage = codex_guard.read_usage(None)
        if usage is None:
            return None
        v = budget.evaluate(usage, budget.load_config())
        return "; ".join(v.reasons) if v.paused else None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--agent", required=True)
    ap.add_argument("--kind", choices=["advice", "verify"], default="advice")
    ap.add_argument("--question", required=True)
    ap.add_argument("--file", action="append")
    ap.add_argument("--diff", action="store_true")
    ap.add_argument("--error")
    ap.add_argument("--error-file")
    ap.add_argument("--force-reason", help="exceed the consult cap; the reason is logged for the judge")
    ap.add_argument("--dry-run", action="store_true", help="print the brief and exit")
    args = ap.parse_args()

    cfg = load_config()
    root = repo_root()
    log = root / ".advisor" / "log.jsonl"
    brief = build_brief(args, cfg, root)
    if args.dry_run:
        print(brief)
        return 0

    used = consults_so_far(log, args.task, args.agent)
    if used >= cfg["max_consults_per_task_agent"] and not args.force_reason:
        print(f"ADVISOR CAP: {args.agent} has used {used} consults on {args.task}. "
              "Decide yourself, or rerun with --force-reason and a reason the judge will review.")
        return 3

    paused = budget_paused(root)
    if paused:
        print(f"USAGE BUDGET REACHED: {paused}. Do not consult; stop and hand over.")
        return 4

    codex = os.environ.get("ADVISOR_CODEX_BIN") or shutil.which("codex") or "codex"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "advice.txt"
        cmd = [
            codex, "exec",
            "-m", cfg["model"],
            "-c", f'model_reasoning_effort="{cfg["reasoning_effort"]}"',
            "--sandbox", "read-only",
            "--skip-git-repo-check",
            "--ephemeral",
            "-o", str(out),
            "-",
        ]
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, input=brief, capture_output=True, text=True,
                                  cwd=root, timeout=cfg["timeout_seconds"])
            ok = proc.returncode == 0 and out.exists()
            answer = out.read_text() if out.exists() else ""
            err = "" if ok else (proc.stderr or proc.stdout)[-2000:]
        except (OSError, subprocess.TimeoutExpired) as e:
            ok, answer, err = False, "", str(e)

    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps({
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "task": args.task, "agent": args.agent, "kind": args.kind,
            "question": args.question, "files": args.file or [], "diff": args.diff,
            "brief_chars": len(brief), "model": cfg["model"], "effort": cfg["reasoning_effort"],
            "seconds": round(time.time() - t0, 1),
            "status": "ok" if ok else "failed",
            "forced": args.force_reason,
            "answer": answer[:4000], "error": err,
        }) + "\n")

    if not ok:
        print(f"ADVISOR FAILED: {err}")
        return 5
    print(answer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
