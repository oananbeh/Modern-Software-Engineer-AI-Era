"""The HTTP API (Chapter 8), exercised without a browser."""
import json
import urllib.error
import urllib.request

import pytest

from api.routes import ROUTES
from api.server import serve
from inventory.db import fresh

STAFF, MANAGER = "tok-staff-1", "tok-manager-1"


@pytest.fixture
def base():
    srv = serve(fresh(), ROUTES)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def call(base, method, path, token=None):
    req = urllib.request.Request(base + path, method=method, data=b"{}" if method == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_products_flag_low_stock(base):
    status, rows = call(base, "GET", "/api/products", STAFF)
    assert status == 200 and len(rows) == 8
    assert sorted(r["sku"] for r in rows if r["low"]) == ["BAG-04", "PEN-06", "TEE-02"]


def test_recent_orders_are_newest_first_with_totals(base):
    _, rows = call(base, "GET", "/api/orders/recent", STAFF)
    assert [(r["customer"], r["total_cents"]) for r in rows] == [("cy", 2500), ("bo", 4800), ("ana", 12960)]


def test_reads_need_a_signed_in_user(base):
    assert call(base, "GET", "/api/products")[0] == 401


def test_only_a_manager_can_approve_and_only_once(base):
    assert call(base, "POST", "/api/purchase-orders/1/approve", STAFF)[0] == 403
    status, body = call(base, "POST", "/api/purchase-orders/1/approve", MANAGER)
    assert (status, body["approved_by"]) == (200, "Mo")
    assert call(base, "POST", "/api/purchase-orders/1/approve", MANAGER)[0] == 409
