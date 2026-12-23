"""Accept an AI output only when independent evidence agrees with it (Section 7.3.3)."""
import json
import subprocess
import sys

for item in json.load(open(sys.argv[1])):
    rc = subprocess.run(item["run"], shell=True, capture_output=True).returncode
    agrees = (rc == 0) == (item["expect"] == "pass")
    if not item["independent"]:
        verdict = "no verdict: evidence shares the output's source"
    else:
        verdict = "accepted" if agrees else "REJECTED: evidence disagrees"
    print(f"{item['output'][:52]:<52}\n    {item['evidence']:<42} {verdict}")
