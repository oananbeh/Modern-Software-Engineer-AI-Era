"""Minimal StockRoom schema and seed data used by the Chapter 9 scripts."""
import sqlite3

SCHEMA = """
CREATE TABLE products (sku TEXT PRIMARY KEY, name TEXT NOT NULL,
    price_cents INTEGER NOT NULL, reorder_point INTEGER NOT NULL DEFAULT 5,
    reorder_qty INTEGER NOT NULL DEFAULT 20, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE stock (sku TEXT PRIMARY KEY REFERENCES products(sku),
    available INTEGER NOT NULL CHECK (available >= 0));
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer TEXT NOT NULL,
    sku TEXT NOT NULL, qty INTEGER NOT NULL, note TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')));
CREATE TABLE purchase_orders (id INTEGER PRIMARY KEY, sku TEXT NOT NULL,
    qty INTEGER NOT NULL, unit_cost_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'open');
"""

SEED = [  # sku, name, price_cents, reorder_point, available
    ("PEN-01", "Gel pen", 250, 10, 4), ("CAP-03", "Canvas cap", 1800, 5, 2),
    ("BAG-04", "Canvas bag", 2500, 5, 1), ("MUG-02", "Enamel mug", 1200, 8, 3),
    ("TEE-02", "Cotton tee", 2200, 6, 2), ("NBK-05", "Notebook", 900, 10, 400),
]


def connect(path, busy_timeout_ms=5000):
    conn = sqlite3.connect(path, timeout=busy_timeout_ms / 1000,
                           isolation_level=None, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def create(path):
    conn = connect(path)
    conn.executescript(SCHEMA)
    for sku, name, price, point, have in SEED:
        conn.execute("INSERT INTO products(sku, name, price_cents, reorder_point)"
                     " VALUES (?, ?, ?, ?)", (sku, name, price, point))
        conn.execute("INSERT INTO stock VALUES (?, ?)", (sku, have))
    conn.close()
