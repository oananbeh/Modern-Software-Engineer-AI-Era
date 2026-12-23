# Stand-in for an agent-generated suite: written by hand in the style such
# suites usually take (expected values read off the current implementation).
import pytest

from orders.pricing import BULK_QTY, line_total


def test_single_unit():
    assert line_total(1200, 1) == 1200


def test_several_units():
    assert line_total(1200, 5) == 6000


def test_bulk_discount_applied():
    assert line_total(1200, 20) == 21600


def test_at_bulk_threshold():
    assert line_total(1200, BULK_QTY) == 12000


def test_zero_quantity_rejected():
    with pytest.raises(ValueError):
        line_total(1200, 0)


def test_returns_int():
    assert isinstance(line_total(999, 3), int)
