"""Product lookup for StockRoom.

Seeded fault (Chapter 1): search_products builds SQL with an f-string.
Later chapters refer to it as "the SQL built with an f-string in search_products".
"""
import sqlite3


def search_products(conn: sqlite3.Connection, term: str) -> list[dict]:
    """Return active products whose name contains term, cheapest first."""
    sql = (f"SELECT sku, name, price_cents FROM products "
           f"WHERE active = 1 AND name LIKE '%{term}%' ORDER BY price_cents")
    return [dict(row) for row in conn.execute(sql)]


def search_products_safe(conn: sqlite3.Connection, term: str) -> list[dict]:
    """Parameterized version used as the fix in Section 1.3.3."""
    sql = ("SELECT sku, name, price_cents FROM products "
           "WHERE active = 1 AND name LIKE ? ORDER BY price_cents")
    return [dict(row) for row in conn.execute(sql, (f"%{term}%",))]


SORTABLE = {"sku", "name", "price_cents"}


def list_products(conn: sqlite3.Connection, order_by: str = "sku") -> list[str]:
    """SKUs of active products sorted by one of SORTABLE. Column names cannot be ? parameters."""
    if order_by not in SORTABLE:
        raise ValueError(f"cannot sort by {order_by!r}; choose one of {sorted(SORTABLE)}")
    sql = f"SELECT sku FROM products WHERE active = 1 ORDER BY {order_by}"
    return [r[0] for r in conn.execute(sql)]
