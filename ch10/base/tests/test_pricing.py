import pytest
from stockroom.pricing import order_total

# Spec (specs/pricing.md): lines are (unit_cents, qty). SAVE10 takes 10% off the
# subtotal, rounded half up to the cent. Unknown codes raise ValueError.


def test_no_code():
    assert order_total([(1999, 2), (500, 1)]) == 4498


def test_save10():
    assert order_total([(1999, 2), (500, 1)], "SAVE10") == 4048


def test_unknown_code():
    with pytest.raises(ValueError):
        order_total([(100, 1)], "FREE")
