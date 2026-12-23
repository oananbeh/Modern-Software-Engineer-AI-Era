"""Run a branch's own tests, then the spec tests written during review (7.1.1)."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

repo, branch, suite = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve()


def pytest(tree: Path, *paths: str) -> str:
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "--tb=line", "--no-header",
                          *paths], cwd=tree, capture_output=True, text=True).stdout
    lines = [ln for ln in out.splitlines() if ln.strip()]
    fails = [ln.split(" - ")[0].split("::")[-1] for ln in lines if ln.startswith("FAILED")]
    return lines[-1] + "".join(f"\n    failed: {f}" for f in fails)


with tempfile.TemporaryDirectory() as tmp:
    tree = Path(tmp) / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "--detach", str(tree), branch],
                   cwd=repo, check=True)
    try:
        print("branch tests:", pytest(tree, "tests/test_returns.py"))
        shutil.copy(suite, tree / "tests" / suite.name)
        print("spec tests:  ", pytest(tree, f"tests/{suite.name}"))
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=repo, check=True)
