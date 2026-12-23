"""Read routes for the dashboard (specs/dashboard.md) and purchase-order approval (specs/po-approval.md)."""
from api.server import Route


def products(conn, user, m, body):
    rows = conn.execute(
        "SELECT p.sku, p.name, p.price_cents, s.available, p.reorder_point "
        "FROM products p JOIN stock s USING (sku) WHERE p.active = 1 ORDER BY p.sku").fetchall()
    keys = ("sku", "name", "price_cents", "available", "reorder_point")
    return 200, [dict(zip(keys, r)) | {"low": r[3] < r[4]} for r in rows]


def recent_orders(conn, user, m, body):
    rows = conn.execute(
        "SELECT o.id, o.customer_id, o.status, o.created_at, SUM(l.line_cents), COUNT(*) "
        "FROM orders o JOIN order_lines l ON l.order_id = o.id "
        "GROUP BY o.id ORDER BY o.created_at DESC LIMIT 10").fetchall()
    keys = ("id", "customer", "status", "created_at", "total_cents", "lines")
    return 200, [dict(zip(keys, r)) for r in rows]


def purchase_orders(conn, user, m, body):
    rows = conn.execute(
        "SELECT id, sku, qty, unit_cost_cents, qty * unit_cost_cents, status, approved_by "
        "FROM purchase_orders ORDER BY id").fetchall()
    keys = ("id", "sku", "qty", "unit_cost_cents", "total_cents", "status", "approved_by")
    return 200, [dict(zip(keys, r)) for r in rows]


def approve_po(conn, user, m, body):
    po_id = int(m.group(1))
    cur = conn.execute(
        "UPDATE purchase_orders SET status = 'approved', approved_by = ?, "
        "approved_at = datetime('now') WHERE id = ? AND status = 'open'", (user[0], po_id))
    if cur.rowcount == 0:
        return 409, {"error": f"purchase order {po_id} is not open"}
    return 200, {"id": po_id, "status": "approved", "approved_by": user[0]}


def me(conn, user, m, body):
    return 200, {"name": user[0], "role": user[1]}


ROUTES = [
    Route("GET", r"/api/me", me, "staff"),
    Route("GET", r"/api/products", products, "staff"),
    Route("GET", r"/api/orders/recent", recent_orders, "staff"),
    Route("GET", r"/api/purchase-orders", purchase_orders, "staff"),
    Route("POST", r"/api/purchase-orders/(\d+)/approve", approve_po, "manager"),
]
