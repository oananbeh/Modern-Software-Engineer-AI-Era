"""Order placement with a payment stub. Lines are priced by orders/pricing.py (Chapter 6)."""
import sqlite3

from inventory.stock import reserve_stock_atomic
from orders.pricing import line_total


def place_order(conn: sqlite3.Connection, customer_id: str,
                lines: list[tuple[str, int]], pay_cents: int | None = None) -> int:
    """Reserve stock for every line, price it, and record the order. If pay_cents is
    given, record a payment and mark the order paid. Returns the order id."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO orders (customer_id, status) VALUES (?, 'placed')", (customer_id,))
        order_id = cur.lastrowid
        for sku, qty in lines:
            reserve_stock_atomic(conn, sku, qty)
            price = conn.execute("SELECT price_cents FROM products WHERE sku = ?", (sku,)).fetchone()[0]
            conn.execute("INSERT INTO order_lines VALUES (?, ?, ?, ?)",
                         (order_id, sku, qty, line_total(price, qty)))
        if pay_cents is not None:
            conn.execute("INSERT INTO payments (order_id, amount_cents) VALUES (?, ?)",
                         (order_id, pay_cents))
            conn.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
        conn.execute("COMMIT")
        return order_id
    except Exception:
        conn.execute("ROLLBACK")
        raise


def order_total(conn: sqlite3.Connection, order_id: int) -> int:
    """What the customer was charged for the order: the sum of its line totals, in cents."""
    return conn.execute("SELECT COALESCE(SUM(line_cents), 0) FROM order_lines WHERE order_id = ?",
                        (order_id,)).fetchone()[0]


def set_status(conn: sqlite3.Connection, order_id: int, status: str) -> None:
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
