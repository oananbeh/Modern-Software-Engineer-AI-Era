"""Merge gate for agent pull requests: risk class by path, required approvals
by class, and approvals that count only if they are independent and current."""
from fnmatch import fnmatch

RISK = [  # first match wins
    (".github/workflows/*", "high"), ("migrations/*", "high"), ("stockroom/payments/*", "high"),
    ("specs/*", "medium"), ("tests/*", "medium"), ("stockroom/*", "medium"),
    ("docs/*", "low"), ("*", "medium"),
]
NEEDS = {"low": (0, False), "medium": (1, False), "high": (2, True)}   # (approvals, codeowner)
AGENTS = {"stockroom-agent[bot]"}


def risk(files):
    order = ["low", "medium", "high"]
    return max((next(c for pat, c in RISK if fnmatch(f, pat)) for f in files), key=order.index)


def decide(pr):
    cls = risk(pr["files"])
    n_needed, owner_needed = NEEDS[cls]
    if pr["checks"] != "pass" or pr["checks_sha"] != pr["head"]:
        return cls, "BLOCK", "required checks have not passed on the current head"
    counted, ignored = [], []
    for who, sha, is_owner in pr["approvals"]:
        if who in AGENTS:
            ignored.append(f"{who} (agent)")
        elif who == pr["requested_by"]:
            ignored.append(f"{who} (started the run)")
        elif sha != pr["head"]:
            ignored.append(f"{who} (approved an earlier head)")
        else:
            counted.append((who, is_owner))
    if len(counted) < n_needed or (owner_needed and not any(o for _, o in counted)):
        need = f"{n_needed} independent approval(s)" + (" incl. a code owner" if owner_needed else "")
        return cls, "BLOCK", f"needs {need}; counted {len(counted)}" + (f"; ignored {', '.join(ignored)}" if ignored else "")
    return cls, "MERGE", f"{len(counted)} approval(s) counted"


PRS = [
    {"id": 301, "files": ["docs/runbook.md"], "requested_by": "maintainer-a", "head": "a1",
     "checks": "pass", "checks_sha": "a1", "approvals": []},
    {"id": 302, "files": ["stockroom/inventory.py", "tests/test_inventory.py"], "requested_by": "maintainer-a",
     "head": "b2", "checks": "pass", "checks_sha": "b2", "approvals": [("maintainer-a", "b2", True)]},
    {"id": 303, "files": ["stockroom/inventory.py"], "requested_by": "maintainer-a", "head": "c3",
     "checks": "pass", "checks_sha": "c3", "approvals": [("stockroom-agent[bot]", "c3", False)]},
    {"id": 304, "files": ["stockroom/pricing.py"], "requested_by": "maintainer-b", "head": "d5",
     "checks": "pass", "checks_sha": "d5", "approvals": [("reviewer-c", "d4", False)]},
    {"id": 305, "files": ["migrations/0007_add_reorder_point.sql", "stockroom/inventory.py"],
     "requested_by": "maintainer-a", "head": "e1", "checks": "pass", "checks_sha": "e1",
     "approvals": [("reviewer-c", "e1", False), ("maintainer-b", "e1", False)]},
    {"id": 306, "files": [".github/workflows/agent-issue.yml"], "requested_by": "maintainer-b", "head": "f2",
     "checks": "pass", "checks_sha": "f2", "approvals": [("reviewer-c", "f2", True), ("maintainer-a", "f2", False)]},
    {"id": 307, "files": ["stockroom/pricing.py"], "requested_by": "maintainer-b", "head": "g7",
     "checks": "pass", "checks_sha": "g6", "approvals": [("reviewer-c", "g7", False)]},
]

if __name__ == "__main__":
    for pr in PRS:
        cls, verdict, why = decide(pr)
        print(f"#{pr['id']} {cls:6} {verdict:5} {why}")
