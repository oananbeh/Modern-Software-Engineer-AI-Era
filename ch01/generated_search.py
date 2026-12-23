# Hand-written stand-in for a model-generated helper (not real model output).
# It imports one standard module and one invented package name.
import sqlite3

from sqlite_safe_query import escape_like  # invented name: no such package was checked


def search(conn: sqlite3.Connection, term: str):
    return conn.execute("SELECT * FROM products WHERE name LIKE ?",
                        (f"%{escape_like(term)}%",)).fetchall()
