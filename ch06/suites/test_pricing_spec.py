# Written from specs/pricing.md, without reading orders/pricing.py.
import pytest

from orders.pricing import line_total


@pytest.mark.parametrize("qty, expected", [(9, 9 * 1200), (10, 10800), (11, 11880)])
def test_discount_starts_at_ten_units(qty, expected):
    assert line_total(1200, qty) == expected


def test_discount_rounds_half_up():
    # 15 x 1001 = 15015; 10% is 1501.5, which rounds up to 1502
    assert line_total(1001, 15) == 15015 - 1502


def test_discount_rounds_down_below_half():
    # 13 x 1001 = 13013; 10% is 1301.3, which rounds to 1301
    assert line_total(1001, 13) == 13013 - 1301


@pytest.mark.parametrize("qty", [0, -1])
def test_quantity_below_one_rejected(qty):
    with pytest.raises(ValueError):
        line_total(1200, qty)


def test_single_unit_is_accepted_at_full_price():
    assert line_total(1200, 1) == 1200
