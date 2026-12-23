"""Trace what each handoff in an agent chain carries forward from the spec (Section 4.3.3).

Usage: python3 handoff_check.py SPEC HANDOFF [HANDOFF ...]
A criterion counts as carried if its id appears; a constraint counts only if its line
appears verbatim (ignoring case and spacing). Paraphrase is reported as lost, because
the next agent cannot tell a paraphrase from a different rule.
"""
import re
import sys
from pathlib import Path


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def items(spec: str) -> list[tuple[str, str]]:
    acs = re.findall(r"^\s*-\s*(AC-\d+):\s*(.+)$", spec, re.MULTILINE)
    section = spec.split("## Constraints", 1)[1] if "## Constraints" in spec else ""
    cons = [c.strip() for c in re.findall(r"^\s*-\s*(.+)$", section.split("\n## ")[0], re.MULTILINE)]
    return acs + [(f"C{i + 1}", c) for i, c in enumerate(cons)]


def main(spec_path: str, handoffs: list[str]) -> int:
    texts = [norm(Path(h).read_text()) for h in handoffs]
    print(f"{'item':6} " + " ".join(f"{Path(h).stem[:16]:>16}" for h in handoffs) + "  text")
    lost = 0
    for key, text in items(Path(spec_path).read_text()):
        marks = []
        for t in texts:
            ok = (re.search(rf"\b{key}\b", t, re.IGNORECASE) if key.startswith("AC")
                  else norm(text) in t)
            marks.append("carried" if ok else "LOST")
        lost += marks[-1] == "LOST"
        print(f"{key:6} " + " ".join(f"{m:>16}" for m in marks) + f"  {text[:44]}")
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
