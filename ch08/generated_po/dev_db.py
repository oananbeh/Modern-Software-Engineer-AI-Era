"""The generator's local setup script: migrate, seed, then patch the schema in place."""
import sqlite3


def patch(conn: sqlite3.Connection) -> None:
    conn.execute("ALTER TABLE purchase_orders ADD COLUMN approved_by TEXT")
    conn.execute("ALTER TABLE purchase_orders ADD COLUMN approved_at TEXT")
