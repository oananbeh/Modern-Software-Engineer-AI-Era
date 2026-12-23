#!/usr/bin/env bash
# Reproduces every output shown in Chapter 6 against the ch06 checkpoint of StockRoom.
# Recorded output is in the *.out files beside this script.
set -u
cd "$(dirname "$0")"
[ -d ../stockroom-ch06 ] || sh ../checkpoint.sh ch06 >/dev/null
R=../stockroom-ch06; F=../stockroom-ch06-fixed
run() { out=$1; shift; "$@" > "$out" 2>&1; cat "$out"; }
echo "### measure";   run measure_generated.out python3 measure.py $R orders/pricing.py suites/test_pricing_generated.py
echo "### weak";      run weak_tests.out python3 weak_tests.py orders.place suites/test_place_generated.py suites/test_pricing_generated.py
echo "### spec";      run measure_spec_shipped.out python3 measure.py $R orders/pricing.py suites/test_pricing_spec.py
                      run measure_generated_fixed.out python3 measure.py $F orders/pricing.py suites/test_pricing_generated.py
                      run measure_spec_fixed.out python3 measure.py $F orders/pricing.py suites/test_pricing_spec.py
echo "### reward";    run reward_demo.out python3 reward_demo.py
echo "### ruff -S";   (cd $R && ruff check --select S --no-cache --output-format=concise inventory orders) > ruff_s.out 2>&1; cat ruff_s.out
echo "### fuzz";      run fuzz_search.out bash -c "python3 fuzz_search.py shipped; python3 fuzz_search.py parameterized"
echo "### paired";    run paired_eval.out python3 paired_eval.py
echo "### triage";    run triage_gate.out python3 triage_gate.py $R triage/verdicts.json
echo "### scan";      run scan_untrusted.out python3 scan_untrusted.py untrusted/issue-412.md
echo "### chain";     run injection_chain.out python3 injection_chain.py
echo "### agency";    run agency_audit.out python3 agency_audit.py agency/sessions.json
echo "### confident"; run confident_demo.out python3 confident_demo.py
echo "### suite";     (cd $R && python3 -m pytest -q) > stockroom_tests.out 2>&1; tail -1 stockroom_tests.out
