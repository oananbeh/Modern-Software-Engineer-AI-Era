"""Check an agent instruction file against the repository it describes (Section 4.1.3).

Usage: python3 memory_check.py [--run] REPO [FILE]
FILE defaults to CLAUDE.md. Imports written as @path are followed up to four hops,
as Claude Code does. Exits 1 if any reference is stale or the file is over budget.
"""
import re
import shlex
import subprocess
import sys
from pathlib import Path

MAX_LINES = 200          # Claude Code's documented target per file, as of November 2026
IMPORT = re.compile(r"^@(\S+)\s*$", re.MULTILINE)
TICKED = re.compile(r"`([^`\n]+)`")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def expand(path: Path, depth: int = 0) -> str:
    """Return the file's text with @imports inlined, at most four hops deep."""
    text = path.read_text()
    if depth >= 4:
        return text
    return IMPORT.sub(lambda m: expand((path.parent / m.group(1)).resolve(), depth + 1), text)


DEFN = re.compile(r"^\s*(?:def|class)\s+(\w+)|^(\w+)\s*=", re.MULTILINE)


def defined_names(repo: Path) -> set[str]:
    """Every function, class, and module-level name defined in the repository."""
    return {a or b for f in repo.rglob("*.py") for a, b in DEFN.findall(f.read_text())}


def check(repo: Path, text: str, run: bool) -> list[str]:
    problems, names = [], defined_names(repo)
    for ref in dict.fromkeys(TICKED.findall(text)):
        if ref.startswith(("python3 ", "pytest", "make ", "npm ")):
            for arg in shlex.split(ref)[1:]:
                if re.search(r"\.(py|md|toml)$", arg) and not (repo / arg).exists():
                    problems.append(f"command `{ref}`: {arg} does not exist")
            if run:
                done = subprocess.run(ref, shell=True, cwd=repo, capture_output=True, timeout=300)
                if done.returncode:
                    problems.append(f"command `{ref}` exited {done.returncode}")
        elif "/" in ref or re.search(r"\.(py|md|toml|json)$", ref):
            if not any(repo.glob(ref.rstrip("/"))):
                problems.append(f"path `{ref}` does not exist")
        elif IDENT.match(ref) and ("_" in ref or ref.isupper()) and ref not in names:
            problems.append(f"name `{ref}` is not defined anywhere in the code")
    lines = text.count("\n") + 1
    if lines > MAX_LINES:
        problems.append(f"{lines} lines after imports; target is {MAX_LINES}")
    return problems


def main(argv: list[str]) -> int:
    run = "--run" in argv
    args = [a for a in argv if a != "--run"]
    repo = Path(args[0]).resolve()
    target = repo / (args[1] if len(args) > 1 else "CLAUDE.md")
    text = expand(target)
    problems = check(repo, text, run)
    print(f"{target.name}: {text.count(chr(10)) + 1} lines, ~{len(text.encode()) // 4} tokens after imports")
    for p in problems:
        print("  STALE" if "exist" in p or "defined" in p or "exited" in p else "  SIZE", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
