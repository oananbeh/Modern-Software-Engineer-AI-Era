"""One command to lint and test StockRoom: python3 -m tools.check

Prints one line per step, stops at the first failing step, shows only the
tail of that step's output, and exits with that step's status.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAIL = 40  # lines of output shown from a failing step

STEPS = [
    ("lint", ["ruff", "check", "--quiet", "--output-format=concise", "."]),
    ("rules", [sys.executable, "-m", "tools.rules"]),          # REVIEW.md's checkable rules (Chapter 7)
    ("compile", [sys.executable, "-m", "compileall", "-q", "inventory", "orders", "tools", "api"]),
    ("tests", [sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "--no-header"]),
]


def run_step(name: str, cmd: list[str]) -> int:
    env = os.environ | {"PAGER": "cat", "CI": "1", "NO_COLOR": "1"}
    start = time.monotonic()
    done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=600)
    secs = time.monotonic() - start
    status = "ok" if done.returncode == 0 else f"FAILED (exit {done.returncode})"
    print(f"{name:<8} {status:<16} {secs:5.2f}s  {' '.join(cmd[-3:])}")
    if done.returncode:
        lines = (done.stdout + done.stderr).rstrip().splitlines()
        hidden = len(lines) - TAIL
        if hidden > 0:
            print(f"  [... {hidden} earlier lines omitted ...]")
        print("\n".join("  " + line for line in lines[-TAIL:]))
    return done.returncode


def main(only: list[str]) -> int:
    for name, cmd in STEPS:
        if only and name not in only:
            continue
        code = run_step(name, cmd)
        if code:
            return code
    print("check: all steps passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
