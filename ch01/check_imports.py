"""Flag imports in generated code that do not resolve in this environment (Listing 1.4).

Usage: python3 check_imports.py FILE.py
A name that does not resolve may be a package the model invented. A name that
does resolve is not proof of safety: an attacker may have registered it.
"""
import ast
import importlib.util
import sys


def imported_modules(source: str) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def unresolved(source: str) -> list[str]:
    return sorted(n for n in imported_modules(source)
                  if importlib.util.find_spec(n) is None)


if __name__ == "__main__":
    missing = unresolved(open(sys.argv[1], encoding="utf-8").read())
    for name in missing:
        print(f"UNRESOLVED import: {name}  (check the registry by hand before installing)")
    sys.exit(1 if missing else 0)
