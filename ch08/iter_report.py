"""One row per iteration of a generated panel: how much changed, and what the checks say.

Each iteration's file replaces dashboard/src/panels/StockPanel.tsx in a fresh build.
'changed' counts lines added plus removed relative to the previous iteration.
"""
import difflib
from pathlib import Path

from compare_generated import acceptance, by_rule
from a11y_check import check
from token_lint import lint
import harness

ITERATIONS = [  # (label, request, file)
    ("i1", "initial panel from specs/dashboard.md", "iterations/i1_StockPanel.tsx"),
    ("i2", "add a CSV export button", "iterations/i2_StockPanel.tsx"),
    ("i3a", "add a 'low stock only' toggle", "iterations/i3a_StockPanel.tsx"),
    ("i3b", "same request, scoped brief + check in loop", "iterations/i3b_StockPanel.tsx"),
]


def changed(old: str, new: str) -> int:
    return sum(1 for line in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0)
               if line[:1] in "+-" and not line.startswith(("+++", "---")))


BASE = {"i2": "i1", "i3a": "i2", "i3b": "i2"}  # both i3 versions start from i2

if __name__ == "__main__":
    texts = {label: Path(f).read_text() for label, _, f in ITERATIONS}
    print(f"{'iter':5} {'changed':>7}  {'token_lint':14} {'a11y_check':12} acceptance")
    for label, request, f in ITERATIONS:
        base = texts[BASE[label]] if label in BASE else ""
        dist = harness.variant({"panels/StockPanel.tsx": Path(f)})
        print(f"{label:5} {changed(base, texts[label]):>7}  "
              f"{by_rule(lint(dist.parent / 'src'), r': (T\d)'):14} "
              f"{by_rule(check(dist), r'^(A\d)'):12} {acceptance(dist)}")
