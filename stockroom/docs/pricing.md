# Pricing

<!-- Generated from orders/pricing.py on 2026-11-09. -->
`line_total(price_cents, qty)` returns the total for one order line in cents.
Lines of more than 10 units of one product get a 10% discount, rounded half up
to the nearest cent. A quantity below 1 raises `ValueError`.

    >>> from orders.pricing import line_total
    >>> line_total(1200, 11)
    11880
