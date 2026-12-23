"""Anti-example for Section 2.3.3: an MCP server that mirrors internal functions
one-to-one. Seeded fault: `search` calls search_products, the f-string version."""
from mcp.server import MCPServer

from inventory.db import connect, seed
from inventory.products import search_products

server = MCPServer("stockroom-wrapper")
CONN = connect()
seed(CONN)


@server.tool()
def list_products() -> list[dict]:
    """List products."""
    return [dict(r) for r in CONN.execute("SELECT * FROM products")]


@server.tool()
def get_stock(sku: str) -> dict:
    """Get stock."""
    return dict(CONN.execute("SELECT * FROM stock WHERE sku = ?", (sku,)).fetchone())


@server.tool()
def update_stock(sku: str, available: int) -> dict:
    """Update stock."""
    CONN.execute("UPDATE stock SET available = ? WHERE sku = ?", (available, sku))
    CONN.commit()
    return {"ok": True}


@server.tool()
def search(term: str) -> list[dict]:
    """Search."""
    return search_products(CONN, term)
