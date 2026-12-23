"""Generate, run, keep: choose among candidate implementations by executing tests (Listing 1.5).

The two candidates are hand-written stand-ins for model samples. In Chapter 2,
tinyagent replaces CANDIDATES with real samples from a model.
"""
import sys
import types

sys.path.insert(0, "../stockroom-ch05")   # sh ../checkpoint.sh ch05
from inventory.db import connect, seed  # noqa: E402

CANDIDATES = {
    "sample_a": '''
def search_products(conn, term):
    sql = f"SELECT sku FROM products WHERE active = 1 AND name LIKE '%{term}%'"
    return [r["sku"] for r in conn.execute(sql)]
''',
    "sample_b": '''
def search_products(conn, term):
    sql = "SELECT sku FROM products WHERE active = 1 AND name LIKE ?"
    return [r["sku"] for r in conn.execute(sql, (f"%{term}%",))]
''',
}


def check(fn) -> list[str]:
    conn = connect()
    seed(conn)
    failures = []
    if fn(conn, "mug") != ["MUG-01"]:
        failures.append("plain search")
    if fn(conn, "zzz' OR active = 0 OR name LIKE '") != []:
        failures.append("quote in search term")
    return failures


for name, src in CANDIDATES.items():
    module = types.ModuleType(name)
    exec(src, module.__dict__)
    failures = check(module.search_products)
    print(f"{name}: {'PASS' if not failures else 'FAIL ' + ', '.join(failures)}")
