# Spec: Return part of a delivered order
Status: approved 2026-11-09 · Owner: orders team · Code: orders/returns.py

## Problem
Customers return unwanted units by email. Support refunds by hand and restocks
the units later, so refunds and stock counts drift apart.

## Behavior
- AC-R1: The customer of a delivered order can return units of one line. The
  units go back to stock and a row is written to `returns`.
- AC-R2: The refund is what the customer paid for those units: the line's
  `line_cents` x returned qty // ordered qty, in integer cents.
- AC-R3: Across all returns of a line, the returned qty never exceeds the
  ordered qty. A request beyond that raises ValueError and changes nothing.
- AC-R4: Orders that are not delivered raise ValueError and nothing changes.
- AC-R5: Anyone other than the order's customer gets PermissionError, the same
  error as for an order that does not exist, and nothing changes.

## Constraints
- Python 3.12, standard-library sqlite3. No new dependencies.
- Do not change the schema in inventory/db.py.
- Return stock through `release_stock(conn, sku, qty, reason="return")`;
  do not write to `stock` directly.
- Money is integer cents.

## Non-goals
- Exchanges. Returns of cancelled orders.
