"""Order cancellation, implemented against specs/cancel-order.md."""
import sqlite3
from dataclasses import dataclass

from inventory.stock import release_stock


class NotCancellable(Exception):
    pass


@dataclass(frozen=True)
class CancelResult:
    order_id: int
    released: dict[str, int]
    refunded: bool
    already_cancelled: bool = False


def cancel_order(conn: sqlite3.Connection, order_id: int,
                 actor_id: str, actor_is_admin: bool = False) -> CancelResult:
    conn.execute("BEGIN IMMEDIATE")              # one writer at a time (AC-7)
    try:
        row = conn.execute("SELECT customer_id, status FROM orders WHERE id = ?",
                           (order_id,)).fetchone()
        if row is None:
            raise KeyError(order_id)                                  # AC-6
        owner, status = row
        if owner != actor_id and not actor_is_admin:
            raise PermissionError("only the customer or an admin may cancel")  # AC-5
        if status == "cancelled":
            conn.execute("COMMIT")
            return CancelResult(order_id, {}, False, already_cancelled=True)  # AC-4
        if status == "shipped":
            raise NotCancellable(order_id)                            # AC-3
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        released = {}
        for sku, qty in conn.execute(
                "SELECT sku, qty FROM order_lines WHERE order_id = ?", (order_id,)).fetchall():
            release_stock(conn, sku, qty)                             # AC-1
            released[sku] = released.get(sku, 0) + qty
        refunded = conn.execute(
            "UPDATE payments SET refunded = 1 WHERE order_id = ? AND refunded = 0",
            (order_id,)).rowcount == 1                                # AC-2
        conn.execute("COMMIT")
        return CancelResult(order_id, released, refunded)
    except Exception:
        conn.execute("ROLLBACK")                                      # AC-8
        raise
