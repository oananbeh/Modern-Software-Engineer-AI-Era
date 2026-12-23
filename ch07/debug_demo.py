"""From a stack trace to the cause, and three candidate fixes (Section 7.3.1)."""
import re
import sys
import traceback
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO))
import reorder_job                                   # noqa: E402
from inventory import admin                          # noqa: E402
from inventory.db import connect, seed               # noqa: E402

ORIGINAL = (admin.add_product, reorder_job.products_to_reorder, reorder_job.run)


def scenario():
    """Production-like state: a product added from the admin panel, and a tee running low."""
    conn = connect(":memory:")
    seed(conn)
    admin.add_product(conn, "BAG-04", "Canvas bag", 1800, opening_stock=2)
    conn.execute("UPDATE stock SET available = 1 WHERE sku = 'TEE-02'")
    return conn


def invariant(conn) -> list[str]:
    """Every active product has a reorder point, and each one below it has an open PO."""
    rows = conn.execute("""SELECT p.sku, p.reorder_point, s.available,
        EXISTS (SELECT 1 FROM purchase_orders o WHERE o.sku = p.sku AND o.status = 'open')
        FROM products p JOIN stock s USING (sku) WHERE p.active = 1""").fetchall()
    return [sku for sku, point, have, ordered in rows
            if point is None or (have < point and not ordered)]


# 1. Reproduce and read the trace
try:
    reorder_job.run(scenario())
except TypeError:
    frames = traceback.format_exc().replace(str(REPO) + "/", "").splitlines()
    print("\n".join(frames[-4:]))

# 2. Follow the None back to whoever wrote it
conn = scenario()
nulls = [r[0] for r in conn.execute("SELECT sku FROM products WHERE reorder_point IS NULL")]
print(f"\nrows with reorder_point NULL: {nulls}")
for path in sorted(REPO.rglob("*.py")):
    if path.relative_to(REPO).parts[0] in ("tests", "scripts"):   # application code only
        continue
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if m := re.search(r"INSERT INTO products\s*\(([^)]*)\)", line):
            missing = "" if "reorder_point" in m.group(1) else "   <- sets no reorder_point"
            print(f"{path.relative_to(REPO)}:{n}: INSERT INTO products({m.group(1)}){missing}")


# 3. Three candidate fixes
def fix_guard(conn):          # skip products with no threshold
    rows = conn.execute("""SELECT p.sku, p.reorder_point, p.reorder_qty, s.available
        FROM products p JOIN stock s USING (sku) WHERE p.active = 1 AND NOT EXISTS (
            SELECT 1 FROM purchase_orders o WHERE o.sku = p.sku AND o.status = 'open')
        ORDER BY p.sku""").fetchall()
    return [(sku, qty) for sku, point, qty, have in rows if point is not None and have < point]


def fix_catch(conn):          # keep the job alive
    try:
        return ORIGINAL[2](conn)
    except TypeError as e:
        print(f"    reorder_job: skipped tonight's run: {e}")
        return []


DEFAULT_POINT, DEFAULT_QTY = 5, 20


def fix_origin(conn, sku, name, price_cents, opening_stock=0,
               reorder_point=DEFAULT_POINT, reorder_qty=DEFAULT_QTY):
    ORIGINAL[0](conn, sku, name, price_cents, opening_stock)
    with conn:
        conn.execute("UPDATE products SET reorder_point = ?, reorder_qty = ? WHERE sku = ?",
                     (reorder_point, reorder_qty, sku))


def repair(conn):             # one-off data fix for rows written before fix_origin
    with conn:
        conn.execute("UPDATE products SET reorder_point = ?, reorder_qty = ? "
                     "WHERE reorder_point IS NULL", (DEFAULT_POINT, DEFAULT_QTY))


CANDIDATES = {
    "none": {},
    "guard the comparison": {"products_to_reorder": fix_guard},
    "catch the TypeError": {"run": fix_catch},
    "fix add_product + repair": {"add_product": fix_origin, "repair": True},
}
print(f"\n{'fix':<26} {'job completes':<14} {'POs opened':<20} invariant")
for label, patch in CANDIDATES.items():
    admin.add_product, reorder_job.products_to_reorder, reorder_job.run = ORIGINAL
    admin.add_product = patch.get("add_product", admin.add_product)
    reorder_job.products_to_reorder = patch.get("products_to_reorder",
                                                reorder_job.products_to_reorder)
    run = patch.get("run", reorder_job.run)
    conn = scenario()
    if patch.get("repair"):
        repair(conn)
    try:
        opened, done = run(conn), "yes"
    except TypeError:
        opened, done = [], "no (TypeError)"
    bad = invariant(conn)
    print(f"{label:<26} {done:<14} {', '.join(opened) or '-':<20} "
          f"{'holds' if not bad else 'fails for ' + ', '.join(bad)}")
