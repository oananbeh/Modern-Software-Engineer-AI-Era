"""What configuration costs per session (Sections 4.1.2 and 4.2.1).

Estimates tokens as bytes / 4 and multiplies always-loaded items by the number of
model calls in a session. Prices are not applied; see code/ch03/context_budget.py.
Usage: python3 context_cost.py REPO [CALLS]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tinyagent"))
from tinyagent.memory import load_memory          # noqa: E402
from tinyagent.skills import catalog, discover    # noqa: E402


def tokens(text: str) -> int:
    return len(text.encode()) // 4


def main(repo: Path, calls: int) -> None:
    memory, _ = load_memory(repo)
    skills, _ = discover(repo / ".claude" / "skills")
    always = tokens(memory) + tokens(catalog(skills))
    on_demand = sum(tokens(s.body()) for s in skills.values()) + sum(
        tokens(f.read_text()) for s in skills.values()
        for f in s.path.parent.rglob("*") if f.is_file() and f.name != "SKILL.md")
    loaded_at = calls // 2                       # the skill is needed halfway through
    print(f"instruction file {tokens(memory):,} + skill listing {tokens(catalog(skills)):,}"
          f" = {always:,} tokens on every call")
    print(f"skill body and files: {on_demand:,} tokens, only after the skill is loaded\n")
    print(f"{'session of ' + str(calls) + ' calls':34} {'all in AGENTS.md':>17} {'AGENTS.md + skill':>18}")
    inline = (tokens(memory) + on_demand) * calls
    print(f"{'task does not need the skill':34} {inline:17,} {always * calls:18,}")
    print(f"{'task loads it at call ' + str(loaded_at + 1):34} {inline:17,}"
          f" {always * calls + on_demand * (calls - loaded_at):18,}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 40)
