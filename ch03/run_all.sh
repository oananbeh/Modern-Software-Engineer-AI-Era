#!/usr/bin/env bash
# Reproduces every output shown in Chapter 3. Python 3.12+, pytest.
set -euo pipefail
cd "$(dirname "$0")"
[ -d ../stockroom-ch05 ] || sh ../checkpoint.sh ch05 >/dev/null
# View StockRoom as it stood before Chapter 3's feature: hide the files this chapter adds
# and the files later chapters add, so the map and ranking match the chapter.
export REPO_MAP_SKIP=orders/cancel.py,orders/cancel_draft.py,tests/test_cancel_order.py,tests/test_orders.py,tools/,.claude/
python3 context_budget.py
python3 compaction_demo.py
python3 repo_map.py rank "cancel an order and return its stock to the shelf"
python3 repo_map.py map
python3 repo_map.py callers release_stock
python3 repo_map.py callers reserve_stock_atomic
unset REPO_MAP_SKIP
cd ../stockroom-ch05
python3 -m pytest -q tests/test_cancel_order.py
STOCKROOM_CANCEL=orders.cancel_draft:cancel_order python3 -m pytest -q tests/test_cancel_order.py | grep -E "^FAILED|passed|failed" | sed 's/ - .*//' || true
python3 ../ch03/spec_trace.py specs/cancel-order.md tests/test_cancel_order.py
python3 ../ch03/plan_lint.py plans/cancel-order.plan.md
python3 ../ch03/plan_lint.py plans/cancel-order.vague.plan.md || true
cd ../ch03
python3 spec_effect.py runs.csv
