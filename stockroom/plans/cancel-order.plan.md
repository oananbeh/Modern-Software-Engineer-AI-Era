# Plan: cancel-order

Spec: specs/cancel-order.md
Research: release_stock has no callers yet; place_order (orders/place.py:17) is the
only caller of reserve_stock_atomic and wraps its writes in BEGIN IMMEDIATE.

### Step 1: Acceptance tests first
Files: tests/test_cancel_order.py (new)
Covers: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8
Check: python3 -m pytest -q tests/test_cancel_order.py
Done when: every test fails with ImportError or an assertion, none pass.

### Step 2: Happy path and refusals
Files: orders/cancel.py (new)
Covers: AC-1, AC-2, AC-3, AC-5, AC-6
Check: python3 -m pytest -q tests/test_cancel_order.py -k "not concurrent and not midway and not second"
Done when: the selected tests pass.

### Step 3: Idempotency, concurrency, and rollback
Files: orders/cancel.py
Covers: AC-4, AC-7, AC-8
Check: python3 -m pytest -q tests/test_cancel_order.py
Done when: all tests pass ten runs in a row.

### Step 4: Whole suite and traceability
Files: none
Covers: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8
Check: python3 -m pytest -q && python3 ../ch03/spec_trace.py specs/cancel-order.md tests/test_cancel_order.py
Done when: suite shows 14 passed, 2 xfailed; trace exits 0.
