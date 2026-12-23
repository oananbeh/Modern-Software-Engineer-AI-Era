"""Accept a triage verdict only when a test backs it.

usage: python3 triage_gate.py REPO VERDICTS.json
A 'true positive' needs a test that fails on the current code; a 'false positive'
needs a test that exercises the hostile input and passes. Expected-failure markers
are ignored (--runxfail) so a seeded defect's test reports what the code does.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SUPPRESS = re.compile(r"#\s*(noqa:\s*S\d+|nosec)")


def test_passes(repo: Path, node: str) -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "--runxfail",
                           "-p", "no:cacheprovider", node], cwd=repo, capture_output=True,
                          env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}, text=True, check=False)
    return done.returncode == 0


def main(repo: str, verdicts: str) -> int:
    repo, rejected = Path(repo), 0
    for v in json.loads(Path(verdicts).read_text()):
        if not v["evidence"]:
            status = "REJECTED: no test supports the verdict"
        else:
            ok = test_passes(repo, v["evidence"])
            wanted = v["verdict"] == "false positive"
            status = "accepted" if ok == wanted else (
                f"REJECTED: evidence test {'passes' if ok else 'fails'}, "
                f"contradicting '{v['verdict']}'")
        rejected += status != "accepted"
        print(f"{v['finding']}\n    {v['verdict']:<15} {status}")
    for path in sorted(repo.rglob("*.py")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if SUPPRESS.search(line):
                rejected += 1
                print(f"{path.relative_to(repo)}:{n} suppression comment needs a recorded verdict: "
                      f"{line.strip()[:60]}")
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
