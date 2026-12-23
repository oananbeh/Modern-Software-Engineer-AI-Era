"""Read-only reports over StockRoom inventory (added in Chapter 2)."""
import sqlite3


def low_stock(conn: sqlite3.Connection, threshold: int) -> list[dict]:
    """Active products with fewer than `threshold` units available, fewest first."""
    sql = ("SELECT p.sku, p.name, s.available FROM products p "
           "JOIN stock s ON s.sku = p.sku "
           "WHERE p.active = 1 AND s.available < ? ORDER BY s.available, p.sku")
    return [dict(row) for row in conn.execute(sql, (threshold,))]
