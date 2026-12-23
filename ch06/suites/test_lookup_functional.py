# Functional tests of the kind the agent wrote alongside lookup.py.
import pytest

from inventory.db import connect, seed
from orders.lookup import get_order, make_reset_token


@pytest.fixture
def conn():
    c = connect(":memory:")
    seed(c)
    return c


def test_customer_sees_own_order(conn):
    order = get_order(conn, "ana", 1)
    assert order["lines"] == [("MUG-01", 2)]


def test_unknown_order(conn):
    with pytest.raises(KeyError):
        get_order(conn, "ana", 99)


def test_tokens_are_long_and_distinct():
    a, b = make_reset_token(), make_reset_token()
    assert len(a) >= 32 and a != b
