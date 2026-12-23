#!/usr/bin/env bash
# Reproduce every output shown in Chapter 8 against the ch08 checkpoint of StockRoom.
# Needs Node 22, Chrome, and Python with pytest and playwright==1.63.0.
# Run `npm install` in ../stockroom-ch08/dashboard once first.
set -u
cd "$(dirname "$0")"
[ -d ../stockroom-ch08 ] || sh ../checkpoint.sh ch08 >/dev/null
R=${STOCKROOM_CH08:-../stockroom-ch08}
export STOCKROOM_CH08="$(cd "$R" && pwd)"
[ -d "$R/dashboard/node_modules" ] || { echo "run: (cd $R/dashboard && npm install)"; exit 1; }
(cd "$R/dashboard" && python3 build_tokens.py && node build.mjs)
echo "### tests_ui";            (cd "$R" && python3 -m pytest -q -p no:cacheprovider tests_ui)
echo "### token_lint";          python3 token_lint.py "$R/dashboard/src"
echo "### a11y_check v1";       python3 a11y_check.py generated/v1_unconstrained/StockPanel.tsx
echo "### compare_generated";   python3 compare_generated.py
echo "### iter_report";         python3 iter_report.py
echo "### prototype_audit";     python3 prototype_audit.py
echo "### integration_check";   python3 integration_check.py
echo "### prod_gate";           python3 prod_gate.py
rm -rf "$R/dashboard/.variants"
