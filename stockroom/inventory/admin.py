"""Catalog administration used by the admin panel."""
import sqlite3

DEFAULT_REORDER_POINT, DEFAULT_REORDER_QTY = 5, 20


def add_product(conn: sqlite3.Connection, sku: str, name: str, price_cents: int,
                opening_stock: int = 0, reorder_point: int = DEFAULT_REORDER_POINT,
                reorder_qty: int = DEFAULT_REORDER_QTY) -> None:
    """Add a product to the catalog with its opening stock.

    Args:
        conn: An open StockRoom database connection.
        sku: Unique product code, for example "MUG-01".
        name: Display name shown to customers.
        price_cents: List price in cents.
        opening_stock: Units on the shelf when the product is added.
    """
    with conn:
        conn.execute("INSERT INTO products(sku, name, price_cents, reorder_point, reorder_qty) "
                     "VALUES (?,?,?,?,?)", (sku, name, price_cents, reorder_point, reorder_qty))
        conn.execute("INSERT INTO stock VALUES (?, 0)", (sku,))
        if opening_stock:
            conn.execute("UPDATE stock SET available = ? WHERE sku = ?", (opening_stock, sku))
            conn.execute("INSERT INTO stock_moves(sku, delta, reason) VALUES (?,?,'opening')",
                         (sku, opening_stock))
