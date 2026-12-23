-- 003: who approved a purchase order, and when (specs/po-approval.md, AC-P3)
ALTER TABLE purchase_orders ADD COLUMN approved_by TEXT;
ALTER TABLE purchase_orders ADD COLUMN approved_at TEXT;
