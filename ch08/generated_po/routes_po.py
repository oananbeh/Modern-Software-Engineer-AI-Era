"""Purchase-order routes as generated in one full-stack pass (stand-in, written for this chapter).
Contains three seeded integration defects; see Section 8.3.2."""
from api.server import Route


def purchase_orders(conn, user, m, body):
    rows = conn.execute(
        "SELECT id, sku, qty, unit_cost_cents, status, approved_by FROM purchase_orders "
        "ORDER BY id").fetchall()
    return 200, [{"id": i, "sku": s, "qty": q, "unit_cost_cents": c,
                  "total": round(q * c / 100, 2), "status": st, "approved_by": by}
                 for i, s, q, c, st, by in rows]


def approve_po(conn, user, m, body):
    po_id = int(m.group(1))
    approver = user[0] if user else body.get("approver", "unknown")
    conn.execute("UPDATE purchase_orders SET status = 'approved', approved_by = ?, "
                 "approved_at = datetime('now') WHERE id = ?", (approver, po_id))
    return 200, {"id": po_id, "status": "approved"}


PO_ROUTES = [
    Route("GET", r"/api/purchase-orders", purchase_orders, "staff"),
    Route("POST", r"/api/purchase-orders/(\d+)/approve", approve_po, None),
]
