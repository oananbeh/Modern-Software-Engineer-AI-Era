"""tinyagent driving the StockRoom MCP server over stdio (Section 2.3.2)."""
import sys
from pathlib import Path

import pytest
from mcp import StdioServerParameters

from fakes import FakeClient, response, text, tool_use
from tinyagent.loop import run
from tinyagent.mcp_bridge import MCPTools
from tinyagent.tools import TOOLS, run_tool

STOCKROOM = Path(__file__).resolve().parents[2] / "stockroom"


@pytest.fixture
def bridge():
    b = MCPTools(StdioServerParameters(command=sys.executable, args=["mcp_server.py"],
                                       cwd=str(STOCKROOM)), "stockroom")
    yield b
    b.close()


def test_server_tools_join_the_local_ones(bridge):
    assert [t["name"] for t in bridge.tools] == [
        "stockroom__find_products", "stockroom__check_stock",
        "stockroom__low_stock_report", "stockroom__reserve_stock"]
    assert bridge.tools[1]["input_schema"]["required"] == ["sku"]


def test_agent_answers_a_reorder_question_in_one_tool_call(bridge):
    client = FakeClient([
        response(tool_use("t1", "stockroom__low_stock_report", threshold=6)),
        response(text("Reorder MUG-01 (5 left)."))])
    execute = lambda c: bridge.execute(c) if bridge.owns(c.name) else run_tool(c)
    r = run("What needs reordering?", client, "fake-model",
            tools=TOOLS + bridge.tools, execute=execute)
    result = r.history[2]["content"][0]
    assert r.stop == "end_turn" and '"sku": "MUG-01"' in result["content"]
    assert len(client.requests[0]["tools"]) == 8


def test_server_errors_arrive_as_tool_errors(bridge):
    client = FakeClient([response(tool_use("t1", "stockroom__check_stock", sku="mug"))])
    r = run("Stock of mug?", client, "fake-model", tools=bridge.tools, execute=bridge.execute)
    result = r.history[2]["content"][0]
    assert result["is_error"] and "find_products" in result["content"]
