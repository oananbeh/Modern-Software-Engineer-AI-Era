"""Hooks for tinyagent (Section 4.2.2).

Wraps the execute function from Chapter 2. Each hook is an external command that
receives the tool call as JSON on stdin, using the same field names as Claude Code,
so one hook script can serve both harnesses. Exit 0 allows, exit 2 blocks (before
the call) or reports (after it). Any other outcome of a PreToolUse hook blocks the
call too: tinyagent fails closed, where Claude Code by default fails open.
"""
import json
import re
import subprocess
from pathlib import Path

from .tools import ROOT


def _matching(config: dict, event: str, tool: str) -> list[str]:
    return [cmd for pattern, cmd in config.get(event, []) if re.fullmatch(pattern, tool)]


def _fire(cmd: str, payload: dict, timeout: int) -> tuple[int, str]:
    try:
        done = subprocess.run(cmd, shell=True, input=json.dumps(payload), text=True,
                              capture_output=True, cwd=ROOT, timeout=timeout)
        return done.returncode, done.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, f"hook timed out after {timeout}s: {cmd}"


def with_hooks(execute, config: dict, timeout: int = 60):
    """Return an execute function that runs PreToolUse and PostToolUse hooks."""
    def run(call) -> dict:
        payload = {"tool_name": call.name, "tool_input": call.input, "cwd": str(ROOT)}
        for cmd in _matching(config, "PreToolUse", call.name):
            code, err = _fire(cmd, payload | {"hook_event_name": "PreToolUse"}, timeout)
            if code != 0:
                reason = err if code == 2 else f"hook failed (exit {code}); call refused. {err}"
                return {"type": "tool_result", "tool_use_id": call.id,
                        "content": reason, "is_error": True}
        result = execute(call)
        for cmd in _matching(config, "PostToolUse", call.name):
            code, err = _fire(cmd, payload | {"hook_event_name": "PostToolUse"}, timeout)
            if code == 2:
                result = result | {"content": f"{result['content']}\n\n[PostToolUse] {err}"}
        return result
    return run


def load_config(path: Path) -> dict:
    """Read a {"PreToolUse": [[pattern, command], ...], ...} JSON file."""
    return {k: [tuple(x) for x in v] for k, v in json.loads(path.read_text()).items()}
