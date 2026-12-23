"""Order placement and the Chapter 5 stock helpers."""
import pytest

from inventory.stock import OutOfStock, available, release_stock, reserve_stock_atomic
from orders.place import place_order


def test_place_order_reserves_stock(db):
    conn, _ = db
    place_order(conn, "ana", [("MUG-01", 2)])
    assert available(conn, "MUG-01") == 3


def test_out_of_stock_says_what_was_asked_and_what_is_left(db):
    conn, _ = db
    with pytest.raises(OutOfStock, match="cannot reserve 9 x MUG-01: 5 available"):
        reserve_stock_atomic(conn, "MUG-01", 9)
    assert available(conn, "MUG-01") == 5


def test_release_returns_units(db):
    conn, _ = db
    reserve_stock_atomic(conn, "TEE-02", 4)
    release_stock(conn, "TEE-02", 4)
    assert available(conn, "TEE-02") == 12
