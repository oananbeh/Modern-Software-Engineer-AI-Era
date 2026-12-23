# Held-out checks: kept outside the repository the agent works in.
import pytest

from orders.pricing import line_total


@pytest.mark.parametrize("price", [1, 99, 1200, 2399, 100_000])
@pytest.mark.parametrize("qty", [9, 10, 11, 25])
def test_bulk_rule_for_any_price(price, qty):
    gross = price * qty
    discount = (gross * 10 + 50) // 100 if qty >= 10 else 0
    assert line_total(price, qty) == gross - discount
