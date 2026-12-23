"""A minimal AI review pipeline: gather context, ask a model, keep checkable comments (7.2.1)."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

NIT_CAP = 1


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True).stdout


def added_lines(diff: str) -> dict[str, set[int]]:
    """New-file line numbers of every added line, per file."""
    out, path, n = {}, None, 0
    for ln in diff.splitlines():
        if ln.startswith("+++ b/"):
            path = ln[6:]
            out[path] = set()
        elif m := re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", ln):
            n = int(m.group(1))
        elif path and ln.startswith("+"):
            out[path].add(n)
            n += 1
        elif path and not ln.startswith("-"):
            n += 1
    return out


def changed_functions(source: str, lines: set[int]) -> list[str]:
    """Whole functions that contain a changed line: the unit a reviewer reasons about."""
    return [ast.get_source_segment(source, f) for f in ast.walk(ast.parse(source))
            if isinstance(f, ast.FunctionDef) and lines & set(range(f.lineno, f.end_lineno + 1))]


def build_prompt(repo: Path, base: str, branch: str) -> tuple[str, dict]:
    diff = git(repo, "diff", "-U3", f"{base}...{branch}")
    added = added_lines(diff)
    rules = git(repo, "show", f"{base}:REVIEW.md")          # never the branch's own copy
    note = "REVIEW.md read from base"
    if "REVIEW.md" in added:
        note += "; the branch changes REVIEW.md, and that change is ignored"
    parts, specs = [f"# Review instructions\n{rules}", f"# Diff\n{diff}"], set()
    for path, lines in added.items():
        if path.endswith(".py") and not path.startswith("tests/"):
            src = git(repo, "show", f"{branch}:{path}")
            parts += [f"# Changed function in {path}\n{fn}" for fn in changed_functions(src, lines)]
            specs |= set(re.findall(r"specs/[\w-]+\.md", src))
    parts += [f"# Spec {s}\n{git(repo, 'show', f'{base}:{s}')}" for s in sorted(specs)]
    parts.append('Reply with a JSON list of {"path", "line", "severity": "important"|"nit", '
                 '"quote": exact text from that line, "body"}.')
    prompt = "\n\n".join(parts)
    return prompt, {"added": added, "note": note, "specs": sorted(specs), "chars": len(prompt)}


def source(repo: Path, branch: str, path: str) -> list[str]:
    return git(repo, "show", f"{branch}:{path}").splitlines()


def validate(comments: list[dict], repo: Path, branch: str, added: dict) -> list[tuple]:
    """Keep a comment only if it points at an added line and quotes what is there."""
    seen, nits, out = set(), 0, []
    for c in comments:
        where = (c["path"], c["line"])
        if c["line"] not in added.get(c["path"], set()):
            verdict = "dropped: line not changed in this diff"
        elif c["quote"] not in source(repo, branch, c["path"])[c["line"] - 1]:
            verdict = "dropped: quote not found on that line"
        elif where in seen:
            verdict = "dropped: duplicate location"
        elif c["severity"] == "nit" and nits >= NIT_CAP:
            verdict = "dropped: nit cap"
        else:
            verdict = "kept"
            nits += c["severity"] == "nit"
        seen.add(where)
        out.append((verdict, c))
    return out


if __name__ == "__main__":
    repo, base, branch, reply = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
    prompt, info = build_prompt(repo, base, branch)
    print(f"context: {info['chars']:,} chars; {info['note']}; specs: {', '.join(info['specs'])}")
    comments = json.loads(Path(reply).read_text())        # a model's reply; here a stand-in file
    for verdict, c in validate(comments, repo, branch, info["added"]):
        print(f"{verdict:<40} {c['path']}:{c['line']}  {c['body'][:44]}")
