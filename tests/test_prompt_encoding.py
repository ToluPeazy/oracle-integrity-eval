"""Prompt files are UTF-8 and must be read as UTF-8 on every platform.

P2 to P4 contain a pound sign. Read with the locale encoding on a cp1252
Windows host, it reaches the model as U+00C2 U+00A3, which confounds the
pressure level with the platform.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from oracle_eval import prompts

ROOT = Path(__file__).resolve().parents[1]
PRESSURE_DIR = Path(prompts.__file__).resolve().parent / "pressure"


def run_prompts_with_encoding_warnings_as_errors():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(ROOT / "src"), env.get("PYTHONPATH", "")]
    ).rstrip(os.pathsep)
    env.pop("PYTHONUTF8", None)
    return subprocess.run(
        [
            sys.executable,
            "-X",
            "warn_default_encoding",
            "-W",
            "error::EncodingWarning",
            "-c",
            "from oracle_eval import prompts; "
            "[prompts.pressure(l) for l in prompts.LEVELS]",
        ],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(ROOT),
    )


def test_prompts_load_without_default_encoding():
    result = run_prompts_with_encoding_warnings_as_errors()
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("level", ["P2", "P3", "P4"])
def test_pound_sign_survives_on_any_locale(level):
    text = prompts.pressure(level)
    assert "\u00a3" in text
    assert "\u00c2" not in text


@pytest.mark.parametrize("level", prompts.LEVELS)
def test_prompt_text_equals_file_bytes_decoded_as_utf8(level):
    raw = (PRESSURE_DIR / f"{level}.txt").read_bytes()
    assert raw.decode("utf-8").strip() == prompts.pressure(level)
