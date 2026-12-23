"""Two delegated branches, each green in its own worktree, merged into a third.

The edits stand in for two agents' work; they are written by hand, not by a model.
    python3 parallel_demo.py
"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1] / "stockroom-ch05"   # sh ../checkpoint.sh ch05
TREES = REPO / ".worktrees"
GIT = ["git", "-c", "user.name=agent", "-c", "user.email=agent@example.com"]

CANCEL = '''from inventory.stock import release_stock


def cancel_lines(conn, order_id):
    for sku, qty in conn.execute("SELECT sku, qty FROM order_lines WHERE order_id = ?", (order_id,)):
        release_stock(conn, sku, qty)
'''
CANCEL_TEST = '''from inventory.stock import available
from orders.cancel_lines import cancel_lines
from orders.place import place_order


def test_cancel_lines_returns_stock(db):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 2)])
    cancel_lines(conn, oid)
    assert available(conn, "MUG-01") == 5
'''


WHEN = {"GIT_AUTHOR_DATE": "2026-11-09T16:00:00+00:00",      # fixed dates: the same commit ids
        "GIT_COMMITTER_DATE": "2026-11-09T16:00:00+00:00"}   # on every run


def git(cwd: Path, *args: str) -> str:
    return subprocess.run([*GIT, *args], cwd=cwd, env=os.environ | WHEN, capture_output=True,
                          text=True, check=True).stdout


def rename(tree: Path) -> None:      # agent A: rename release_stock everywhere it is used on main
    for f in [*tree.glob("inventory/*.py"), *tree.glob("orders/*.py"), *tree.glob("tests/*.py")]:
        if "release_stock" in f.read_text():
            f.write_text(f.read_text().replace("release_stock", "return_units"))


def cancel(tree: Path) -> None:      # agent B: new code that calls release_stock
    (tree / "orders/cancel_lines.py").write_text(CANCEL)
    (tree / "tests/test_cancel_lines.py").write_text(CANCEL_TEST)


def check(tree: Path) -> str:
    done = subprocess.run([sys.executable, "-m", "tools.check"], cwd=tree,
                          capture_output=True, text=True)
    lines = done.stdout.strip().splitlines()
    if done.returncode == 0:
        return lines[-1]
    failed = next(x for x in lines if "FAILED" in x).split()[0]
    cause = next(x.strip().lstrip("E").strip() for x in lines if "Error:" in x)
    return f"{failed} failed: {cause[:70]}"


def work(name: str, edit) -> str:
    tree = TREES / name
    git(REPO, "worktree", "add", "-q", "-b", f"agent/{name}", str(tree), "main")
    edit(tree)
    git(tree, "add", "-A")
    git(tree, "commit", "-qm", name)
    return f"{name:<10} {check(tree)}"


def integrate(branches: list[str]) -> str:
    tree = TREES / "integration"
    git(REPO, "worktree", "add", "-q", "--detach", str(tree), "main")
    for b in branches:
        git(tree, "merge", "--no-edit", "-q", b)      # raises on a textual conflict
    return f"{'merged':<10} {check(tree)}"


if __name__ == "__main__":
    if not (REPO / ".git").exists():
        sys.exit("run: sh ../checkpoint.sh ch05")
    with ThreadPoolExecutor() as pool:                 # the two agents run at the same time
        for line in pool.map(lambda t: work(*t), [("rename", rename), ("cancel", cancel)]):
            print(line)
    print(git(REPO, "worktree", "list").replace(str(REPO), "."), end="")
    print(integrate(["agent/rename", "agent/cancel"]))
    for t in ["rename", "cancel", "integration"]:       # clean up
        git(REPO, "worktree", "remove", "--force", str(TREES / t))
    for b in ["agent/rename", "agent/cancel"]:
        git(REPO, "branch", "-D", b)
    shutil.rmtree(TREES, ignore_errors=True)
