"""StockRoom review rules that a program can check (Section 7.2.2)."""
import ast
import re
import sys
from pathlib import Path

RULES = [
    ("SR1", re.compile(r"\b(UPDATE|INSERT\s+INTO|DELETE\s+FROM)\s+stock\b", re.I),
     lambda p: not p.startswith("inventory/"),
     "writes the stock table outside inventory/; use release_stock or reserve_stock_atomic"),
    ("SR3", re.compile(r"price_cents\s+FROM\s+products", re.I),
     lambda p: p.startswith("orders/") and p != "orders/place.py",
     "reads the list price; what a customer paid is order_lines.line_cents"),
]
BROAD = {"Exception", "BaseException", "sqlite3.Error"}
# Not reviewed by these rules: tests, tooling, one-off scripts, and Chapter 2's planted anti-example.
SKIP = ("tests/", "tools/", "scripts/", ".", "wrapper_server.py")


def swallowed(handler: ast.ExceptHandler) -> bool:
    """A broad handler whose last statement turns the error into None or nothing."""
    broad = handler.type is None or ast.unparse(handler.type) in BROAD
    last = handler.body[-1]
    quiet = isinstance(last, ast.Pass) or (isinstance(last, ast.Return) and (
        last.value is None or (isinstance(last.value, ast.Constant) and last.value.value is None)))
    return broad and quiet


def check(root: Path) -> list[str]:
    found = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(SKIP):
            continue
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for rid, pattern, applies, msg in RULES:
                    if applies(rel) and pattern.search(node.value):
                        found.append(f"{rel}:{node.lineno}: {rid} {msg}")
            if isinstance(node, ast.ExceptHandler) and swallowed(node):
                found.append(f"{rel}:{node.lineno}: SR2 broad except returns None; "
                             "raise, or return a value the caller must handle")
    return sorted(found, key=lambda f: (f.split(':')[0], int(f.split(':')[1])))


if __name__ == "__main__":
    problems = check(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
    print("\n".join(problems) or "rules: no findings")
    sys.exit(1 if problems else 0)
