#!/usr/bin/env bash
# Reproduces every output shown in Chapter 10. Python 3.13, pytest 9.1, Git.
set -euo pipefail
cd "$(dirname "$0")"
(cd evals && python3 run_grades.py && python3 trials.py && python3 improve_harness.py)
(cd factory && python3 merge_queue.py && python3 gate.py && python3 audit.py)
(cd team && python3 review_capacity.py)
