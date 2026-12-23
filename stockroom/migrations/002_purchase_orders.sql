-- 002: purchase orders opened by reorder_job.py, with what each one costs
CREATE TABLE purchase_orders (
    id              INTEGER PRIMARY KEY,
    sku             TEXT NOT NULL REFERENCES products(sku),
    qty             INTEGER NOT NULL CHECK (qty > 0),
    unit_cost_cents INTEGER NOT NULL DEFAULT 0 CHECK (unit_cost_cents >= 0),
    status          TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','approved','cancelled')),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
