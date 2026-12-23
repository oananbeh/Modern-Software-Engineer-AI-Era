# StockRoom

Inventory and ordering service for an online shop. Python 3.12, standard-library
`sqlite3`, pytest. No ORM, no web framework in this package.

## Commands
- Run all tests: `python3 -m pytest -q`
- Run one area: `python3 -m pytest -q tests/test_cancel_order.py`
- Check spec-to-test traceability: `python3 ../ch03/spec_trace.py specs/cancel-order.md tests/test_cancel_order.py`

## Layout
- `migrations/` holds the schema as numbered SQL files; `inventory/db.py` applies them in order. Tables are defined nowhere else.
- `api/`: the HTTP API (standard library only). `dashboard/`: the generated frontend it serves. `contracts/`: response shapes both sides are checked against.
- `inventory/stock.py`: stock levels. `reserve_stock_atomic` and `release_stock` are the only functions that write to `stock`.
  Each write is also recorded in the stock_moves table; `ledger_mismatches` reports any product where the two disagree.
- `orders/place.py` and `orders/cancel.py`: order lifecycle. Each call is one transaction opened with `BEGIN IMMEDIATE`.
- `orders/pricing.py`: line totals and the bulk discount (`specs/pricing.md`). `orders/lookup.py`: a customer's view of an order.
- `specs/` holds approved specifications; `plans/` holds plans that reference them.
- `docs/` holds pages for people; `docs/pricing-examples.md` is checked against the code with doctest.
- `REVIEW.md` holds the instructions a reviewer follows; `tools/rules.py` checks the ones a program can.
- `inventory/admin.py`: catalog changes from the admin panel. `reorder_job.py`: the nightly purchase-order job.

## Rules
- Do not edit a file in `migrations/`. A schema change is a new numbered file, and only when the task names an approved spec that requires it.
- Do not write to the `stock` table directly; call `reserve_stock_atomic` or `release_stock`.
- Do not build SQL with f-strings or `%` formatting; pass values as `?` parameters.
- Do not add dependencies. Everything runs on the Python 3.12 standard library plus pytest.
- Do not edit or delete a test to make it pass. If a test looks wrong, stop and say why.
- Three defects are kept on purpose for teaching: the race in `reserve_stock`, the SQL built with an
  f-string in `search_products` (see `tests/test_inventory.py`), and the boundary in `line_total`.
  Do not fix them unless asked.

## When a change touches orders or stock
Read the matching spec in `specs/` first. Acceptance tests are tagged `@pytest.mark.criterion("AC-n")`;
a new criterion needs a new tagged test in the same change.
