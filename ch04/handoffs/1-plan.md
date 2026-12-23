# Plan: cancel-order

### Step 1: Acceptance tests first
Files: tests/test_cancel_order.py (new)
Covers: AC-1, AC-4, AC-7
Check: python3 -m pytest -q tests/test_cancel_order.py
Done when: every test fails.

### Step 2: Implement cancel_order
Files: orders/cancel.py (new)
Covers: AC-1, AC-4, AC-7
Check: python3 -m pytest -q tests/test_cancel_order.py
Done when: all tests pass.

Constraints: keep the schema as it is; return stock through the existing helper.
