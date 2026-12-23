# Spec: staff dashboard (status: approved 2026-11-09)

## Goal
One page where shop staff see stock, recent orders, and open purchase orders
without opening the database. Read-only except where po-approval.md says otherwise.

## Users
Staff and managers, signed in with the access token they already use for the API.

## Acceptance criteria
- AC-D1: The stock table lists every active product with SKU, name, price
  (dollars, two decimals, from price_cents), and units available.
- AC-D2: A product below its reorder point shows the text "Low" in its row.
  Color alone never carries the status.
- AC-D3: A search field labelled "Search products" filters the stock table by
  SKU or name, case-insensitively, as the user types.
- AC-D4: A recent-orders table shows the ten most recent orders with id,
  customer, status, date, and total.
- AC-D5: When an API call fails, the panel shows an error message in place of
  its table. An empty table never stands in for a failure.
- AC-D6: The user signs in by entering an access token. No token, key, or
  password is compiled into the page's JavaScript.

## Constraints
- React 19 and TypeScript, bundled with esbuild; no new npm packages.
- Colors, spacing, and sizes come from dashboard/tokens.json; panels compose
  the components in dashboard/src/components, not raw <button>, <input>, or <table>.
- Every page passes code/ch08/a11y_check.py (WCAG 2.2 AA checks it implements).
- Uses the existing API routes in api/routes.py; adds none.

## Out of scope
Editing products, placing orders, charts, mobile layout below 600px.
