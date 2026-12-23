"""Order lookup (Chapter 6): a customer sees their own orders and nobody else's."""
import pytest

from orders.lookup import get_order, make_reset_token
from orders.place import order_total, place_order


def test_customer_sees_own_order(db):
    conn, _ = db
    assert get_order(conn, "ana", 1)["lines"] == [("MUG-01", 2)]


def test_foreign_and_missing_orders_look_the_same(db):
    conn, _ = db
    with pytest.raises(KeyError) as missing:
        get_order(conn, "ben", 99)
    with pytest.raises(KeyError) as foreign:
        get_order(conn, "ben", 1)
    assert str(missing.value).replace("99", "N") == str(foreign.value).replace("1", "N")


def test_reset_tokens_are_long_and_distinct():
    a, b = make_reset_token(), make_reset_token()
    assert len(a) >= 32 and a != b


def test_order_total_is_the_sum_of_what_each_line_cost(db):
    conn, _ = db
    oid = place_order(conn, "cy", [("MUG-01", 2), ("TEE-02", 11)])
    assert order_total(conn, oid) == 2 * 1200 + (11 * 2400 - 2640)
