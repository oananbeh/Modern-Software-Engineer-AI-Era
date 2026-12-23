"""Stock reservations for StockRoom.

Seeded fault (Chapter 1): reserve_stock reads, checks, then writes in separate
statements. Two concurrent callers can both pass the check and oversell.
Later chapters refer to it as "the race in reserve_stock".

reserve_stock_atomic and release_stock can run on their own or inside a caller's
BEGIN IMMEDIATE transaction (Chapter 3). From Chapter 7 on, every change to
stock.available made here is also written to stock_moves, and ledger_mismatches
reports any product whose count and recorded moves disagree.
"""
import sqlite3


class OutOfStock(Exception):
    """A reservation asked for more units than are available."""

    def __init__(self, sku: str, requested: int, available: int):
        self.sku, self.requested, self.available = sku, requested, available
        super().__init__(
            f"cannot reserve {requested} x {sku}: {available} available. "
            f"Lower the quantity to at most {available}, or restock {sku} first."
        )


def available(conn: sqlite3.Connection, sku: str) -> int:
    """Units of sku in stock. Raises KeyError for an unknown sku."""
    return _get_available(conn, sku)


def _get_available(conn: sqlite3.Connection, sku: str) -> int:
    row = conn.execute("SELECT available FROM stock WHERE sku = ?", (sku,)).fetchone()
    if row is None:
        raise KeyError(sku)
    return row["available"]


def _record(conn: sqlite3.Connection, sku: str, delta: int, reason: str) -> None:
    conn.execute("INSERT INTO stock_moves (sku, delta, reason) VALUES (?, ?, ?)", (sku, delta, reason))


def reserve_stock(conn: sqlite3.Connection, sku: str, qty: int) -> int:
    """Reserve qty units of sku and return the units left."""
    if qty <= 0:
        raise ValueError("qty must be positive")
    available = _get_available(conn, sku)
    if available < qty:
        raise OutOfStock(sku, qty, available)  # Chapter 1 printed OutOfStock(sku); see Chapter 5
    left = available - qty
    conn.execute("UPDATE stock SET available = ? WHERE sku = ?", (left, sku))
    _record(conn, sku, -qty, "reserve")
    conn.commit()
    return left


def reserve_stock_atomic(conn: sqlite3.Connection, sku: str, qty: int) -> int:
    """Fix used in Section 1.3.3: one conditional UPDATE does check and write."""
    if qty <= 0:
        raise ValueError("qty must be positive")
    cur = conn.execute(
        "UPDATE stock SET available = available - ? WHERE sku = ? AND available >= ?",
        (qty, sku, qty))
    if cur.rowcount == 0:
        raise OutOfStock(sku, qty, available(conn, sku))  # KeyError for an unknown sku
    _record(conn, sku, -qty, "reserve")
    return _get_available(conn, sku)


def release_stock(conn: sqlite3.Connection, sku: str, qty: int, reason: str = "release") -> int:
    """Return qty units of sku to stock, record the move, and return the new available count."""
    if not isinstance(qty, int) or qty <= 0:
        raise ValueError("qty must be a positive int")
    cur = conn.execute(
        "UPDATE stock SET available = available + ? WHERE sku = ?", (qty, sku))
    if cur.rowcount == 0:
        raise KeyError(sku)
    _record(conn, sku, qty, reason)
    return _get_available(conn, sku)


def ledger_mismatches(conn: sqlite3.Connection) -> list[str]:
    """SKUs whose available count differs from the sum of their recorded moves."""
    rows = conn.execute("""
        SELECT s.sku, s.available, COALESCE(SUM(m.delta), 0)
        FROM stock s LEFT JOIN stock_moves m USING (sku) GROUP BY s.sku""").fetchall()
    return [sku for sku, have, moved in rows if have != moved]
