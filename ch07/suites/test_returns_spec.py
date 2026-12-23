"""Tests written from specs/returns.md during review, without reading orders/returns.py."""
import pytest
from conftest import crit

from inventory.stock import available, ledger_mismatches
from orders.returns import return_line


@crit("AC-R2")
def test_refund_is_what_the_customer_paid(conn):
    # order 2: 12 mugs for 12960 after the bulk discount; 3 returned
    assert return_line(conn, 2, "ben", "MUG-01", 3) == 12960 * 3 // 12


@crit("AC-R3")
def test_returns_cannot_exceed_the_ordered_qty_in_total(conn):
    return_line(conn, 1, "ana", "MUG-01", 2)
    with pytest.raises(ValueError):
        return_line(conn, 1, "ana", "MUG-01", 1)
    assert available(conn, "MUG-01") == 7


def test_returned_stock_is_recorded_as_a_move(conn):   # constraint: release_stock
    return_line(conn, 1, "ana", "MUG-01", 1)
    assert ledger_mismatches(conn) == []
