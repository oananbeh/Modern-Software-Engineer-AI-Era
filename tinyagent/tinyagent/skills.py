"""Skills for tinyagent (Section 4.2.1).

A skill is a directory with a SKILL.md file: YAML-style frontmatter (name, description)
and a Markdown body. tinyagent puts only each skill's name and description in the
context, and adds one tool, load_skill, that returns the body when the model asks.
Supporting files are read later with read_file, if the body tells the model to.
"""
import re
from dataclasses import dataclass
from pathlib import Path

from .tools import ROOT

NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")     # Agent Skills spec: 1-64 chars


@dataclass
class Skill:
    name: str
    description: str
    path: Path

    def body(self) -> str:
        return self.path.read_text().split("---", 2)[2].strip()


def _frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with a --- line")
    head = text.split("---", 2)[1]
    return dict(line.split(":", 1) for line in head.strip().splitlines() if ":" in line)


def discover(*dirs: Path) -> tuple[dict[str, Skill], list[str]]:
    """Find skills under each directory; return valid skills and problems found."""
    skills, problems = {}, []
    for d in dirs:
        for f in sorted(d.glob("*/SKILL.md")):
            try:
                meta = {k.strip(): v.strip() for k, v in _frontmatter(f.read_text()).items()}
            except ValueError as exc:
                problems.append(f"{f}: {exc}")
                continue
            name, desc = meta.get("name", ""), meta.get("description", "")
            if not (NAME.match(name) and len(name) <= 64 and name == f.parent.name):
                problems.append(f"{f}: name {name!r} must be lowercase-hyphenated and match its folder")
            elif not 0 < len(desc) <= 1024:
                problems.append(f"{f}: description must be 1-1024 characters")
            elif name in skills:
                problems.append(f"{f}: duplicate name {name!r}; keeping {skills[name].path}")
            else:
                skills[name] = Skill(name, desc, f)
    return skills, problems


def catalog(skills: dict[str, Skill]) -> str:
    lines = [f"- {s.name}: {s.description}" for s in skills.values()]
    return "Skills you can load with load_skill when a task matches:\n" + "\n".join(lines)


LOAD_SKILL = {
    "name": "load_skill",
    "description": "Load the full instructions of one skill from the skills list. Call it "
                   "before starting a task that matches a skill's description.",
    "input_schema": {"type": "object", "required": ["name"],
                     "properties": {"name": {"type": "string"}}},
}


def with_skills(tools: list, execute, skills: dict[str, Skill]):
    """Return (tools, execute) with load_skill added."""
    def run(call) -> dict:
        if call.name != "load_skill":
            return execute(call)
        skill = skills.get(call.input.get("name", ""))
        result = {"type": "tool_result", "tool_use_id": call.id}
        if skill is None:
            return result | {"content": f"No skill named {call.input.get('name')!r}. "
                                        f"Available: {', '.join(skills)}", "is_error": True}
        folder = skill.path.parent
        if folder.is_relative_to(ROOT):
            folder = folder.relative_to(ROOT)
        return result | {"content": f"Skill directory: {folder}\n\n{skill.body()}"}
    return tools + [LOAD_SKILL], run
