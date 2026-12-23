"""Score reviewers against the seeded cases (Section 7.2.3)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
KEY = json.loads(Path("seeded/key.json").read_text())
WINDOW = 2                     # a finding within 2 lines of the defect counts as a hit


def ruff_s(tree: Path) -> list[int]:
    out = subprocess.run(["ruff", "check", "--select", "S", "--output-format=concise",
                          "orders/returns.py"], cwd=tree, capture_output=True, text=True).stdout
    return [int(m.group(1)) for m in re.finditer(r"returns\.py:(\d+):", out)]


def rules(tree: Path) -> list[int]:
    out = subprocess.run([sys.executable, "-m", "tools.rules"], cwd=tree,
                         capture_output=True, text=True).stdout
    return [int(m.group(1)) for m in re.finditer(r"orders/returns\.py:(\d+):", out)]


def stored(name: str) -> callable:
    """A reviewer whose findings were saved as JSON (a model's run, captured separately)."""
    data = json.loads(Path(f"replies/{name}.json").read_text())
    return lambda tree: data.get(tree.name, [])


REVIEWERS = {"ruff --select S": ruff_s, "tools/rules.py": rules}
REVIEWERS |= {f"model ({p.stem})": stored(p.stem) for p in Path("replies").glob("seeded-*.json")}

with tempfile.TemporaryDirectory() as tmp:
    trees = {}
    for case in KEY:
        tree = Path(tmp) / case
        shutil.copytree(REPO, tree, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        shutil.copy(f"seeded/cases/{case}/returns.py", tree / "orders" / "returns.py")
        trees[case] = tree
    hits_by = {}
    for label, review in REVIEWERS.items():
        hits, alarms, extra = [], 0, 0
        for case, k in KEY.items():
            lines = review(trees[case])
            if k["class"] is None:
                alarms += len(lines)
            elif any(abs(n - k["line"]) <= WINDOW for n in lines):
                hits.append(case)
                extra += sum(abs(n - k["line"]) > WINDOW for n in lines)
            else:
                extra += len(lines)
        hits_by[label] = set(hits)
        print(f"{label:<16} found {len(hits)}/8  false alarms on clean: {alarms}  "
              f"other findings: {extra}")
        print(f"{'':<16} {', '.join(hits) or '-'}")
missed = [c for c, k in KEY.items() if k["class"] and not any(c in h for h in hits_by.values())]
print(f"found by no reviewer: {', '.join(missed)}")
