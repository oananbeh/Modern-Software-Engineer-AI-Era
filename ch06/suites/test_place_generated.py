# Stand-in for an agent-generated suite for orders/place.py, written by hand.
# Every test passes. Each one has a reason it would also pass on broken code.
from unittest import mock

from inventory.db import connect, seed
from orders.place import order_total, place_order
from orders.pricing import line_total


def make_conn():
    conn = connect(":memory:")
    seed(conn)
    return conn


def test_place_order_total():
    conn = make_conn()
    order_id = place_order(conn, "ana", [("MUG-01", 2)])
    assert order_total(conn, order_id) == line_total(1200, 2)

@mock.patch("orders.place.reserve_stock_atomic")
def test_place_order_reserves_stock(reserve):
    place_order(make_conn(), "ana", [("MUG-01", 2)])
    assert reserve.called

def test_place_order_out_of_stock():
    try:
        place_order(make_conn(), "ana", [("MUG-01", 99)])
    except Exception:  # noqa: BLE001, S110  (the weakness this test illustrates)
        pass

def test_place_order_records_order():
    assert place_order(make_conn(), "ben", [("TEE-02", 1)]) is not None

def test_place_order_multiple_lines():
    place_order(make_conn(), "ana", [("MUG-01", 1), ("TEE-02", 1)])
