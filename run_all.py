"""Runs every numbered analysis script (01_..., 02_..., ...) in order.

Figures are saved to figures/ without opening plot windows.
Stops at the first script that fails.
"""
import os
import subprocess
import sys
from pathlib import Path

scripts = sorted(Path(".").glob("[0-9][0-9]_*.py"))
env = {
    **os.environ,
    "MPLBACKEND": "Agg",                                           # no plot windows
    "PYTHONWARNINGS": "ignore:FigureCanvasAgg is non-interactive",  # hides the resulting warning
}

for script in scripts:
    print(f"\n===== {script.name} =====")
    result = subprocess.run([sys.executable, str(script)], env=env)
    if result.returncode != 0:
        sys.exit(f"\nStopped: {script.name} failed")

print(f"\nAll {len(scripts)} scripts finished. Figures are in figures/, tables in tables/.")