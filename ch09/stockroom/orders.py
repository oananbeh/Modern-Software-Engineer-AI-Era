"""Order placement, reduced to the write path that the incident touches."""


def place_order(conn, tel, customer, sku, qty, user_agent="StockRoomWeb/3.2", note=None):
    with tel.span("POST /api/orders", **{"http.route": "/api/orders", "sku": sku}):
        try:
            with tel.span("db.reserve_and_insert", **{"db.system": "sqlite"}):
                conn.execute("BEGIN IMMEDIATE")
                try:
                    cur = conn.execute("UPDATE stock SET available = available - ? "
                                       "WHERE sku = ? AND available >= ?", (qty, sku, qty))
                    if cur.rowcount != 1:
                        raise ValueError(f"insufficient stock for {sku}")
                    conn.execute("INSERT INTO orders(customer, sku, qty, note) "
                                 "VALUES (?, ?, ?, ?)", (customer, sku, qty, note))
                    conn.execute("COMMIT")
                except Exception:
                    if conn.in_transaction:
                        conn.execute("ROLLBACK")
                    raise
        except Exception as exc:
            tel.log("ERROR", f"POST /api/orders failed: {exc}",
                    **{"http.status_code": 503, "user_agent.original": user_agent})
            raise
        tel.log("INFO", "order placed", sku=sku, qty=qty)
