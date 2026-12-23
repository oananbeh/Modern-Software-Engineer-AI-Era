"""Check dashboard source against the design system: tokens for values, components for controls.

T1 raw color      a hex, rgb(), or hsl() color outside tokens.css
T2 raw size       a px length outside tokens.css
T3 raw control    <button>, <input>, <select>, <textarea>, or <table> outside components/
T4 unknown token  var(--name) where --name is not defined in tokens.css
Exits 1 if anything is found.
"""
import re
import sys
from pathlib import Path

COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla)\(")
SIZE = re.compile(r"(?<![\w-])\d+(?:\.\d+)?px\b")
CONTROL = re.compile(r"<(button|input|select|textarea|table)\b")
VAR = re.compile(r"var\(--([\w-]+)\)")


def lint(src: Path) -> list[str]:
    defined = set(re.findall(r"--([\w-]+):", (src / "tokens.css").read_text()))
    findings = []
    for path in sorted(p for p in src.rglob("*") if p.suffix in {".tsx", ".ts", ".css"}):
        rel = path.relative_to(src).as_posix()
        if rel == "tokens.css":
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            code = line.split("//")[0]
            findings += [f"{rel}:{n}: T1 raw color {m.group(0)}" for m in COLOR.finditer(code)]
            findings += [f"{rel}:{n}: T2 raw size {m.group(0)}" for m in SIZE.finditer(code)]
            if not rel.startswith("components/"):
                findings += [f"{rel}:{n}: T3 raw <{m.group(1)}>; use the component"
                             for m in CONTROL.finditer(code)]
            findings += [f"{rel}:{n}: T4 unknown token --{m.group(1)}"
                         for m in VAR.finditer(code) if m.group(1) not in defined]
    return findings


if __name__ == "__main__":
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "../stockroom-ch08/dashboard/src")
    found = lint(src)
    print("\n".join(found) or "token_lint: clean")
    sys.exit(1 if found else 0)
