"""Order lookup and password-reset tokens (Chapter 6)."""
import secrets
import sqlite3


class NotFound(KeyError):
    """Raised both for missing orders and for orders the customer does not own."""


def get_order(conn: sqlite3.Connection, customer: str, order_id: int) -> dict:
    """Return the customer's order with its lines."""
    row = conn.execute("SELECT id, customer_id FROM orders WHERE id = ? AND customer_id = ?",
                       (order_id, customer)).fetchone()
    if row is None:
        raise NotFound(f"no order {order_id}")
    lines = conn.execute("SELECT sku, qty FROM order_lines WHERE order_id = ?",
                         (order_id,)).fetchall()
    return {"id": row[0], "customer": row[1], "lines": [tuple(line) for line in lines]}


def make_reset_token() -> str:
    return secrets.token_urlsafe(32)
