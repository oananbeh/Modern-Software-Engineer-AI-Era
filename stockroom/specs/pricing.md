# Pricing

- A line's gross total is price_cents x qty.
- A line of 10 or more units of one product gets 10% off its gross total.
- The discount is rounded half up to the nearest cent.
- qty must be at least 1; anything less is rejected with ValueError.
- Placing an order stores each line's total in `order_lines.line_cents`. That stored
  amount, not the product's current price, is what the customer was charged.
