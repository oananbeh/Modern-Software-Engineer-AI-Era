#!/usr/bin/env bash
# Reproduces every output shown in Chapter 9. Python 3.13, pytest 9.1, git.
set -euo pipefail
cd "$(dirname "$0")"
# incident_night.py replays two nights against real SQLite locks on a scaled clock, so
# counts and times shift a little from run to run. The chapter's numbers come from the
# recorded telemetry/otel.jsonl and night2.db. Set REGENERATE=1 to record a new night.
if [ "${REGENERATE:-0}" = "1" ]; then python3 incident_night.py; fi
python3 slo_report.py
python3 triage.py
python3 hypotheses.py
python3 repro_lock.py
python3 remediation_demo.py
python3 dispatch.py
(cd pipeline && python3 issue_to_pr.py && python3 issue_to_pr.py weaken)
python3 cost_report.py
python3 api_retry.py
python3 -c "import yaml, glob; [yaml.safe_load(open(f)) for f in glob.glob('workflows/*.yml')]; print('workflows parse')"
