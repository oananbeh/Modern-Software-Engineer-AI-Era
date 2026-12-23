"""The four tools of tinyagent (Section 2.1.2), with results designed in 2.2.3.

Chapter 5 revises run_shell (Section 5.3.3): no stdin, no pager, a clipped result,
and a timeout that stops the whole process group. It also moves the read boundary
out of the tools: write_file and edit_file still refuse paths outside the
repository, while read_file accepts any path and is governed by the permission
policy in permissions.py (Section 5.1.2; Chapter 6 adds Policy.read_roots).
"""
import os
import signal
import subprocess
from collections import namedtuple
from pathlib import Path

ROOT = Path(os.environ.get("TINYAGENT_ROOT", ".")).resolve()
MAX_RESULT_CHARS = 10_000
Call = namedtuple("Call", "id name input")   # a tool_use block built by hand, for scripts and tests

MAX_OUTPUT = 4_000          # characters of command output returned to the model
HEAD, TAIL = 1_000, 3_000   # how they are split when the output is longer
SHELL_ENV = {"PAGER": "cat", "GIT_PAGER": "cat", "GIT_TERMINAL_PROMPT": "0",
             "CI": "1", "NO_COLOR": "1", "TERM": "dumb", "PYTHONUNBUFFERED": "1"}
SHELL_RUNNER = None         # set to sandbox.sandbox_runner(ROOT) to sandbox the shell tool

TOOLS = [
    {"name": "read_file",
     "description": "Read a text file in the repository and return it with line numbers.",
     "input_schema": {"type": "object", "required": ["path"], "properties": {
         "path": {"type": "string", "description": "Path relative to the repository root."}}}},
    {"name": "write_file",
     "description": "Create or overwrite a file with the given content. Prefer edit_file "
                    "for changes to an existing file.",
     "input_schema": {"type": "object", "required": ["path", "content"], "properties": {
         "path": {"type": "string", "description": "Path relative to the repository root."},
         "content": {"type": "string", "description": "The complete new file content."}}}},
    {"name": "edit_file",
     "description": "Replace one exact occurrence of old_str with new_str in a file. old_str "
                    "must match the file byte for byte, including indentation, and must occur "
                    "exactly once; include surrounding lines to make it unique.",
     "input_schema": {"type": "object", "required": ["path", "old_str", "new_str"], "properties": {
         "path": {"type": "string", "description": "Path relative to the repository root."},
         "old_str": {"type": "string"}, "new_str": {"type": "string"}}}},
    {"name": "run_shell",
     "description": "Run a shell command in the repository root, for example "
                    "'python -m pytest -q'. Returns the exit code and combined output. "
                    "Commands time out after 60 seconds.",
     "input_schema": {"type": "object", "required": ["command"], "properties": {
         "command": {"type": "string"}}}},
]


class ToolFailure(Exception):
    """An anticipated failure; the message goes back to the model."""


def _resolve(path: str, inside: bool = True) -> Path:
    full = (ROOT / Path(path).expanduser()).resolve()
    if inside and not full.is_relative_to(ROOT):
        raise ToolFailure(f"{path} is outside the repository; use a path under {ROOT}.")
    return full


def _clip(text: str) -> str:
    if len(text) <= MAX_RESULT_CHARS:
        return text
    half = MAX_RESULT_CHARS // 2
    return (f"{text[:half]}\n[... {len(text) - MAX_RESULT_CHARS} characters omitted; "
            f"narrow the command or read a smaller range ...]\n{text[-half:]}")


def read_file(path: str) -> str:
    full = _resolve(path, inside=False)   # Chapter 5: reads are a policy decision, not a tool rule
    if not full.is_file():
        raise ToolFailure(f"No file at {path}. Run 'ls' or 'find . -name ...' to locate it.")
    lines = full.read_text(encoding="utf-8").splitlines()
    return _clip("\n".join(f"{i:>4}  {line}" for i, line in enumerate(lines, 1)))


def write_file(path: str, content: str) -> str:
    full = _resolve(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")
    return f"Wrote {len(content.splitlines())} lines to {path}."


def edit_file(path: str, old_str: str, new_str: str) -> str:
    full = _resolve(path)
    text = full.read_text(encoding="utf-8")
    count = text.count(old_str)
    if count != 1:
        where = [text[:i].count("\n") + 1 for i in _find_all(text, old_str)]
        raise ToolFailure(f"old_str occurs {count} times in {path}"
                          + (f" (lines {where})" if where else "")
                          + "; it must occur exactly once. Copy it from read_file output"
                          + (" and add surrounding lines." if count else "."))
    full.write_text(text.replace(old_str, new_str), encoding="utf-8")
    return f"Edited {path}: replaced {len(old_str.splitlines())} line(s)."


def _find_all(text: str, sub: str) -> list[int]:
    out, i = [], text.find(sub)
    while sub and i != -1:
        out.append(i)
        i = text.find(sub, i + 1)
    return out


def clip(text: str) -> str:
    """Keep the start and the end of long output; say how much was cut."""
    if len(text) <= MAX_OUTPUT:
        return text
    cut = len(text) - HEAD - TAIL
    return f"{text[:HEAD]}\n[... {cut} characters omitted ...]\n{text[-TAIL:]}"


def run_group(argv, timeout=None, **kw):
    """subprocess.run, but a timeout kills the command's whole process group."""
    kw.pop("capture_output", None)
    with subprocess.Popen(argv, start_new_session=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, **kw) as proc:
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)   # the shell and everything it started
            proc.communicate()
            raise
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


def run_shell(command: str, timeout: int = 120, runner=None) -> tuple[int, str]:
    """Run a command non-interactively: no stdin, no pager, no colour, a time limit."""
    runner = runner or run_group
    try:
        done = runner(["sh", "-c", command], cwd=ROOT, env=os.environ | SHELL_ENV,
                      stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, (f"Command timed out after {timeout}s and was stopped. If it waits for "
                     "input or runs a server, run it in the background or pass a flag "
                     "that makes it exit.")
    out = (done.stdout + done.stderr).strip() or "(no output)"
    return done.returncode, f"exit code {done.returncode}\n{clip(out)}"


def _shell_tool(command: str) -> str:
    """The run_shell tool as the model calls it: the text only, sandboxed if SHELL_RUNNER is set."""
    return run_shell(command, timeout=60, runner=SHELL_RUNNER)[1]


IMPLEMENTATIONS = {"read_file": read_file, "write_file": write_file,
                   "edit_file": edit_file, "run_shell": _shell_tool}


def run_tool(call) -> dict:
    """Execute one tool_use block and return the matching tool_result block."""
    result = {"type": "tool_result", "tool_use_id": call.id}
    tool = IMPLEMENTATIONS.get(call.name)
    if tool is None:
        return result | {"content": f"Unknown tool {call.name!r}.", "is_error": True}
    try:
        result["content"] = tool(**call.input)
    except (ToolFailure, TypeError, OSError, UnicodeDecodeError) as exc:
        result.update(content=str(exc), is_error=True)
    return result


def result(call, content: str, error: bool = False) -> dict:
    """A tool_result block for a call the harness answers itself (Chapter 5)."""
    r = {"type": "tool_result", "tool_use_id": call.id, "content": content}
    return r | {"is_error": True} if error else r


execute = run_tool   # the name Chapter 4's with_hooks and Chapter 5's with_permissions wrap
