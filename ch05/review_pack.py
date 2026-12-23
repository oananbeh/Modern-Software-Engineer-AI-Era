"""Summarize a delegated branch for review: what changed, what changed outside
the brief, which tests got weaker, and whether the check passes.

    python3 review_pack.py REPO BRIEF.md BRANCH [--base main]
"""
import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

WEAKER = [(r"^\+.*pytest\.mark\.(skip|xfail)", "test skipped or marked xfail"),
          (r"^-\s*assert\b", "assertion removed"),
          (r"^-\s*def test_\w+", "test function removed"),
          (r"^\+.*\bpragma: no cover\b", "coverage exclusion added")]
SENSITIVE = [(r"^[+-].*CREATE TABLE", "schema text changed"),
             (r"^\+\s*(import|from)\s+(requests|httpx|urllib3)\b", "network library imported")]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True).stdout


def scope(brief: str) -> list[str]:
    m = re.search(r"^Files:\s*(.+)$", brief, re.MULTILINE)
    return [g.strip().split(" ")[0] for g in m.group(1).split(",")] if m else []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("brief", type=Path)
    ap.add_argument("branch")
    ap.add_argument("--base", default="main")
    a = ap.parse_args()
    a.repo = a.repo.resolve()                # git -C and cwd= must agree on where the worktree is
    allowed = scope(a.brief.read_text())
    rng = f"{a.base}...{a.branch}"
    print(f"branch {a.branch}: {git(a.repo, 'diff', '--shortstat', rng).strip()}")
    findings = []
    for line in git(a.repo, "diff", "--name-status", rng).splitlines():
        status, path = line.split("\t")[0], line.split("\t")[-1]
        inside = any(fnmatch.fnmatch(path, g) for g in allowed)
        print(f"  {status} {path:<28} {'in brief' if inside else 'OUTSIDE BRIEF'}")
        diff = git(a.repo, "diff", rng, "--", path).splitlines()
        for pattern, what in WEAKER + SENSITIVE:
            hits = [d for d in diff if re.search(pattern, d)]
            if hits:
                findings.append(f"{path}: {what}: {hits[0][1:].strip()[:60]}")
    for f in findings:
        print(f"  ! {f}")
    tree = a.repo.parent / f".review-{a.branch.replace('/', '-')}"
    git(a.repo, "worktree", "add", "--detach", "-q", str(tree), a.branch)
    try:
        done = subprocess.run([sys.executable, "-m", "tools.check"], cwd=tree,
                              capture_output=True, text=True)
        print(f"check on {a.branch}: {done.stdout.strip().splitlines()[-1]}")
    finally:
        git(a.repo, "worktree", "remove", "--force", str(tree))
    return 1 if findings or done.returncode else 0


if __name__ == "__main__":
    sys.exit(main())
