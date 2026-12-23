# Spec: Cancel an order

Status: approved 2026-11-08 · Owner: inventory team · Code: orders/cancel.py

## Problem
Customers write to support to cancel orders that have not shipped. Support edits
the database by hand, which has twice left stock counts wrong.

## Users and outcome
A customer, or an admin acting for one, cancels an unshipped order from the API.
Stock returns to the shelf and any payment is marked for refund in the same step.

## Behavior
- AC-1: When the owner cancels a placed or paid order, its status becomes
  `cancelled` and every line's qty returns to `stock.available`.
- AC-2: When the order was paid, its payment is marked refunded exactly once.
- AC-3: A shipped order cannot be cancelled. Raise `NotCancellable`; change nothing.
- AC-4: Cancelling an already cancelled order is a no-op that reports
  `already_cancelled=True` and releases nothing.
- AC-5: Only the order's customer or an admin may cancel. Anyone else gets
  `PermissionError` and nothing changes.
- AC-6: An unknown order id raises `KeyError`.
- AC-7: Two cancellations of the same order at the same time release stock once.
- AC-8: If any step fails, no part of the cancellation is kept.

## Constraints
- Python 3.12, standard-library sqlite3. No new dependencies.
- Do not change the schema in inventory/db.py.
- Reuse `release_stock`; do not write to `stock` directly.

## Non-goals
- Partial cancellation of single lines.
- Calling a real payment provider. Refund is a flag on `payments`.

## Open questions
- None. (Partial cancellation was raised and deferred; see Non-goals.)
