"""How much a failing test run costs in context, and what its key line says.

Runs one failing StockRoom test under three pytest output settings, with the
one-argument OutOfStock from Chapter 1 and with this chapter's version.
    python3 error_feedback.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAILING_TEST = '''from orders.place import place_order


def test_order_with_repeated_sku(db):
    conn, _ = db
    oid = place_order(conn, "ana", [("MUG-01", 3), ("MUG-01", 3)])
    assert oid > 0
'''
OLD_CLASS = '''class OutOfStock(Exception):
    def __init__(self, sku, requested=None, available=None):
        super().__init__(sku)
'''
FLAGS = {"pytest defaults": [], "-q -x --tb=short": ["-q", "-x", "--tb=short"],
         "-q -x --tb=line": ["-q", "-x", "--tb=line"]}


def variant(old_message: bool) -> Path:
    d = Path(tempfile.mkdtemp(prefix="feedback-", dir=HERE))
    shutil.copytree(HERE.parent / "stockroom-ch05", d, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".git", "__pycache__"))
    (d / "tests/test_repeat.py").write_text(FAILING_TEST)
    if old_message:
        stock = d / "inventory/stock.py"
        src = stock.read_text()
        start, end = src.index("class OutOfStock"), src.index("def available")
        stock.write_text(src[:start] + OLD_CLASS + "\n\n" + src[end:])
    return d


print(f"{'message':<9}{'pytest flags':<20}{'chars':>7}{'~tokens':>9}  key line")
for old in (True, False):
    tree = variant(old)
    for label, flags in FLAGS.items():
        out = subprocess.run([sys.executable, "-m", "pytest", *flags, "tests/test_repeat.py"],
                             cwd=tree, capture_output=True, text=True).stdout
        key = next((ln for ln in out.splitlines() if re.search(r"OutOfStock: ", ln)), "")
        key = re.sub(r"^E\s+|^\S+:\d+: ", "", key.strip())[:66]
        print(f"{'Ch. 1' if old else 'Ch. 5':<9}{label:<20}{len(out):>7}{len(out) // 4:>9}  {key}")
    shutil.rmtree(tree)
