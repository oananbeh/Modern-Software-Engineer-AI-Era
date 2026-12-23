# Brief: order totals
Task: Add `order_total(conn, order_id) -> int`, the sum of price_cents x qty over the
order's lines, in cents. Unknown order ids raise KeyError.
Files: orders/totals.py (new), tests/test_totals.py (new)
Done when: `python3 -m tools.check` exits 0 and tests/test_totals.py has a test for an
unknown order id and for an order with two lines.
Do not: change inventory/db.py, edit existing tests, add dependencies.
Report: the diff summary, the check output, and anything you were unsure about.
