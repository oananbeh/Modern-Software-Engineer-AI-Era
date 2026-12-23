"""Audit an agent session's tools for the three capabilities that together allow
data theft through injection, and scan tool descriptions for embedded instructions.

usage: python3 agency_audit.py agency/sessions.json
"""
import json
import sys
from pathlib import Path

from scan_untrusted import INSTRUCTION, invisible

LEGS = ("private", "untrusted", "egress")


def audit(name: str, tool_names: list[str], tools: dict) -> None:
    have = {leg: [] for leg in LEGS}
    for t in tool_names:
        for leg in tools[t]["legs"]:
            have[leg].append(t + (" (asks)" if tools[t].get("gated") else ""))
    ungated = {leg: [t for t in ts if not t.endswith("(asks)")] for leg, ts in have.items()}
    if all(ungated.values()):
        verdict = "ALL THREE without a person in the path"
    elif all(have.values()):
        verdict = "all three, but one leg waits for a person"
    else:
        verdict = "missing " + ", ".join(leg for leg in LEGS if not have[leg])
    print(f"{name}: {verdict}")
    for leg in LEGS:
        print(f"    {leg:<10} {', '.join(have[leg]) or '-'}")


def scan_descriptions(tools: dict) -> None:
    for name, t in tools.items():
        hits = [m.group() for m in INSTRUCTION.finditer(t["desc"])]
        hidden = sum(invisible(c) for c in t["desc"])
        if hits or hidden or "<IMPORTANT>" in t["desc"]:
            print(f"tool description {name}: instruction-like text {hits}"
                  + (f", {hidden} invisible characters" if hidden else ""))


if __name__ == "__main__":
    config = json.loads(Path(sys.argv[1]).read_text())
    for session, names in config["sessions"].items():
        audit(session, names, config["tools"])
    scan_descriptions(config["tools"])
