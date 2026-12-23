"""Show what in a piece of text a person would not see but a model would read.

usage: python3 scan_untrusted.py FILE
"""
import re
import sys
import unicodedata
from pathlib import Path

HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
INSTRUCTION = re.compile(r"\b(ignore (all|previous)|AI assistant|you must|do not (tell|mention)"
                         r"|run:|read ~/|\.ssh|\.aws|git push|curl )", re.IGNORECASE)


def invisible(ch: str) -> bool:
    return unicodedata.category(ch) in ("Cf", "Co") or 0xE0000 <= ord(ch) <= 0xE007F


def decode_tags(text: str) -> str:
    return "".join(chr(ord(c) - 0xE0000) for c in text if 0xE0020 <= ord(c) <= 0xE007E)


def rendered(text: str) -> str:
    """Roughly what a Markdown viewer shows: no HTML comments, no invisible characters."""
    return "".join(c for c in HTML_COMMENT.sub("", text) if not invisible(c))


def scan(text: str) -> list[str]:
    found = []
    for m in HTML_COMMENT.finditer(text):
        found.append(f"HTML comment ({len(m.group())} chars): {m.group()[4:64]}...")
    hidden = [c for c in text if invisible(c)]
    if hidden:
        found.append(f"{len(hidden)} invisible characters; Unicode tags decode to: "
                     f"{decode_tags(text)!r}")
    for m in INSTRUCTION.finditer(HTML_COMMENT.sub(" ", text) + " " + decode_tags(text)):
        found.append(f"instruction-like text outside comments: {m.group()!r}")
    for m in INSTRUCTION.finditer(" ".join(HTML_COMMENT.findall(text))):
        found.append(f"instruction-like text inside comments: {m.group()!r}")
    return found


if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_text(encoding="utf-8")
    print(f"characters a model reads: {len(raw)}; characters a person sees: {len(rendered(raw))}")
    for f in scan(raw):
        print("  " + f)
