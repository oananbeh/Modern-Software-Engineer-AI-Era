"""Tests for the Chapter 4 extensions: memory, hooks, skills, subagents."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

STOCKROOM = Path(__file__).resolve().parents[2] / "stockroom"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    dst = tmp_path / "stockroom"
    shutil.copytree(STOCKROOM, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    monkeypatch.setenv("TINYAGENT_ROOT", str(dst))
    for m in [m for m in sys.modules if m.startswith("tinyagent")]:
        del sys.modules[m]
    return dst


def test_memory_concatenates_root_first_and_inlines_imports(repo):
    from tinyagent.memory import load_memory, with_memory
    (repo / "orders" / "AGENTS.md").write_text("Orders: amounts are integer cents.\n@../specs/cancel-order.md\n")
    text, sources = load_memory(repo, repo / "orders")
    assert sources == ["AGENTS.md", "orders/AGENTS.md"]
    assert text.index("# StockRoom") < text.index("integer cents") < text.index("AC-1")
    assert with_memory("Fix it.", repo).endswith("</project-instructions>\n\nFix it.")


def test_memory_refuses_imports_outside_the_repository(repo):
    from tinyagent.memory import load_memory
    (repo / "AGENTS.md").write_text("@../../../etc/hosts\n")
    text, _ = load_memory(repo)
    assert text.endswith("@../../../etc/hosts")


def _hook_config(repo):
    py = sys.executable
    return {"PreToolUse": [("edit_file|write_file", f"{py} .claude/hooks/guard_edits.py")],
            "PostToolUse": [("edit_file|write_file", f"{py} .claude/hooks/run_tests.py")]}


def test_pre_hook_blocks_sql_built_with_fstring(repo):
    from fakes import tool_use
    from tinyagent.hooks import with_hooks
    from tinyagent.tools import run_tool
    execute = with_hooks(run_tool, _hook_config(repo))
    bad = 'sql = f"SELECT sku FROM products WHERE active = 1 AND name LIKE \'%{term}%\'"'
    call = tool_use("t1", "edit_file", path="inventory/products.py",
                    old_str='sql = ("SELECT sku, name, price_cents FROM products "\n'
                            '           "WHERE active = 1 AND name LIKE ? ORDER BY price_cents")',
                    new_str=bad)
    result = execute(call)
    assert result["is_error"] and "formatted string" in result["content"]
    assert "LIKE ?" in (repo / "inventory" / "products.py").read_text().split("def search_products_safe")[1]


def test_post_hook_reports_failing_tests(repo):
    from fakes import tool_use
    from tinyagent.hooks import with_hooks
    from tinyagent.tools import run_tool
    execute = with_hooks(run_tool, _hook_config(repo))
    call = tool_use("t2", "edit_file", path="inventory/stock.py",
                    old_str="available + ?", new_str="available + ? + 1")
    result = execute(call)
    assert "[PostToolUse] Tests fail" in result["content"]


def test_pre_hook_that_crashes_refuses_the_call(repo):
    from fakes import tool_use
    from tinyagent.hooks import with_hooks
    from tinyagent.tools import run_tool
    execute = with_hooks(run_tool, {"PreToolUse": [("write_file", "exit 1")]})
    result = execute(tool_use("t3", "write_file", path="x.txt", content="hi"))
    assert result["is_error"] and not (repo / "x.txt").exists()


def test_shell_tool_is_not_covered_by_edit_hooks(repo):
    from fakes import tool_use
    from tinyagent.hooks import with_hooks
    from tinyagent.tools import run_tool
    execute = with_hooks(run_tool, _hook_config(repo))
    cmd = """python3 -c "import pathlib; p=pathlib.Path('orders/report.py'); p.write_text('q = f\\"SELECT * FROM orders WHERE customer = {c}\\"')" """
    result = execute(tool_use("t4", "run_shell", command=cmd))
    assert not result.get("is_error") and "f\"SELECT" in (repo / "orders" / "report.py").read_text()


def test_skills_are_listed_by_description_and_loaded_on_request(repo):
    from fakes import tool_use
    from tinyagent.skills import catalog, discover, with_skills
    from tinyagent.tools import TOOLS, run_tool
    skills, problems = discover(repo / ".claude" / "skills")
    assert problems == [] and list(skills) == ["acceptance-tests"]
    assert "AC-n" in catalog(skills) and "Barrier" not in catalog(skills)
    tools, execute = with_skills(TOOLS, run_tool, skills)
    body = execute(NS(type="tool_use", id="t5", name="load_skill", input={"name": "acceptance-tests"}))["content"]
    assert body.startswith("Skill directory: .claude/skills/acceptance-tests") and "FAILS" in body
    assert execute(NS(type="tool_use", id="t6", name="load_skill", input={"name": "deploy"}))["is_error"]


def test_skill_with_bad_name_is_rejected(repo, tmp_path):
    from tinyagent.skills import discover
    d = tmp_path / "skills" / "Bad_Name"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: Bad_Name\ndescription: x\n---\nbody\n")
    skills, problems = discover(tmp_path / "skills")
    assert skills == {} and "lowercase" in problems[0]


def test_subagent_gets_fresh_context_and_restricted_tools(repo, tmp_path):
    from fakes import FakeClient, response, text, tool_use
    from tinyagent.subagents import spawn
    client = FakeClient([response(tool_use("t1", "edit_file", path="a", old_str="x", new_str="y")),
                         response(text("Plan: step 1 ..."))])
    report = spawn("planner", "Spec: ...", client, "fake-model", tmp_path / "h" / "plan.md")
    first = client.requests[0]
    assert first["messages"][0] == {"role": "user", "content": "Spec: ..."}
    assert [t["name"] for t in first["tools"]] == ["read_file"]
    refused = client.requests[1]["messages"][2]["content"][0]
    assert refused["is_error"] and "not available to the planner" in refused["content"]
    assert report == (tmp_path / "h" / "plan.md").read_text() == "Plan: step 1 ..."
