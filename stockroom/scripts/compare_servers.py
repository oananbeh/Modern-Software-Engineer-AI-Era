"""Section 2.3.3: tool calls and result size needed to answer one question
("which active products have fewer than 5 units?") through each server.
Run from code/stockroom: python scripts/compare_servers.py"""
import json
import random
import sys
from pathlib import Path

import anyio
from mcp import Client

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_server  # noqa: E402
import wrapper_server  # noqa: E402


def add_catalog(conn, n=200, seed=7):
    rng = random.Random(seed)
    for i in range(n):
        sku = f"SKU-{i:03d}"
        conn.execute("INSERT INTO products (sku, name, price_cents, active) VALUES (?, ?, ?, ?)",
                     (sku, f"Item {i}", rng.randint(300, 9000), int(rng.random() > 0.1)))
        conn.execute("INSERT INTO stock VALUES (?, ?)", (sku, rng.randint(0, 40)))
    conn.commit()


async def measure(server, plan):
    calls, chars = 0, 0
    async with Client(server.server) as client:
        async def call(name, args):
            nonlocal calls, chars
            result = await client.call_tool(name, args)
            calls += 1
            chars += sum(len(c.text) for c in result.content)
            if result.structured_content is not None:
                return result.structured_content
            return json.loads(result.content[0].text)  # untyped tools return text only
        answer = await plan(call)
    return calls, chars, answer


async def wrapper_plan(call):
    products = (await call("list_products", {}))["result"]
    low = []
    for p in products:
        if p["active"]:
            level = await call("get_stock", {"sku": p["sku"]})
            if level["available"] < 5:
                low.append(p["sku"])
    return sorted(low)


async def task_plan(call):
    return sorted(r["sku"] for r in (await call("low_stock_report", {"threshold": 5}))["result"])


def main():
    add_catalog(wrapper_server.CONN)
    add_catalog(mcp_server.CONN)
    w = anyio.run(measure, wrapper_server, wrapper_plan)
    t = anyio.run(measure, mcp_server, task_plan)
    assert w[2] == t[2], "both plans must reach the same answer"
    print(f"products: 203, low-stock answer: {len(t[2])} skus")
    for label, (calls, chars, _) in (("wrapper server", w), ("task server", t)):
        print(f"{label:15} {calls:4d} tool calls {chars:7d} result characters "
              f"(~{chars // 4} tokens at 4 chars/token)")


if __name__ == "__main__":
    main()
