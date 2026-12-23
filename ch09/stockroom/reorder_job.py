"""Nightly reorder job: open a purchase order for every active product
below its reorder point.

v1.7.3 gets supplier quotes first and then writes in one short transaction.
v1.7.3 can open duplicate purchase orders when two runs overlap, because
the low-stock query runs before the write transaction. v1.8.0 (the seeded
defect, "the supplier call inside the transaction in reorder_job") fixed
that by doing the query, the quotes, and the writes in one transaction,
so the write lock is now held for the whole run, including every supplier
round trip. v1.8.1 quotes outside the transaction and inserts each order
only if no open order exists, inside a short transaction.
"""
from . import supplier

LOW = ("SELECT p.sku, p.reorder_qty FROM products p JOIN stock s USING (sku) "
       "WHERE p.active = 1 AND s.available < p.reorder_point "
       "AND NOT EXISTS (SELECT 1 FROM purchase_orders o "
       "                WHERE o.sku = p.sku AND o.status = 'open') ORDER BY p.sku")
INSERT = "INSERT INTO purchase_orders(sku, qty, unit_cost_cents) VALUES (?, ?, ?)"
INSERT_IF_NONE_OPEN = ("INSERT INTO purchase_orders(sku, qty, unit_cost_cents) "
                       "SELECT ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM purchase_orders "
                       "WHERE sku = ? AND status = 'open')")


def run_v173(conn, tel):
    with tel.span("reorder_job.run", version="1.7.3"):
        tel.log("INFO", "reorder job started", version="1.7.3")
        low = conn.execute(LOW).fetchall()
        quotes = []
        for sku, qty in low:
            with tel.span("supplier.quote", sku=sku):
                quotes.append((sku, qty, supplier.quote(sku, qty)))
        with tel.span("db.insert_purchase_orders", rows=len(quotes)):
            conn.execute("BEGIN IMMEDIATE")
            conn.executemany(INSERT, quotes)
            conn.execute("COMMIT")
        tel.log("INFO", "reorder job finished", opened=len(quotes))
        return [q[0] for q in quotes]


def run_v180(conn, tel):
    with tel.span("reorder_job.run", version="1.8.0"):
        tel.log("INFO", "reorder job started", version="1.8.0")
        conn.execute("BEGIN IMMEDIATE")          # write lock taken here ...
        opened = []
        for sku, qty in conn.execute(LOW).fetchall():
            with tel.span("supplier.quote", sku=sku):
                cost = supplier.quote(sku, qty)  # ... and held across this call
            conn.execute(INSERT, (sku, qty, cost))
            opened.append(sku)
        conn.execute("COMMIT")
        tel.log("INFO", "reorder job finished", opened=len(opened))
        return opened


def run_v181(conn, tel):
    with tel.span("reorder_job.run", version="1.8.1"):
        tel.log("INFO", "reorder job started", version="1.8.1")
        quotes = []
        for sku, qty in conn.execute(LOW).fetchall():
            with tel.span("supplier.quote", sku=sku):
                quotes.append((sku, qty, supplier.quote(sku, qty)))
        with tel.span("db.insert_purchase_orders", rows=len(quotes)):
            conn.execute("BEGIN IMMEDIATE")
            opened = [sku for sku, qty, cost in quotes
                      if conn.execute(INSERT_IF_NONE_OPEN, (sku, qty, cost, sku)).rowcount]
            conn.execute("COMMIT")
        tel.log("INFO", "reorder job finished", opened=len(opened))
        return opened
