"""Documentation checks a program can run: docstring arguments, executable examples (7.3.2)."""
import ast
import doctest
import io
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO))


def docstring_args(fn: ast.FunctionDef) -> set[str] | None:
    doc = ast.get_docstring(fn) or ""
    if "Args:" not in doc:
        return None
    section = doc.split("Args:", 1)[1].split("\n\n", 1)[0]
    return set(re.findall(r"^\s+(\w+):", section, re.M))


problems = 0
for path in sorted(REPO.rglob("*.py")):
    rel = path.relative_to(REPO)
    if rel.parts[0] in ("tests", "tools"):
        continue
    for fn in ast.walk(ast.parse(path.read_text())):
        if isinstance(fn, ast.FunctionDef) and (documented := docstring_args(fn)) is not None:
            params = {a.arg for a in fn.args.args}
            for name in sorted(params - documented):
                print(f"{rel}:{fn.lineno}: {fn.name}: parameter {name!r} not documented")
            for name in sorted(documented - params):
                print(f"{rel}:{fn.lineno}: {fn.name}: documents {name!r}, which does not exist")
            problems += len(params ^ documented)

for doc in sorted((REPO / "docs").glob("*.md")):
    out = io.StringIO()
    with redirect_stdout(out):
        failed, tried = doctest.testfile(str(doc), module_relative=False,
                                         optionflags=doctest.REPORT_ONLY_FIRST_FAILURE)
    status = "ok" if not failed else f"{failed} of {tried} examples FAIL"
    print(f"{doc.relative_to(REPO)}: {status}")
    for m in re.finditer(r"Failed example:\n\s+(.*)\nExpected:\n\s+(.*)\nGot:\n\s+(.*)",
                         out.getvalue()):
        print(f"    {m.group(1)}  expected {m.group(2)}, got {m.group(3)}")
    problems += failed
sys.exit(1 if problems else 0)
