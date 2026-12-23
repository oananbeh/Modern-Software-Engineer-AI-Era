#!/usr/bin/env python3
"""PostToolUse hook: after a Python file changes, run the test suite.

On failure, exit 2 so the model sees the last lines of pytest output.
The edit has already happened; this hook reports, it does not undo.
"""
import json
import os
import subprocess
import sys

call = json.load(sys.stdin)
args = call.get("tool_input", {})
path = args.get("file_path") or args.get("path") or ""
if not path.endswith(".py"):
    sys.exit(0)
root = os.environ.get("CLAUDE_PROJECT_DIR") or call.get("cwd") or "."
done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "--no-header"],
                      cwd=root, capture_output=True, text=True, timeout=120)
if done.returncode:
    tail = "\n".join(done.stdout.strip().splitlines()[-15:])
    print(f"Tests fail after editing {path}:\n{tail}", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
