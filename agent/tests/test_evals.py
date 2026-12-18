from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_eval_harness_passes_offline():
    """The standalone eval harness must exit 0 against its isolated temp DB."""
    agent_dir = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(agent_dir) + ((os.pathsep + existing) if existing else "")
    proc = subprocess.run(
        [sys.executable, "-m", "evals.run_evals"],
        cwd=str(agent_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "FAIL 0" in proc.stdout
    assert "deterministic" in proc.stdout.lower()
