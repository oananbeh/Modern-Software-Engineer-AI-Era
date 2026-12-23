"""Check that every acceptance criterion in a spec has at least one test tagged with it,
and that no test cites a criterion the spec does not define. Exit status 1 on a gap.

    python3 spec_trace.py specs/cancel-order.md tests/test_cancel_order.py"""
import ast
import re
import sys
from collections import defaultdict
from pathlib import Path


def criteria(spec: str) -> set[str]:
    return set(re.findall(r"^\s*-\s*(AC-\d+):", spec, flags=re.MULTILINE))


def tagged_tests(source: str) -> dict[str, list[str]]:
    tags = defaultdict(list)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and dec.args and isinstance(dec.args[0], ast.Constant):
                    tags[dec.args[0].value].append(node.name)
    return tags


def main(spec_path: str, test_path: str) -> int:
    defined = criteria(Path(spec_path).read_text())
    tags = tagged_tests(Path(test_path).read_text())
    untested = sorted(defined - tags.keys(), key=lambda c: int(c[3:]))
    unknown = sorted(tags.keys() - defined)
    for c in sorted(defined, key=lambda c: int(c[3:])):
        print(f"{c:<6} {', '.join(tags.get(c, [])) or 'NO TEST'}")
    for c in unknown:
        print(f"{c:<6} cited by {', '.join(tags[c])} but not in the spec")
    return 1 if untested or unknown else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
