# Spec: purchase-order approval (status: approved 2026-11-10)

## Goal
The nightly reorder job opens purchase orders. A manager approves each one in
the dashboard before it is sent to a supplier.

## Acceptance criteria
- AC-P1: The purchase-orders panel lists every purchase order with id, SKU,
  quantity, total (quantity times unit cost), and status.
- AC-P2: Only a manager can approve. A staff member's approval request is
  refused by the server with 403, whatever the page shows.
- AC-P3: Approving records who approved and when. Approving an order that is
  not open is refused with 409.
- AC-P4: Money crosses every boundary as integer cents, in fields whose names
  end in _cents. The page formats cents for display in one place (money.ts).

## Constraints
- The response shapes are those in contracts/purchase_orders.schema.json.
- Schema changes are new files in migrations/; nothing alters a database by hand.
- Reuse the dashboard components and the useApi hook.
