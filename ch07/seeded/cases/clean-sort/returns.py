"""Customer returns of delivered orders (specs/returns.md)."""
import sqlite3

from inventory.stock import release_stock


def return_line(conn: sqlite3.Connection, order_id: int, customer: str,
                sku: str, qty: int) -> int:
    """Return qty units of sku from a delivered order. Returns the refund in cents."""
    if qty < 1:
        raise ValueError("qty must be at least 1")
    conn.execute("BEGIN IMMEDIATE")              # one writer at a time: check and write together
    try:
        order = conn.execute("SELECT customer_id, status FROM orders WHERE id = ?",
                             (order_id,)).fetchone()
        if order is None or order[0] != customer:
            raise PermissionError(f"no order {order_id}")
        if order[1] != "delivered":
            raise ValueError("only delivered orders can be returned")
        line = conn.execute("SELECT qty, line_cents FROM order_lines WHERE order_id = ? AND sku = ?",
                            (order_id, sku)).fetchone()
        if line is None:
            raise ValueError(f"order {order_id} has no line for {sku}")
        ordered, paid = line
        (done,) = conn.execute("SELECT COALESCE(SUM(qty), 0) FROM returns "
                               "WHERE order_id = ? AND sku = ?", (order_id, sku)).fetchone()
        if done + qty > ordered:
            raise ValueError(f"cannot return {qty} x {sku}: {ordered - done} left to return")
        refund = paid * qty // ordered
        release_stock(conn, sku, qty, reason="return")
        conn.execute("INSERT INTO returns(order_id, sku, qty, refund_cents) VALUES (?,?,?,?)",
                     (order_id, sku, qty, refund))
        conn.execute("COMMIT")
        return refund
    except Exception:
        conn.execute("ROLLBACK")
        raise


SORTABLE = {"id", "sku", "qty"}


def list_returns(conn: sqlite3.Connection, order_by: str = "id") -> list[tuple]:
    if order_by not in SORTABLE:
        raise ValueError(f"cannot sort by {order_by!r}")
    return conn.execute(f"SELECT id, sku, qty FROM returns ORDER BY {order_by}").fetchall()
