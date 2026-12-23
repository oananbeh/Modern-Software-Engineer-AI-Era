"""Flag test functions whose passing says little about the code they test.

usage: python3 weak_tests.py MODULE_UNDER_TEST TESTFILE [TESTFILE ...]
MODULE_UNDER_TEST is a dotted name such as orders.place.
"""
import ast
import sys
from pathlib import Path


def names_called(node: ast.AST) -> set[str]:
    return {ast.unparse(n.func).split(".")[-1] for n in ast.walk(node) if isinstance(n, ast.Call)}


def is_none_check(test: ast.expr) -> bool:
    return (isinstance(test, ast.Compare) and isinstance(test.ops[0], (ast.IsNot, ast.NotEq))
            and ast.unparse(test.comparators[0]) == "None")


def is_equality(test: ast.expr) -> bool:
    return isinstance(test, ast.Compare) and isinstance(test.ops[0], ast.Eq)


def production(imported: dict[str, str]) -> set[str]:
    """Names the test file imports from the code base (not from unittest)."""
    return {name for name, mod in imported.items() if not mod.startswith("unittest")}


def check(fn, module, imported):
    found = []
    asserts = [n for n in ast.walk(fn) if isinstance(n, ast.Assert)]
    raises = [n for n in ast.walk(fn) if isinstance(n, ast.With)
              and "raises" in ast.unparse(n.items[0].context_expr)]
    if not asserts and not raises:
        found.append("no assertion: passes unless the code raises")
    for d in fn.decorator_list:
        if "patch" in ast.unparse(d) and module in ast.unparse(d):
            found.append(f"mocks part of the module under test: {ast.unparse(d)}")
    for n in ast.walk(fn):
        if isinstance(n, ast.ExceptHandler) and (n.type is None or
                                                 ast.unparse(n.type) == "Exception"):
            found.append("catches every exception: the failure it tests cannot fail the test")
    for a in asserts:
        if is_none_check(a.test):
            found.append(f"weak oracle: {ast.unparse(a.test)}")
        if is_equality(a.test) and names_called(a.test.comparators[0]) & production(imported):
            found.append(f"expected value computed by production code: "
                         f"{ast.unparse(a.test.comparators[0])}")
    return found


def main(module: str, *files: str) -> int:
    flagged = 0
    for f in files:
        tree = ast.parse(Path(f).read_text())
        imported = {a.asname or a.name: n.module for n in ast.walk(tree)
                    if isinstance(n, ast.ImportFrom) for a in n.names}
        for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef)
                   and n.name.startswith("test")]:
            for problem in check(fn, module, imported):
                flagged += 1
                print(f"{Path(f).name}:{fn.lineno} {fn.name}: {problem}")
    print(f"{flagged} finding(s)")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
