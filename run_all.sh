#!/usr/bin/env bash
# Run every chapter's code against its StockRoom checkpoint. Prints one line per step and a
# summary; exits 1 if any step fails.
# Chapter 8's browser checks are skipped unless its dashboard packages are installed (npm install).
cd "$(dirname "$0")"
fails=0
step() {  # step "label" command...
  local label=$1; shift
  if out=$("$@" 2>&1); then echo "ok    $label"; else echo "FAIL  $label"; echo "$out" | tail -5 | sed 's/^/      /'; fails=$((fails+1)); fi
}
for tag in ch05 ch06 ch07 ch08; do sh checkpoint.sh $tag >/dev/null || { echo "FAIL  checkpoint $tag"; exit 1; }; done
echo "ok    checkpoints ch05 ch06 ch07 ch08 checked out of stockroom.bundle"
for tag in ch05 ch06 ch07 ch08; do
  step "stockroom-$tag tools.check"  bash -c "cd stockroom-$tag && python3 -m tools.check"
done
step "stockroom (latest) matches ch08" bash -c "diff -rq -x .git -x __pycache__ -x .pytest_cache -x .ruff_cache -x node_modules -x dist -x .variants stockroom stockroom-ch08"
step "stockroom-ch05 keeps AGENTS.md true" bash -c "cd stockroom-ch05 && python3 ../ch04/memory_check.py ."
step "stockroom-ch07 keeps AGENTS.md true" bash -c "cd stockroom-ch07 && python3 ../ch04/memory_check.py ."
step "stockroom-ch08 keeps AGENTS.md true" bash -c "cd stockroom-ch08 && python3 ../ch04/memory_check.py ."
step "ch08 checks without a browser" bash -c "cd ch08 && python3 token_lint.py && python3 prototype_audit.py && (python3 integration_check.py; true) | grep -c 'ok   I' | grep -qx 6"
step "tinyagent tests"        bash -c "cd tinyagent && python3 -m pytest -q"
step "ch01 scripts"           bash -c "cd ch01 && python3 bpe.py && python3 sampling.py && python3 select_by_tests.py && ! python3 check_imports.py generated_search.py"
step "ch01-02 test files"     bash -c "cd stockroom-ch05 && python3 -m pytest -q tests/test_inventory.py tests/test_mcp_server.py"
step "ch02 server comparison" bash -c "cd stockroom-ch05 && python3 scripts/compare_servers.py"
step "ch03 run_all"           bash ch03/run_all.sh
step "ch04 scripts"           bash -c "cd ch04 && python3 context_cost.py ../stockroom-ch05 40 && python3 hook_demo.py && python3 split_budget.py && (python3 handoff_check.py handoffs/spec.md handoffs/1-plan.md handoffs/2-implementation.md; test \$? -eq 1)"
step "ch05 scripts"           bash -c "cd ch05 && (python3 review_pack.py ../stockroom-ch05 ../stockroom-ch05/briefs/order-total.md agent/order-total; test \$? -eq 1) && python3 parallel_demo.py && python3 permission_demo.py && python3 autonomy_cost.py && python3 error_feedback.py && python3 terminal_demo.py"
step "ch06 run_all"           bash ch06/run_all.sh
step "ch07 run_all"           sh ch07/run_all.sh
if [ -d stockroom-ch08/dashboard/node_modules ]; then step "ch08 run_all (browser)" bash ch08/run_all.sh
else echo "skip  ch08 browser checks (run npm install in stockroom-ch08/dashboard first)"; fi
step "ch09 run_all"           bash ch09/run_all.sh
step "ch10 run_all"           bash ch10/run_all.sh
echo "$fails step(s) failed"
[ "$fails" -eq 0 ]
