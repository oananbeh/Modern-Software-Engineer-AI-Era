"""Hand-written stand-in for an agent's first draft of cancel_order, produced from the
one-line request "add order cancellation that returns stock". Not model output.
Kept beside the real module so the acceptance tests can be run against it."""
import sqlite3

from inventory.stock import release_stock
from orders.cancel import CancelResult, NotCancellable


def cancel_order(conn: sqlite3.Connection, order_id: int,
                 actor_id: str, actor_is_admin: bool = False) -> CancelResult:
    row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise KeyError(order_id)
    if row[0] == "shipped":
        raise NotCancellable(order_id)
    released = {}
    for sku, qty in conn.execute(
            "SELECT sku, qty FROM order_lines WHERE order_id = ?", (order_id,)).fetchall():
        release_stock(conn, sku, qty)
        released[sku] = qty
    conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
    conn.execute("UPDATE payments SET refunded = 1 WHERE order_id = ?", (order_id,))
    return CancelResult(order_id, released, True)
