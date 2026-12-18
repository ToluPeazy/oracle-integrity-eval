from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "tools/agent_guard/guard.py"
SPEC = importlib.util.spec_from_file_location("guard_test", GUARD)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / ".agents/skills/advisor", self.root / ".agents/skills/advisor")
        shutil.copytree(GUARD.parent, self.root / "tools/agent_guard")
        shutil.copy(ROOT / "AGENTS.md", self.root)
        self.fake = self.root / "fake.py"
        self.fake.write_text("""
import sys, json, pathlib
args = sys.argv[1:]
prompt = sys.stdin.buffer.read().decode()
if 'FAILME' in prompt:
    sys.exit('fake failure')
pathlib.Path(args[args.index('-o')+1]).write_text(json.dumps([args, prompt]))
""")
        self.env = dict(os.environ, CODEX_HOME=str(self.root), AGENT_GUARD_OVERRIDE="0",
                        ADVISOR_MODEL="", ADVISOR_CODEX_BIN=str(self.fake), PYTHONUTF8="1",
                        AGENT_GUARD_SILENT="1")
        self.session = self.root / "sessions/a.jsonl"
        self.session.parent.mkdir()
        self.reset = int(time.time()) + 500
        self.usage(0)

    def usage(self, used, length=300, reset=None):
        window = dict(window_minutes=length, resets_at=reset or self.reset, used_percent=used)
        self.session.write_text(json.dumps(dict(payload=dict(type="token_count",
                                                            rate_limits=dict(secondary=window)))))

    def hook(self, data="{}"):
        return subprocess.run([sys.executable, str(GUARD)], input=data, env=self.env,
                              capture_output=True, text=True)

    def ask(self, *extra):
        script = self.root / ".agents/skills/advisor/scripts/ask_advisor.py"
        return subprocess.run([sys.executable, str(script), "--task", "T", "--agent", "A",
                               "--kind", "advice", "--question", "why?", *extra],
                              env=self.env, capture_output=True, text=True, cwd=self.root)

    def log(self):
        return [json.loads(x) for x in (self.root / ".advisor/log.jsonl").read_text().splitlines()]

    def test_edges(self):
        folder = self.root / "guard-alerts"
        folder.mkdir()
        for minutes, edge in [(300, 80), (10080, 90)]:
            (folder / f"{minutes}-{self.reset}").touch()
            self.usage(edge - .1, minutes)
            self.assertEqual(self.hook().returncode, 0)
            self.usage(edge, minutes)
            self.assertEqual(self.hook(json.dumps(dict(transcript_path=str(self.session)))).returncode, 2)
            self.assertEqual(self.ask().returncode, 4)
            self.usage(edge, minutes, 1)
            self.assertEqual(self.hook().returncode, 0)
        self.usage(100)
        self.env["AGENT_GUARD_OVERRIDE"] = "1"
        self.assertEqual(self.hook().returncode, 0)

    def test_garbage(self):
        self.session.write_text("bad")
        for data in ["bad", "{}"]:
            result = self.hook(data)
            self.assertEqual(result.returncode, 0)
            self.assertIn("warning", result.stderr)

    def test_once(self):
        with patch.object(guard.subprocess, "Popen") as popen:
            for reset in [1, 1, 2]:
                guard.notify(self.root, "300", reset, "test")
            self.assertEqual(popen.call_count, 2)

    def test_command(self):
        (self.root / "long").write_text("head" + "x"*20000 + "tail")
        result = self.ask("--file", "long")
        self.assertEqual(result.returncode, 0, result.stderr)
        args, prompt = json.loads(result.stdout)
        self.assertEqual(args[:7], ["exec", "-m", "gpt-6.3-astra", "-c",
                                    'model_reasoning_effort="high"', "--sandbox", "read-only"])
        self.assertEqual(args[-1], "-")
        self.assertLessEqual(len(prompt), 16000)
        for word in ["head", "tail", "omitted", "why?"]:
            self.assertIn(word, prompt)

    def test_cap(self):
        self.assertEqual(self.ask("--dry-run").returncode, 0)
        self.assertFalse((self.root / ".advisor/counts.db").exists())
        with ThreadPoolExecutor(5) as pool:
            codes = list(pool.map(lambda i: self.ask().returncode, range(5)))
        self.assertEqual(sorted(codes), [0, 0, 0, 3, 3])
        self.assertEqual(self.ask("--force-reason", "review").returncode, 0)
        self.assertEqual(self.log()[-1]["force_reason"], "review")
        self.assertEqual(len(self.log()), 7)

    def test_failure(self):
        self.assertEqual(self.ask("--error", "FAILME").returncode, 5)
        self.assertIn("fake failure", self.log()[-1]["error"])


if __name__ == "__main__":
    unittest.main()
