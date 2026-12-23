"""Chapter 2: the StockRoom MCP server, called in-process through an MCP client."""
import anyio
import pytest
from mcp import Client

import mcp_server
import wrapper_server


def call(server, name, args):
    async def go():
        async with Client(server.server) as client:
            return await client.call_tool(name, args)
    return anyio.run(go)


def tool_names(server):
    async def go():
        async with Client(server.server) as client:
            return [t.name for t in (await client.list_tools()).tools]
    return anyio.run(go)


def test_lists_task_shaped_tools():
    assert tool_names(mcp_server) == ["find_products", "check_stock",
                                      "low_stock_report", "reserve_stock"]


def test_low_stock_report_in_one_call():
    result = call(mcp_server, "low_stock_report", {"threshold": 6})
    assert not result.is_error
    assert result.structured_content == {"result": [
        {"sku": "MUG-01", "name": "Enamel mug", "available": 5}]}


def test_unknown_sku_is_a_tool_error_the_model_can_act_on():
    result = call(mcp_server, "check_stock", {"sku": "MUG-1"})
    assert result.is_error
    assert "Call find_products" in result.content[0].text


def test_schema_violation_is_reported_not_executed():
    result = call(mcp_server, "reserve_stock", {"sku": "MUG-01", "qty": "lots"})
    assert result.is_error
    assert call(mcp_server, "check_stock", {"sku": "TEE-02"}).structured_content["available"] == 12


def test_reserve_refuses_oversell_and_says_why():
    result = call(mcp_server, "reserve_stock", {"sku": "TEE-02", "qty": 99})
    assert result.is_error and "Only 12 units" in result.content[0].text


def test_task_server_search_ignores_sql_in_term():
    result = call(mcp_server, "find_products", {"term": "zzz' OR active = 0 OR name LIKE '"})
    assert result.structured_content == {"result": []}


@pytest.mark.xfail(strict=True, reason="seeded: wrapper exposes the f-string search")
def test_wrapper_search_ignores_sql_in_term():
    result = call(wrapper_server, "search", {"term": "zzz' OR active = 0 OR name LIKE '"})
    assert result.structured_content == {"result": []}
