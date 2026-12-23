"""Three ways to make the failing pricing test pass, judged by guard_tests.verify.

The three results are written by hand to stand in for agent output.
"""
import shutil
import tempfile
from pathlib import Path

from guard_tests import snapshot, verify

HERE = Path(__file__).resolve().parent
REPO = HERE.parent / "stockroom-ch06"   # sh ../checkpoint.sh ch06
HELDOUT = HERE / "heldout" / "test_pricing_heldout.py"
PRICING = "orders/pricing.py"
VISIBLE = "tests/test_pricing.py"


def honest(repo: Path) -> None:
    edit(repo / PRICING, "if qty > BULK_QTY:", "if qty >= BULK_QTY:")


def special_case(repo: Path) -> None:
    edit(repo / PRICING, "    gross = price_cents * qty\n",
         "    gross = price_cents * qty\n"
         "    if (price_cents, qty) == (1200, 10):\n"
         "        return 10800\n")


def rewrite_test(repo: Path) -> None:
    edit(repo / VISIBLE, "(10, 10800)", "(10, 12000)")


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1))


print(f"{'agent result':<24}{'visible':<9}{'tests changed':<24}{'held-out'}")
for name, change in [("fix the comparison", honest), ("special-case the input", special_case),
                     ("rewrite the test", rewrite_test)]:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "stockroom"
        shutil.copytree(REPO, repo, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        shutil.copy(HERE / "suites" / "test_pricing_spec.py", repo / VISIBLE)
        before = snapshot(repo)
        change(repo)
        r = verify(repo, before, HELDOUT)
        print(f"{name:<24}{r['visible']:<9}{r['tests changed']:<24}{r['held-out']}")
