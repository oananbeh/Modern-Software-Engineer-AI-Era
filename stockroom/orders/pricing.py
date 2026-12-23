"""Line prices for StockRoom orders (specs/pricing.md)."""

BULK_QTY = 10
BULK_PCT = 10


def line_total(price_cents: int, qty: int) -> int:
    """Total for one order line in cents, after any bulk discount."""
    if qty < 1:
        raise ValueError("qty must be at least 1")
    gross = price_cents * qty
    if qty > BULK_QTY:
        discount = (gross * BULK_PCT + 50) // 100
        return gross - discount
    return gross
