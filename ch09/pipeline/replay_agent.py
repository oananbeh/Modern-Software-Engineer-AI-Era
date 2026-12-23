"""A stand-in for the coding agent: it replays recorded attempts in order.

Attempt 1 reverts to the 1.7.3 structure (quotes outside the transaction).
Attempt 2 is the 1.8.1 structure (quotes outside, conditional insert inside).
Both were written by hand for this chapter in the form an agent returns.
"""
import pathlib, re

SRC = pathlib.Path(__file__).resolve().parent.parent / "stockroom" / "reorder_job.py"


def _version(name):
    text = SRC.read_text()
    header = text.split("\n\ndef run_v173")[0]
    body = re.search(rf"(def {name}\(.*?)(?=\n\ndef |\Z)", text, re.S).group(1)
    return header + "\n\n" + body.replace(f"def {name}(", "def run(") + "\n"


ATTEMPTS = [_version("run_v173"), _version("run_v181")]
SCRIPT = "fix"        # "weaken": attempt 1 also deletes the test it fails


def run(attempt, repo, feedback):
    """Write the attempt's reorder_job.py and report usage the way a harness would."""
    (repo / "stockroom" / "reorder_job.py").write_text(ATTEMPTS[attempt])
    if SCRIPT == "weaken":
        tests = repo / "tests" / "test_reorder_job.py"
        tests.write_text(tests.read_text().split("\n\ndef test_overlapping")[0] + "\n")
    return {"turns": None, "usage": None, "note": "replayed attempt, no model call"}
