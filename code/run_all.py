"""Re-run everything: tests, core figures and the three applications.

    python code/run_all.py            (data must exist; run code/fetch_data.py once if not)
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ["tests/test_against_scipy.py", "demo_core.py", "app_alpha.py", "app_earthquake.py", "app_ssh.py"]

env = dict(os.environ, PYTHONIOENCODING="utf-8")
for step in STEPS:
    print("\n" + "=" * 70 + f"\n>>> {step}\n" + "=" * 70, flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, step)], env=env)
    if r.returncode != 0:
        sys.exit(f"FAILED: {step}")
print("\nAll steps finished. Figures are in figures/.")
