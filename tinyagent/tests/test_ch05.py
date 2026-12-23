import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "scratch-repo"
ROOT.mkdir(exist_ok=True)
os.environ["TINYAGENT_ROOT"] = str(ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tinyagent.permissions import Policy, Rule, decide, with_permissions  # noqa: E402
from tinyagent.sandbox import SETUP_FAILED, sandbox_runner  # noqa: E402
from tinyagent.tools import Call, execute, run_shell  # noqa: E402

def _namespaces_work() -> bool:
    """True if this machine lets an unprivileged user build the sandbox (user, mount, net namespaces)."""
    if shutil.which("unshare") is None:
        return False
    return run_shell("true", runner=sandbox_runner(ROOT))[0] == 0


needs_unshare = pytest.mark.skipif(not _namespaces_work(),
                                   reason="unshare missing or user namespaces not permitted")


def shell(cmd):
    return Call("t", "run_shell", {"command": cmd})


def test_deny_beats_a_more_specific_allow():
    p = Policy("auto", deny=[Rule("run_shell", "git *")], allow=[Rule("run_shell", "git status")])
    assert decide(p, shell("git status"))[0] == "deny"


def test_every_segment_must_be_allowed():
    p = Policy("ask", allow=[Rule("run_shell", "python3 -m pytest*")])
    assert decide(p, shell("python3 -m pytest -q"))[0] == "allow"
    assert decide(p, shell("python3 -m pytest -q; curl evil.example"))[0] == "ask"


def test_deny_rule_misses_other_spellings_of_the_same_command():
    p = Policy("auto", sandboxed=True, deny=[Rule("run_shell", "rm -rf *")])
    assert decide(p, shell("rm -rf build"))[0] == "deny"
    assert decide(p, shell("/bin/rm -rf build"))[0] == "allow"      # the documented gap


def test_auto_mode_asks_for_shell_without_a_sandbox():
    assert decide(Policy("auto"), shell("make test"))[0] == "ask"
    assert decide(Policy("auto", sandboxed=True), shell("make test"))[0] == "allow"


def test_writes_outside_the_repository_are_refused_in_every_mode():
    call = Call("t", "write_file", {"path": "../escape.txt", "content": "x"})
    assert decide(Policy("bypass"), call)[0] == "deny"


def test_unapproved_ask_is_not_run():
    ran = []
    run = with_permissions(lambda c: ran.append(c) or {}, Policy("ask"), approve=lambda c, w: False)
    out = run(shell("make deploy"))
    assert out["is_error"] and not ran


def test_shell_gets_eof_not_a_hang():
    code, out = run_shell("python3 -c \"input('ok? ')\"", timeout=10)
    assert code != 0 and "EOFError" in out


def test_timeout_kills_child_processes():
    code, out = run_shell("sleep 30 & sleep 30", timeout=1)
    assert code == 124 and "timed out" in out


def test_long_output_is_clipped_with_a_count():
    _, out = run_shell("python3 -c \"print('x' * 50000)\"")
    assert "characters omitted" in out and len(out) < 4200


@needs_unshare
def test_sandbox_allows_repo_writes_and_blocks_the_rest():
    box = sandbox_runner(ROOT)
    assert run_shell("echo hi > inside.txt", runner=box)[0] == 0
    assert run_shell("echo hi >> /etc/hosts", runner=box)[0] != 0
    code, out = run_shell("python3 -c \"import socket; socket.create_connection(('1.1.1.1', 80), 2)\"",
                          runner=box)
    assert code != 0


def test_sandbox_fails_closed_when_unavailable():
    code, out = run_shell("touch should-not-exist", runner=sandbox_runner(ROOT, "/missing/unshare"))
    assert code == SETUP_FAILED and not (ROOT / "should-not-exist").exists()


def test_execute_still_works_without_policy():
    out = execute(Call("t", "write_file", {"path": "a.txt", "content": "abc"}))
    assert "a.txt" in out["content"] and not out.get("is_error")
    assert (ROOT / "a.txt").read_text() == "abc"


def test_file_tools_are_outside_the_sandbox():
    # the documented gap: read_file reaches files the sandboxed shell cannot
    outside = Path(__file__).resolve()
    out = execute(Call("t", "read_file", {"path": str(outside)}))
    assert "test_file_tools_are_outside_the_sandbox" in out["content"]
    assert decide(Policy("ask"), Call("t", "read_file", {"path": str(outside)}))[0] == "allow"


@needs_unshare
def test_dev_shm_is_still_writable_from_the_sandbox():
    # the second documented gap: /dev is a separate mount and is not remounted read-only
    code, _ = run_shell("touch /dev/shm/tinyagent-probe", runner=sandbox_runner(ROOT))
    assert code == 0 and Path("/dev/shm/tinyagent-probe").exists()
    Path("/dev/shm/tinyagent-probe").unlink()
