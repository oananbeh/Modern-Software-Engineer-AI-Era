# Plan: cancel-order (first draft, rejected in review)

Spec: specs/cancel-order.md

### Step 1: Add cancellation
Files: orders/cancellation.py
Covers: AC-1, AC-2, AC-3
Check: make sure it works
Done when: cancellation works.

### Step 2: Tests
Files: tests/test_cancel_order.py (new)
Covers: AC-1, AC-2, AC-3, AC-6
Check: python3 -m pytest -q tests/test_cancel_order.py
