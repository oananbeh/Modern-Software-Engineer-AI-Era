-- 001: core tables as they stood at the end of Chapter 7, plus what the dashboard API needs:
--      orders.created_at and the users table.
CREATE TABLE products (
    sku         TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    active      INTEGER NOT NULL DEFAULT 1,
    reorder_point INTEGER,              -- reorder when available falls below this
    reorder_qty   INTEGER               -- units to order when it does
);
CREATE TABLE stock (
    sku       TEXT PRIMARY KEY REFERENCES products(sku),
    available INTEGER NOT NULL CHECK (available >= 0)
);
CREATE TABLE stock_moves (
    id     INTEGER PRIMARY KEY,
    sku    TEXT NOT NULL REFERENCES products(sku),
    delta  INTEGER NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE orders (
    id          INTEGER PRIMARY KEY,
    customer_id TEXT NOT NULL,
    status      TEXT NOT NULL
                CHECK (status IN ('placed', 'paid', 'shipped', 'delivered', 'cancelled')),
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))   -- added in Chapter 8
);
CREATE TABLE order_lines (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    sku      TEXT NOT NULL REFERENCES products(sku),
    qty      INTEGER NOT NULL CHECK (qty > 0),
    line_cents INTEGER NOT NULL DEFAULT 0   -- what the customer was charged (specs/pricing.md)
);
CREATE TABLE payments (
    order_id     INTEGER PRIMARY KEY REFERENCES orders(id),
    amount_cents INTEGER NOT NULL,
    refunded     INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE returns (
    id           INTEGER PRIMARY KEY,
    order_id     INTEGER NOT NULL REFERENCES orders(id),
    sku          TEXT NOT NULL REFERENCES products(sku),
    qty          INTEGER NOT NULL CHECK (qty > 0),
    refund_cents INTEGER NOT NULL
);
CREATE TABLE users (
    token TEXT PRIMARY KEY,
    name  TEXT NOT NULL,
    role  TEXT NOT NULL CHECK (role IN ('staff','manager'))
);
