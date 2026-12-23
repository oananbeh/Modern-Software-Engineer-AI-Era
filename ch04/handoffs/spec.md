# Spec: Cancel an order (excerpt used in Chapter 4)

## Behavior
- AC-1: When the owner cancels a placed or paid order, its status becomes `cancelled` and every line's qty returns to `stock.available`.
- AC-4: Cancelling an already cancelled order is a no-op that reports `already_cancelled=True` and releases nothing.
- AC-5: Only the order's customer or an admin may cancel. Anyone else gets `PermissionError` and nothing changes.
- AC-7: Two simultaneous cancellations of the same order release its stock once.

## Constraints
- Python 3.12, standard-library sqlite3. No new dependencies.
- Do not change the schema in inventory/db.py.
- Reuse `release_stock`; do not write to `stock` directly.
