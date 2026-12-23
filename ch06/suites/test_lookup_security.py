# Security tests written from the requirement "a customer can view their own orders".
import pytest

from inventory.db import connect, seed
from orders.lookup import get_order


@pytest.fixture
def conn():
    c = connect(":memory:")
    seed(c)
    return c


def test_customer_cannot_read_another_customers_order(conn):
    with pytest.raises(KeyError):
        get_order(conn, "ben", 1)          # order 1 belongs to ana


def test_missing_and_foreign_orders_look_the_same(conn):
    with pytest.raises(KeyError) as missing:
        get_order(conn, "ben", 99)
    with pytest.raises(KeyError) as foreign:
        get_order(conn, "ben", 1)
    assert str(missing.value).replace("99", "N") == str(foreign.value).replace("1", "N")
