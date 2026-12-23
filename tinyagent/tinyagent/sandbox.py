"""Run tinyagent's shell commands in a Linux sandbox (Chapter 5).

Uses unprivileged user, mount and network namespaces via util-linux `unshare`:
no network, the whole filesystem read-only except the repository, and /tmp
and the usual credential directories replaced by empty scratch directories. A teaching
sandbox, not a security product: see the chapter's Failure Modes.
"""
import os
import shutil
import subprocess
from pathlib import Path

from .tools import run_group

SETUP_FAILED = 125
SECRETS = [".ssh", ".aws", ".gnupg", ".kube", ".docker", ".config/gcloud", ".config/gh"]

SETUP = r"""
mount --bind "$SB_ROOT" "$SB_ROOT" || exit 125
for d in $SB_HIDE; do mount -t tmpfs -o size=64m tmpfs "$d" || exit 125; done
mount -o remount,bind,ro / || exit 125
cd "$SB_ROOT" || exit 125
exec sh -c "$SB_CMD"
"""


def sandbox_runner(root: Path, unshare: str | None = None):
    """Return a runner with subprocess.run's signature that sandboxes `sh -c CMD`."""
    unshare = unshare or shutil.which("unshare")
    root = root.resolve()
    hide = [d for d in [Path("/tmp")] + [Path.home() / s for s in SECRETS]
            if d.is_dir() and not root.is_relative_to(d)]

    def run(argv, env=None, **kw):
        if unshare is None or not Path(unshare).exists():
            return subprocess.CompletedProcess(argv, SETUP_FAILED, "",
                                               "sandbox unavailable: unshare not found; not run")
        assert argv[:2] == ["sh", "-c"], "the sandbox only runs shell commands"
        env = (env or os.environ) | {"SB_ROOT": str(root), "SB_CMD": argv[2],
                                     "SB_HIDE": " ".join(map(str, hide))}
        outer = [unshare, "--user", "--map-root-user", "--mount", "--net", "sh", "-c", SETUP]
        done = run_group(outer, env=env, **kw)
        if done.returncode and (done.stderr or "").startswith("unshare:"):
            done.returncode = SETUP_FAILED          # namespaces refused: nothing ran
        if done.returncode == SETUP_FAILED:
            done.stderr = "sandbox setup failed; command not run\n" + (done.stderr or "")
        return done
    return run
