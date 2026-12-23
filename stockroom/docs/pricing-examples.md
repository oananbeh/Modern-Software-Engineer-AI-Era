# Pricing examples (from specs/pricing.md)

Ten or more units of one product: 10% off.

    >>> from orders.pricing import line_total
    >>> line_total(1200, 9)
    10800
    >>> line_total(1200, 10)
    10800
