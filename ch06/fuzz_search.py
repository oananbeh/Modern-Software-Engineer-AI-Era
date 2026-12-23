"""Differential fuzzing of search_products against a plain-Python reference.

usage: python3 fuzz_search.py [shipped|parameterized] [N]
"""
import random
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "stockroom-ch06"))   # sh ../checkpoint.sh ch06
from inventory import products  # noqa: E402
from inventory.db import connect, seed  # noqa: E402

PIECES = ["mug", "cap", "'", "%", "_", " OR ", "1=1", " --", "a"]   # a small dictionary


def shipped(conn, term):
    """search_products as shipped, reduced to the SKUs it returns, in SKU order."""
    return sorted(p["sku"] for p in products.search_products(conn, term))


def parameterized(conn, term):
    """Chapter 1's fix: the term is a ? parameter."""
    rows = conn.execute("SELECT sku FROM products WHERE active = 1 AND name LIKE ? ORDER BY sku",
                        (f"%{term}%",))
    return [r[0] for r in rows]


def reference(conn, term):
    """What the spec says: active products whose name contains term, ignoring case."""
    rows = conn.execute("SELECT sku, name FROM products WHERE active = 1 ORDER BY sku")
    return [sku for sku, name in rows if term.lower() in name.lower()]


def main(which="shipped", n="2000"):
    search = shipped if which == "shipped" else parameterized
    conn = connect(":memory:")
    seed(conn)
    rng = random.Random(6)
    first = {}
    for i in range(int(n)):
        term = "".join(rng.choice(PIECES) for _ in range(rng.randint(1, 4)))
        try:
            got = search(conn, term)
            if "CAP-03" in got:                       # the one inactive product
                kind = "inactive product returned"
            elif got != reference(conn, term):
                kind = "wrong rows"
            else:
                kind = None
        except sqlite3.Error as e:
            kind = f"sqlite3.{type(e).__name__}"
        if kind and kind not in first:
            first[kind] = (i, term)
    print(f"{which}: {n} inputs")
    for kind, (i, term) in first.items():
        print(f"  {kind:<26} first at input {i:>4}: {term!r}")
    if not first:
        print("  no differences from the reference")


if __name__ == "__main__":
    main(*sys.argv[1:])
