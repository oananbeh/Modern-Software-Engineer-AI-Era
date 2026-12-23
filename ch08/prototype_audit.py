"""List the assumptions a prototype makes that the product must not keep, and how far each spreads.

An assumption is a pattern the production version cannot have. 'lines' counts the lines of
code that would change if the assumption were removed in place.
"""
import json
import re
import sys
from pathlib import Path

ASSUMPTIONS = [  # (name, pattern on a line of code)
    ("credential compiled into the page", r"\bTOKEN\b"),
    ("mock data stands in when the API fails", r"\bMOCK_\w+"),
    ("money is a float of dollars", r"\b(price|cost)\b|toFixed|/ 100|stockValue|poTotal"),
    ("approval changes only local state", r"\bapprov"),
    ("polls the API every 2 seconds", r"setInterval|clearInterval"),
    ("styles are inline literals", r"style=\{\{"),
    ("API host is hard-coded", r"localhost:\d+|\bAPI\b"),
]


def audit(root: Path) -> None:
    files = [p for p in root.rglob("*.tsx")]
    code = [(p, n, line) for p in files for n, line in enumerate(p.read_text().splitlines(), 1)
            if line.strip() and not line.strip().startswith("//")]
    print(f"{len(files)} source file(s), {len(code)} lines of code, "
          f"{len(list(root.rglob('*.test.*')))} test files")
    touched = set()
    for name, pattern in ASSUMPTIONS:
        hits = {(p, n) for p, n, line in code if re.search(pattern, line)}
        touched |= hits
        print(f"  {len(hits):3} lines  {100 * len(hits) // len(code):3}%  {name}")
    print(f"  {len(touched):3} lines  {100 * len(touched) // len(code):3}%  touch at least one")
    deps = json.loads((root / "package.json").read_text())["dependencies"]
    imported = {m.split("/")[0] for p in files for m in re.findall(r'from "([^"./][^"]*)"', p.read_text())}
    for dep, spec in deps.items():
        notes = [n for n, bad in [("unpinned", spec == "latest" or spec.startswith("^")),
                                  ("never imported", dep not in imported)] if bad]
        if notes:
            print(f"  dependency {dep} {spec}: {', '.join(notes)}")
    if not (root / "package-lock.json").exists():
        print("  no lockfile")


if __name__ == "__main__":
    audit(Path(sys.argv[1] if len(sys.argv) > 1 else "prototype"))
