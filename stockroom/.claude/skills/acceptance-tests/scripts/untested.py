#!/usr/bin/env python3
"""List acceptance criteria in a spec that no test is tagged with.

Usage: untested.py SPEC TESTS [--stub]
"""
import ast
import re
import sys
from pathlib import Path

spec, tests = Path(sys.argv[1]), Path(sys.argv[2])
wanted = dict(re.findall(r"^\s*-\s*(AC-\d+):\s*(.+)$", spec.read_text(), re.MULTILINE))
tagged = set()
if tests.exists():
    for node in ast.walk(ast.parse(tests.read_text())):
        if isinstance(node, ast.FunctionDef):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and dec.args and isinstance(dec.args[0], ast.Constant):
                    tagged.add(dec.args[0].value)
missing = [ac for ac in wanted if ac not in tagged]
for ac in missing:
    print(f"{ac} untested: {wanted[ac][:90]}")
    if "--stub" in sys.argv:
        slug = re.sub(r"\W+", "_", wanted[ac].lower())[:40].strip("_")
        print(f'\n@crit("{ac}")\ndef test_{slug}(db):\n    conn, _ = db\n    raise NotImplementedError\n')
sys.exit(1 if missing else 0)
