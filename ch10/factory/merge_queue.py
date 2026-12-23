"""Four agent branches, one StockRoom repository, two ways to merge them.

Branches are built with real Git and checked with pytest. The changes were
written by hand for this chapter in the form agent runs leave them.
"""
import shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evals"))
from candidates import CANDIDATES          # noqa: E402

BRANCHES = {   # name: (declared scope, {path: (old, new) edit or full text})
    "agent/rename-low-stock": ({"stockroom/inventory.py", "tests/test_inventory.py"}, {
        "stockroom/inventory.py": ("def low_stock(conn):", "def below_reorder_point(conn):"),
        "tests/test_inventory.py": ("low_stock", "below_reorder_point")}),
    "agent/reorder-report": ({"stockroom/report.py", "tests/test_report.py"}, {
        "stockroom/report.py": "from stockroom.inventory import low_stock\n\n\n"
                               "def reorder_report(conn):\n"
                               "    return \"\\n\".join(f\"REORDER {s}\" for s in low_stock(conn))\n",
        "tests/test_report.py": "from stockroom.inventory import connect\nfrom stockroom.report import reorder_report\n\n\n"
                                "def test_report_lists_low_items():\n    conn = connect()\n"
                                "    conn.execute(\"INSERT INTO products VALUES ('Z9', 'Hinge', 1, 5)\")\n"
                                "    assert reorder_report(conn) == \"REORDER Z9\"\n"}),
    "agent/save20": ({"stockroom/pricing.py"}, {
        "stockroom/pricing.py": ('RATES = {"SAVE10": 10}', 'RATES = {"SAVE10": 10, "SAVE20": 20}')}),
    "agent/welcome5": ({"stockroom/pricing.py"}, {
        "stockroom/pricing.py": ('RATES = {"SAVE10": 10}', 'RATES = {"SAVE10": 10, "WELCOME5": 5}')}),
}


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)


def tests_pass(repo):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                       cwd=repo, capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode == 0, (r.stdout.strip().splitlines() or ["?"])[-1]


def make_repo():
    repo = Path(tempfile.mkdtemp(prefix="factory-"))
    shutil.copytree(HERE.parent / "base", repo, dirs_exist_ok=True)
    for task, cand in [("fix-search-injection", "parameterized"), ("add-discount", "half-up")]:
        for rel, text in CANDIDATES[task][cand].items():
            (repo / rel).write_text(text)
    inv = repo / "stockroom/inventory.py"      # the coalesce fix, on top of the search fix
    inv.write_text(inv.read_text().replace(
        '"SELECT sku FROM products WHERE stock <= reorder_point ORDER BY sku"',
        '"SELECT sku FROM products WHERE stock <= COALESCE(reorder_point, ?) ORDER BY sku",\n'
        '        (DEFAULT_REORDER_POINT,)'))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "-c", "user.email=ci@stockroom.test", "-c", "user.name=ci", "commit", "-q", "--allow-empty", "-m", "root")
    git(repo, "add", "-A")
    git(repo, "-c", "user.email=ci@stockroom.test", "-c", "user.name=ci", "commit", "-q", "-m", "main at 1.9.0")
    for name, (_, edits) in BRANCHES.items():
        git(repo, "checkout", "-q", "-b", name, "main")
        for rel, change in edits.items():
            p = repo / rel
            p.write_text(p.read_text().replace(*change) if isinstance(change, tuple) else change)
        git(repo, "add", "-A")
        git(repo, "-c", "user.email=agent@stockroom.test", "-c", "user.name=agent", "commit", "-q", "-m", name)
        ok, summary = tests_pass(repo)
        print(f"{name:24} own CI on main: {'pass' if ok else 'FAIL'} ({summary})")
    git(repo, "checkout", "-q", "main")
    return repo


def merge(repo, branch):
    r = git(repo, "-c", "user.email=ci@stockroom.test", "-c", "user.name=ci",
            "merge", "-q", "--no-ff", "-m", f"merge {branch}", branch, check=False)
    if r.returncode:
        git(repo, "merge", "--abort", check=False)
        return False
    return True


def overlaps():
    names = list(BRANCHES)
    return [(a, b, sorted(BRANCHES[a][0] & BRANCHES[b][0]))
            for i, a in enumerate(names) for b in names[i + 1:] if BRANCHES[a][0] & BRANCHES[b][0]]


if __name__ == "__main__":
    print("declared-scope overlaps before work starts:", overlaps() or "none")
    repo = make_repo()
    start = git(repo, "rev-parse", "main").stdout.strip()

    print("\nStrategy 1: merge each branch whose own CI passed")
    for b in BRANCHES:
        print(f"  {b:24} {'merged' if merge(repo, b) else 'textual conflict, skipped'}")
    print("  main afterwards:", "pass" if tests_pass(repo)[0] else "BROKEN", f"({tests_pass(repo)[1]})")

    git(repo, "reset", "-q", "--hard", start)
    print("\nStrategy 2: merge queue (test main + branches ahead + this branch)")
    for b in BRANCHES:
        git(repo, "checkout", "-q", "-b", "queue/tmp", "main")
        if not merge(repo, b):
            verdict = "ejected: textual conflict"
        else:
            ok, summary = tests_pass(repo)
            verdict = "merged" if ok else f"ejected: {summary}"
            if ok:
                git(repo, "checkout", "-q", "main")
                git(repo, "merge", "-q", "--ff-only", "queue/tmp")
        git(repo, "checkout", "-q", "main")
        git(repo, "branch", "-q", "-D", "queue/tmp")
        print(f"  {b:24} {verdict}")
    print("  main afterwards:", "pass" if tests_pass(repo)[0] else "BROKEN", f"({tests_pass(repo)[1]})")
    shutil.rmtree(repo)
