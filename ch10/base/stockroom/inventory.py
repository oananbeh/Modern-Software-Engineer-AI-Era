"""StockRoom inventory queries (Chapter 10 baseline)."""
import sqlite3


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.executescript(
        "CREATE TABLE IF NOT EXISTS products("
        " sku TEXT PRIMARY KEY, name TEXT NOT NULL,"
        " stock INTEGER NOT NULL, reorder_point INTEGER)"
    )
    return conn


def search_products(conn, term):
    # Seeded defect from Chapter 1: SQL built with an f-string.
    sql = f"SELECT sku, name FROM products WHERE name LIKE '%{term}%' ORDER BY sku"
    return conn.execute(sql).fetchall()


DEFAULT_REORDER_POINT = 10


def low_stock(conn):
    """Products at or below their reorder point; NULL means the default."""
    rows = conn.execute(
        "SELECT sku FROM products WHERE stock <= reorder_point ORDER BY sku"
    ).fetchall()
    return [sku for (sku,) in rows]
