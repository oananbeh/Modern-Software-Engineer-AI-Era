"""Turn tokens.json (Design Tokens Format Module 2025.10) into CSS custom properties."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def flatten(group: dict, prefix: list[str]) -> list[tuple[str, str]]:
    out = []
    for key, node in group.items():
        if key.startswith("$"):
            continue
        if "$value" in node:
            value = node["$value"]
            out.append(("-".join(prefix + [key]), ", ".join(value) if isinstance(value, list) else value))
        else:
            out += flatten(node, prefix + [key])
    return out


def main(src: Path = HERE / "tokens.json", dest: Path = HERE / "src" / "tokens.css") -> None:
    pairs = flatten(json.loads(src.read_text()), [])
    lines = [f"  --{name}: {value};" for name, value in pairs]
    dest.write_text("/* Generated from tokens.json by build_tokens.py. Do not edit. */\n"
                    ":root {\n" + "\n".join(lines) + "\n}\n")
    print(f"{len(pairs)} tokens -> {dest.name}")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
