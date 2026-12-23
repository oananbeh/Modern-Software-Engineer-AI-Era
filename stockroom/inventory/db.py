"""SQLite storage for StockRoom. The schema is the ordered list of files in migrations/.

Chapters 1 to 7 kept the schema in a string here. Chapter 8 moved it into numbered
migration files, which connect() applies in order, so a database built by this module
and a database built by a deployment have the same tables.
Connections are in autocommit mode (isolation_level=None): a single statement commits
by itself, and multi-statement work opens a transaction with BEGIN IMMEDIATE.
"""
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def migrate(conn: sqlite3.Connection, folder: Path = MIGRATIONS) -> list[str]:
    """Apply every migration not yet recorded in schema_version, in file-name order."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)")
    done = {r[0] for r in conn.execute("SELECT name FROM schema_version")}
    applied = []
    for f in sorted(Path(folder).glob("*.sql")):
        if f.name not in done:
            conn.executescript(f.read_text())
            conn.execute("INSERT INTO schema_version VALUES (?)", (f.name,))
            applied.append(f.name)
    return applied


def connect(path: str | Path = ":memory:", migrations: Path | None = MIGRATIONS) -> sqlite3.Connection:
    """Open a database and bring its schema up to date. migrations=None skips that step."""
    conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    if migrations is not None:
        migrate(conn, migrations)
    return conn


def seed(conn: sqlite3.Connection) -> None:
    rows = [("MUG-01", "Enamel mug", 1200, 1, 5, 20, 5),
            ("TEE-02", "Logo tee", 2400, 1, 3, 10, 12),
            ("CAP-03", "Old cap (discontinued)", 900, 0, 2, 10, 0)]
    for sku, name, price, active, point, reorder, qty in rows:
        conn.execute("INSERT INTO products (sku, name, price_cents, active, reorder_point, reorder_qty) "
                     "VALUES (?, ?, ?, ?, ?, ?)", (sku, name, price, active, point, reorder))
        conn.execute("INSERT INTO stock VALUES (?, ?)", (sku, qty))
        if qty:
            conn.execute("INSERT INTO stock_moves (sku, delta, reason) VALUES (?, ?, 'opening')",
                         (sku, qty))
    # Three past orders (Chapter 6). Their stock left the shelf before the counts above.
    conn.executemany("INSERT INTO orders (id, customer_id, status) VALUES (?, ?, ?)",
                     [(1, "ana", "delivered"), (2, "ben", "delivered"), (3, "ana", "paid")])
    conn.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)", [
        (1, "MUG-01", 2, 2400),
        (2, "MUG-01", 12, 12960),   # 12 x 1200 = 14400, less the 10% bulk discount
        (3, "TEE-02", 1, 2400),
    ])


CATALOG = [  # sku, name, price_cents, reorder_point, available
    ("MUG-01", "Stoneware mug", 1200, 10, 42),
    ("TEE-02", "Logo tee", 1800, 8, 3),
    ("CAP-03", "Canvas cap", 1500, 6, 14),
    ("BAG-04", "Canvas bag", 2500, 5, 2),
    ("NB-05", "Dot-grid notebook", 900, 12, 30),
    ("PEN-06", "Gel pen, black", 250, 25, 0),
    ("BTL-07", "Steel bottle", 2200, 6, 9),
    ("STK-08", "Sticker sheet", 400, 20, 55),
]


def seed_demo(conn: sqlite3.Connection) -> None:
    """The dashboard's demo data (Chapter 8): eight products, three orders, two purchase
    orders, and one user per role. seed() above stays the small data set the tests use."""
    for sku, name, price, point, have in CATALOG:
        conn.execute("INSERT INTO products (sku, name, price_cents, reorder_point, reorder_qty) "
                     "VALUES (?, ?, ?, ?, 20)", (sku, name, price, point))
        conn.execute("INSERT INTO stock VALUES (?, ?)", (sku, have))
        if have:
            conn.execute("INSERT INTO stock_moves (sku, delta, reason) VALUES (?, ?, 'opening')",
                         (sku, have))
    orders = [(1, "ana", "delivered", "2026-11-08T10:12:00Z", [("MUG-01", 12, 12960)]),
              (2, "bo", "paid", "2026-11-09T16:40:00Z", [("TEE-02", 2, 3600), ("STK-08", 3, 1200)]),
              (3, "cy", "placed", "2026-11-10T09:05:00Z", [("BAG-04", 1, 2500)])]
    for oid, customer, status, at, lines in orders:
        conn.execute("INSERT INTO orders (id, customer_id, status, created_at) VALUES (?, ?, ?, ?)",
                     (oid, customer, status, at))
        conn.executemany("INSERT INTO order_lines VALUES (?, ?, ?, ?)",
                         [(oid, s, q, c) for s, q, c in lines])
    conn.executemany(
        "INSERT INTO purchase_orders (sku, qty, unit_cost_cents, created_at) VALUES (?, ?, ?, ?)",
        [("PEN-06", 100, 95, "2026-11-10T02:00:00Z"), ("TEE-02", 40, 710, "2026-11-10T02:00:00Z")])
    conn.executemany("INSERT INTO users VALUES (?, ?, ?)",
                     [("tok-staff-1", "Dee", "staff"), ("tok-manager-1", "Mo", "manager")])


def fresh(path: str | Path = ":memory:") -> sqlite3.Connection:
    """A migrated database holding the dashboard's demo data."""
    conn = connect(path)
    seed_demo(conn)
    return conn
