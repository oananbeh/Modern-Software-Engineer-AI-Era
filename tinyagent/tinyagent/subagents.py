"""Subagents for tinyagent (Section 4.3).

A subagent is one more call to run(): a fresh history, its own system prompt, its own
tool list. Only its final text comes back, and it is also written to a handoff file so
a person, or the next role, can read exactly what was passed on.
"""
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .loop import Limits, run
from .tools import ROOT, TOOLS, run_tool

RUN_TESTS = {
    "name": "run_tests",
    "description": "Run the repository's pytest suite and return the last 60 lines of output.",
    "input_schema": {"type": "object", "properties": {}},
}


def _run_tests() -> str:
    done = subprocess.run(["python3", "-m", "pytest", "-q"], cwd=ROOT,
                          capture_output=True, text=True, timeout=300)
    return f"exit {done.returncode}\n" + "\n".join(done.stdout.splitlines()[-60:])


@dataclass
class Role:
    name: str
    system: str
    tools: tuple[str, ...]


ROLES = {
    "planner": Role("planner", "You plan changes to StockRoom. Read the spec and the code it "
                    "names. Write a plan in the format of plans/*.plan.md: steps with Files, "
                    "Covers, Check, Done when. Copy every constraint from the spec into the plan "
                    "verbatim. Do not edit files.", ("read_file",)),
    "implementer": Role("implementer", "You implement one approved plan in StockRoom, step by "
                        "step, running each step's check. Report what you changed, which checks "
                        "passed, and anything in the plan you could not do.",
                        ("read_file", "write_file", "edit_file", "run_shell")),
    "reviewer": Role("reviewer", "You review a change to StockRoom against its spec. You get the "
                     "spec and the diff, not the implementer's reasoning. For each acceptance "
                     "criterion and each constraint, say met, not met, or not checkable, with "
                     "the line of the diff or the test that shows it. Do not edit files.",
                     ("read_file", "run_tests")),
}


def _restricted(role: Role):
    tools = [t for t in TOOLS if t["name"] in role.tools]
    if "run_tests" in role.tools:
        tools.append(RUN_TESTS)

    def execute(call) -> dict:
        if call.name not in role.tools:            # the model can still ask; refuse here
            return {"type": "tool_result", "tool_use_id": call.id, "is_error": True,
                    "content": f"{call.name} is not available to the {role.name} role."}
        if call.name == "run_tests":
            return {"type": "tool_result", "tool_use_id": call.id, "content": _run_tests()}
        return run_tool(call)
    return tools, execute


def spawn(role_name: str, task: str, client, model: str, handoff: Path,
          limits: Limits = Limits(max_turns=30)) -> str:
    """Run one role in a fresh context; write and return its final report."""
    role = ROLES[role_name]
    tools, execute = _restricted(role)
    r = run(task, client, model, limits=limits, tools=tools, execute=execute, system=role.system)
    report = r.final_text if r.stop == "end_turn" else f"[{role_name} stopped: {r.stop}]\n{r.final_text}"
    handoff.parent.mkdir(parents=True, exist_ok=True)
    handoff.write_text(report)
    return report


def chain(spec: Path, client, model: str, out: Path) -> dict[str, str]:
    """Planner, then implementer, then reviewer. Each gets files, not the previous chat."""
    spec_text = spec.read_text()
    plan = spawn("planner", f"Spec ({spec}):\n{spec_text}\n\nWrite the plan.",
                 client, model, out / "1-plan.md")
    report = spawn("implementer", f"Spec ({spec}):\n{spec_text}\n\nApproved plan:\n{plan}",
                   client, model, out / "2-implementation.md")
    diff = subprocess.run(["git", "diff"], cwd=ROOT, capture_output=True, text=True).stdout
    review = spawn("reviewer", f"Spec ({spec}):\n{spec_text}\n\nDiff:\n{diff}",
                   client, model, out / "3-review.md")
    return {"plan": plan, "implementation": report, "review": review}
