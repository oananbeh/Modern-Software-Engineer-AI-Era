"""Judge a test suite by line coverage and mutation score (standard library only).

usage: python3 measure.py REPO MODULE TESTFILE [TESTFILE ...]
"""
import ast
import copy
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SWAP = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
        ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Add: ast.Sub, ast.Sub: ast.Add,
        ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult}


def sites(tree: ast.Module) -> list[ast.AST]:
    """Nodes a mutant may change: comparisons, arithmetic, integer constants."""
    return [n for n in ast.walk(tree)
            if isinstance(n, (ast.Compare, ast.BinOp))
            or (isinstance(n, ast.Constant) and type(n.value) is int)]


def mutants(tree):
    """Yield (description, mutated tree), one change per mutant."""
    for i, node in enumerate(sites(tree)):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
            options = [("ops", [SWAP[type(node.ops[0])]()])]
        elif isinstance(node, ast.BinOp) and type(node.op) in SWAP:
            options = [("op", SWAP[type(node.op)]())]
        elif isinstance(node, ast.Constant):         # an integer constant
            options = [("value", node.value + 1), ("value", node.value - 1)]
        else:
            options = []
        for attr, new in options:
            t = copy.deepcopy(tree)
            target = sites(t)[i]
            old = ast.unparse(target)
            setattr(target, attr, new)
            yield f"line {target.lineno}: {old} -> {ast.unparse(target)}", t


ENV = os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}   # a stale .pyc would hide a mutant


def run_tests(repo: Path, tests: list[str]) -> bool:
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                           *tests], cwd=repo, env=ENV, capture_output=True, text=True, timeout=60, check=False)
    return done.returncode == 0


def line_coverage(repo: Path, module: str, tests: list[str]) -> tuple[int, int]:
    """Executable lines of MODULE run by TESTS, using sys.settrace in a child process."""
    target = str((repo / module).resolve())
    probe = (
        "import sys, pytest\n"
        f"hit = set(); T = {target!r}\n"
        "def tr(frame, event, arg):\n"
        "    if frame.f_code.co_filename == T: hit.add(frame.f_lineno)\n"
        "    return tr\n"
        "sys.settrace(tr)\n"
        f"pytest.main(['-q', '-p', 'no:cacheprovider', *{tests!r}])\n"
        "sys.settrace(None)\n"
        "print('HIT', sorted(hit))\n")
    out = subprocess.run([sys.executable, "-c", probe], cwd=repo, capture_output=True, text=True, check=False)
    hit = set(eval(out.stdout.split("HIT", 1)[1]))
    code = compile((repo / module).read_text(), target, "exec")
    lines = set()
    def walk(c):
        for _, _, line in c.co_lines():
            if line:
                lines.add(line)
        for k in c.co_consts:
            if hasattr(k, "co_lines"):
                walk(k)
    walk(code)
    body = {n.lineno for n in ast.walk(ast.parse((repo / module).read_text()))
            if isinstance(n, ast.stmt) and not isinstance(n, (ast.Import, ast.ImportFrom))}
    executable = lines & body
    return len(executable & hit), len(executable)


def main(repo: str, module: str, *tests: str) -> None:
    repo = Path(repo).resolve()
    tests = [str(Path(t).resolve()) for t in tests]
    print(f"suite: {', '.join(Path(t).name for t in tests)}")
    covered, total = line_coverage(repo, module, tests)
    print(f"  line coverage of {module}: {covered}/{total}")
    if not run_tests(repo, tests):
        out = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                              *tests], cwd=repo, capture_output=True, text=True, check=False).stdout
        failed = [l.split("::")[-1].split(" ")[0] for l in out.splitlines()
                  if l.startswith("FAILED")]
        print(f"  FAILS on current code: {', '.join(failed)}")
        print("  mutation score: not computed (a mutant is only meaningful against a passing suite)")
        return
    tree = ast.parse((repo / module).read_text())
    killed, survived = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        copy_root = Path(tmp) / "repo"
        shutil.copytree(repo, copy_root, ignore=shutil.ignore_patterns("__pycache__", ".*"))
        for desc, t in mutants(tree):
            (copy_root / module).write_text(ast.unparse(t))
            if run_tests(copy_root, tests):
                survived.append(desc)
            else:
                killed += 1
    n = killed + len(survived)
    print(f"  mutation score: {killed}/{n} killed ({100 * killed / n:.0f}%)")
    for s in survived:
        print(f"    survived  {s}")


if __name__ == "__main__":
    main(*sys.argv[1:])
