"""Check that a plan is executable by an agent and reviewable by a person.

    python3 plan_lint.py plans/cancel-order.plan.md   (run from the repository root)"""
import re
import sys
from pathlib import Path

REQUIRED = ("Files", "Covers", "Check", "Done when")
MAX_STEPS = 7


def steps(plan: str) -> list[tuple[str, dict[str, str]]]:
    out = []
    for block in re.split(r"^### ", plan, flags=re.MULTILINE)[1:]:
        title, *lines = block.strip().splitlines()
        fields = dict(l.split(": ", 1) for l in lines if ": " in l)
        out.append((title, fields))
    return out


def lint(plan_path: str) -> list[str]:
    plan = Path(plan_path).read_text()
    spec = Path(re.search(r"^Spec: (\S+)", plan, re.MULTILINE).group(1)).read_text()
    wanted = set(re.findall(r"^\s*-\s*(AC-\d+):", spec, re.MULTILINE))
    found, covered = steps(plan), set()
    problems = [] if len(found) <= MAX_STEPS else [f"{len(found)} steps; split the plan"]
    for title, f in found:
        problems += [f"{title}: missing '{k}'" for k in REQUIRED if k not in f]
        for path in re.findall(r"([\w/.-]+\.py)( \(new\))?", f.get("Files", "")):
            if not path[1] and not Path(path[0]).exists():
                problems.append(f"{title}: {path[0]} does not exist and is not marked (new)")
        if not f.get("Check", "").startswith(("python3 -m pytest", "python3 ")):
            problems.append(f"{title}: Check is not a command")
        covered |= set(re.findall(r"AC-\d+", f.get("Covers", "")))
    problems += [f"{c} is not covered by any step" for c in sorted(wanted - covered)]
    return problems


if __name__ == "__main__":
    found = lint(sys.argv[1])
    print("\n".join(found) or "plan OK")
    sys.exit(1 if found else 0)
