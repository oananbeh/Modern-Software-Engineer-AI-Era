"""Nightly job: open a purchase order for every active product below its reorder point."""
import sqlite3
import sys

from inventory.db import connect


def products_to_reorder(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    rows = conn.execute("""
        SELECT p.sku, p.reorder_point, p.reorder_qty, s.available
        FROM products p JOIN stock s USING (sku)
        WHERE p.active = 1 AND NOT EXISTS (
            SELECT 1 FROM purchase_orders o WHERE o.sku = p.sku AND o.status = 'open')
        ORDER BY p.sku""").fetchall()
    return [(sku, qty) for sku, point, qty, have in rows if have < point]


def run(conn: sqlite3.Connection) -> list[str]:
    due = products_to_reorder(conn)
    with conn:
        conn.executemany("INSERT INTO purchase_orders(sku, qty, status) VALUES (?, ?, 'open')",
                         due)
    return [sku for sku, _ in due]


if __name__ == "__main__":
    print("opened purchase orders for:", ", ".join(run(connect(sys.argv[1]))) or "nothing")
