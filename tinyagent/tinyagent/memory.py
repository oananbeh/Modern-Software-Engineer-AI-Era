"""Project memory for tinyagent (Section 4.1.1).

Reads AGENTS.md files from the repository root down to the working directory,
inlines @imports, and prepends the result to the first user message.
"""
import re
from pathlib import Path

NAMES = ("AGENTS.md",)              # the only file name tinyagent reads
MAX_BYTES = 32 * 1024               # same default as Codex's project_doc_max_bytes
MAX_HOPS = 4                        # same import depth as Claude Code
IMPORT = re.compile(r"^@(\S+)\s*$", re.MULTILINE)


def _expand(path: Path, root: Path, hops: int = 0) -> str:
    text = path.read_text()
    if hops >= MAX_HOPS:
        return text

    def inline(m):
        target = (path.parent / m.group(1)).resolve()
        if not target.is_relative_to(root) or not target.is_file():
            return m.group(0)                       # leave it visible, do not follow it
        return _expand(target, root, hops + 1)
    return IMPORT.sub(inline, text)


def load_memory(root: Path, cwd: Path | None = None) -> tuple[str, list[str]]:
    """Concatenate instruction files root-first; nearer files come later and win."""
    root = root.resolve()
    cwd = (cwd or root).resolve()
    dirs = [root] + [root / p for p in _parts_between(root, cwd)]
    parts, sources, size = [], [], 0
    for d in dirs:
        for name in NAMES:
            f = d / name
            if f.is_file() and f.stat().st_size:
                text = _expand(f, root)
                if size + len(text.encode()) > MAX_BYTES:
                    sources.append(f"{f.relative_to(root)} (SKIPPED: over {MAX_BYTES} bytes)")
                    continue
                parts.append(f"<!-- from {f.relative_to(root)} -->\n{text.strip()}")
                sources.append(str(f.relative_to(root)))
                size += len(text.encode())
    return "\n\n".join(parts), sources


def _parts_between(root: Path, cwd: Path) -> list[Path]:
    rel = cwd.relative_to(root)
    return [Path(*rel.parts[: i + 1]) for i in range(len(rel.parts))]


def with_memory(task: str, root: Path, cwd: Path | None = None) -> str:
    memory, _ = load_memory(root, cwd)
    if not memory:
        return task
    return f"<project-instructions>\n{memory}\n</project-instructions>\n\n{task}"
