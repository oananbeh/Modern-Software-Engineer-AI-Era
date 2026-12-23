# Review instructions for StockRoom

Rules a program checks are in tools/rules.py and run in tools.check.
Do not repeat them here; review for what they cannot see.

## Always check
- Every behavior in the linked spec (specs/*.md, lines "- AC-n:") has a test
  tagged with that id, and the test asserts on stored state.
- Quantities that accumulate across calls (returns, refunds, reservations)
  are checked against the total so far, including earlier calls.
- Money paid by a customer comes from order_lines.line_cents, never from the
  current products.price_cents.
- An error path either raises or returns a value the caller must handle.
  `return None` after catching an exception needs a stated reason.

## Evidence
- A finding about behavior cites a file:line in this diff or a test that fails.
  "This might" without a line is not a finding.

## Do not report
- Formatting and lint (ruff runs in tools.check).
- Anything under docs/ unless it contradicts a spec.
