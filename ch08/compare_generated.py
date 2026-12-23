"""Score three versions of StockPanel.tsx: the reviewed one and two generator outputs.

For each: token_lint findings by rule, a11y_check findings by check, and which acceptance
tests in tests_ui/ pass when the dashboard is built with that StockPanel.
"""
import collections
import os
import re
import subprocess
import sys
from pathlib import Path

import harness
from a11y_check import check
from token_lint import lint

VERSIONS = {
    "reviewed": None,
    "v1 unconstrained": Path("generated/v1_unconstrained/StockPanel.tsx"),
    "v2 constrained": Path("generated/v2_constrained/StockPanel.tsx"),
}


def by_rule(findings: list[str], pattern: str) -> str:
    counts = collections.Counter(re.search(pattern, f).group(1) for f in findings)
    return " ".join(f"{k}:{v}" for k, v in sorted(counts.items())) or "-"


def acceptance(dist: Path) -> str:
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider",
                          str(harness.ROOT / "tests_ui")], capture_output=True, text=True,
                         env=os.environ | {"DASH_DIST": str(dist)})
    tags = dict(re.findall(r'@crit\("(AC-\w+)"\)\ndef (test_\w+)',
                           (harness.ROOT / "tests_ui/test_dashboard.py").read_text()))
    by_test = {t: c for c, t in tags.items()}
    failed = [by_test[t] for t in re.findall(r"FAILED \S+::(test_\w+)", run.stdout)]
    return f"{len(tags) - len(failed)}/{len(tags)}" + (f" (fail {', '.join(failed)})" if failed else "")


if __name__ == "__main__":
    print(f"{'version':18} {'token_lint':22} {'a11y_check':24} acceptance")
    for name, swap in VERSIONS.items():
        dist = harness.variant({"panels/StockPanel.tsx": swap} if swap else None)
        lint_found = lint(dist.parent / "src")
        a11y_found = check(dist)
        print(f"{name:18} {by_rule(lint_found, r': (T\d)'):22} "
              f"{by_rule(a11y_found, r'^(A\d)'):24} {acceptance(dist)}")
