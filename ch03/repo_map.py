"""Build a compact map of a Python repository, rank files against a task description,
and list call sites of a function. Standard library only.

    python3 repo_map.py map                       # signatures and docstrings
    python3 repo_map.py rank "cancel an order"    # files ordered by relevance
    python3 repo_map.py callers release_stock     # where a function is called
Set REPO_MAP_SKIP=a.py,dir/ to hide files or directories, e.g. to view the
repository as it was before a feature landed."""
import ast
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "stockroom-ch05"   # sh ../checkpoint.sh ch05


SKIP = [s for s in os.environ.get("REPO_MAP_SKIP", "").split(",") if s]   # paths to hide


def hidden(rel: str) -> bool:
    """True for a path listed in REPO_MAP_SKIP; an entry ending in / hides a directory."""
    return any(rel == s or (s.endswith("/") and rel.startswith(s)) for s in SKIP)


def py_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.py")
                  if p.stat().st_size and not hidden(str(p.relative_to(ROOT))))


def outline(path: Path) -> list[str]:
    lines = []
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            sig = ast.unparse(node.args) if isinstance(node, ast.FunctionDef) else ""
            doc = (ast.get_docstring(node) or "").split("\n")[0]
            kind = "def" if isinstance(node, ast.FunctionDef) else "class"
            lines.append(f"  {kind} {node.name}({sig})" + (f"  # {doc}" if doc else ""))
    return lines


def words(text: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Za-z]+", text.replace("_", " "))
            if len(w) > 2]


def rank(task: str, top: int = 5) -> list[tuple[float, str]]:
    docs = {p: Counter(words(p.read_text())) for p in py_files()}
    df = Counter(w for c in docs.values() for w in c)
    query = set(words(task))
    scored = []
    for p, counts in docs.items():
        score = sum((1 + math.log(counts[w])) * math.log(len(docs) / df[w])
                    for w in query if counts[w])
        scored.append((round(score, 2), str(p.relative_to(ROOT))))
    return sorted(scored, reverse=True)[:top]


def callers(name: str) -> list[str]:
    hits = []
    for p in py_files():
        for node in ast.walk(ast.parse(p.read_text())):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(
                    node.func, "attr", None)) == name:
                hits.append(f"{p.relative_to(ROOT)}:{node.lineno}")
    return hits


if __name__ == "__main__":
    cmd, arg = sys.argv[1], " ".join(sys.argv[2:])
    if cmd == "map":
        full = sum(len(p.read_bytes()) for p in py_files()) // 4
        text = "\n".join(f"{p.relative_to(ROOT)}\n" + "\n".join(outline(p))
                         for p in py_files() if outline(p))
        print(text)
        print(f"\n[map ~{len(text.encode()) // 4:,} tokens; full source ~{full:,} tokens]")
    elif cmd == "rank":
        for score, rel in rank(arg):
            print(f"{score:6.2f}  {rel}")
    elif cmd == "callers":
        print("\n".join(callers(arg)) or "no call sites")
