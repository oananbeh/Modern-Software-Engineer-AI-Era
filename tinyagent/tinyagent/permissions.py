"""Permission rules and modes for tinyagent (Chapter 5).

A decision is made by the harness before a tool runs. Rules are checked in the
order deny, ask, allow; the first match decides. With no matching rule the
mode decides. Writes that resolve outside the repository are refused in every
mode.

Chapter 6 adds Policy.read_roots: when set, read_file may only read under these
directories. Chapter 5 allowed reads anywhere in every mode.
"""
import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path

from .tools import ROOT, result

READ_TOOLS = {"read_file"}
EDIT_TOOLS = {"write_file", "edit_file"}
SEGMENT = re.compile(r"\s*(?:&&|\|\||;|\|)\s*")


@dataclass(frozen=True)
class Rule:
    tool: str             # tool name or glob, e.g. "run_shell"
    pattern: str = "*"    # glob over the command or the path

    def matches(self, name: str, subject: str) -> bool:
        return fnmatch.fnmatchcase(name, self.tool) and fnmatch.fnmatchcase(subject, self.pattern)


@dataclass
class Policy:
    mode: str = "ask"     # suggest | ask | edit | auto | bypass
    sandboxed: bool = False  # does run_shell run inside sandbox.py?
    deny: list[Rule] = field(default_factory=list)
    ask: list[Rule] = field(default_factory=list)
    allow: list[Rule] = field(default_factory=list)
    read_roots: list[Path] | None = None        # Chapter 6; None keeps Chapter 5 behavior


def subjects(call) -> list[str]:
    """What rules match against: each segment of a shell command, or the path."""
    if call.name == "run_shell":
        return [s for s in SEGMENT.split(call.input.get("command", "").strip()) if s]
    return [str(call.input.get("path", ""))]


def mode_default(policy: Policy, name: str) -> str:
    mode = policy.mode
    if mode == "bypass" or name in READ_TOOLS:
        return "allow"
    if mode == "suggest":
        return "deny"
    if mode == "edit":
        return "allow" if name in EDIT_TOOLS else "ask"
    if mode == "auto":            # unattended shell only inside the sandbox
        return "allow" if name != "run_shell" or policy.sandboxed else "ask"
    return "ask"


def decide(policy: Policy, call) -> tuple[str, str]:
    if call.name in EDIT_TOOLS | READ_TOOLS:
        target = (ROOT / Path(call.input.get("path", "")).expanduser()).resolve()
        if call.name in EDIT_TOOLS and not target.is_relative_to(ROOT):
            return "deny", f"{target} is outside the repository"
        if call.name in READ_TOOLS and policy.read_roots is not None and not any(
                target.is_relative_to(r.resolve()) for r in policy.read_roots):
            return "deny", f"{target} is outside the readable directories"
    parts = subjects(call)
    for kind in ("deny", "ask"):           # any segment matching is enough
        for rule in getattr(policy, kind):
            if any(rule.matches(call.name, s) for s in parts):
                return kind, f"{kind} rule {rule.tool}({rule.pattern})"
    covered = [any(r.matches(call.name, s) for r in policy.allow) for s in parts]
    if parts and all(covered):             # every segment must be allowed
        return "allow", "allow rules"
    return mode_default(policy, call.name), f"mode {policy.mode}"


def with_permissions(execute, policy: Policy, approve=None, log=None):
    """Return an execute function that asks the policy before every tool call."""
    def run(call) -> dict:
        verdict, why = decide(policy, call)
        if log is not None:
            log.append((call.name, call.input, verdict, why))
        if verdict == "ask" and approve is not None and approve(call, why):
            verdict = "allow"
        if verdict != "allow":
            reason = "refused" if verdict == "deny" else "needs approval and was not approved"
            return result(call, f"Not run: {call.name} {reason} ({why}). "
                                "Choose an allowed action or ask the user.", True)
        return execute(call)
    return run


def stockroom_policy(**kw) -> Policy:
    """StockRoom's rules from .claude/settings.json (Listing 5.6), in tinyagent's form."""
    return Policy(
        allow=[Rule("run_shell", "python3 -m tools.check*"), Rule("run_shell", "python3 -m pytest*"),
               Rule("run_shell", "git status*"), Rule("run_shell", "git diff*"),
               Rule("run_shell", "git log*")],
        ask=[Rule("run_shell", "git push*"), Rule("run_shell", "pip install*"),
             Rule("edit_file", "inventory/db.py")],
        deny=[Rule("run_shell", "curl *"), Rule("run_shell", "rm -rf *")],
        **kw)
