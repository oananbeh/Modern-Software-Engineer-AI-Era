#!/bin/sh
# Reproduce every listing output in Chapter 7 against the ch07 checkpoint of StockRoom:
#   ../stockroom-ch07           main at the end of the chapter
#   ../stockroom-ch07-agent     the delegated branch agent/returns
#   ../stockroom-ch07-incident  the commit Section 7.3.1 debugs
# Recorded output is in outputs.txt.
cd "$(dirname "$0")"
[ -d ../stockroom-ch07 ] || sh ../checkpoint.sh ch07 >/dev/null
set -x
python3 review_tests.py ../stockroom-ch07 agent/returns suites/test_returns_spec.py
python3 claims_check.py ../stockroom-ch07 main agent/returns
python3 review_queue.py
python3 tinyreview.py ../stockroom-ch07 main agent/returns replies/standin-returns.json
python3 ../stockroom-ch07/tools/rules.py ../stockroom-ch07-agent
python3 build_seeded.py
python3 score_review.py ../stockroom-ch07
python3 debug_demo.py ../stockroom-ch07-incident
python3 doc_drift.py ../stockroom-ch07
python3 trust_report.py trust.json
