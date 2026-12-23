"""StockRoom MCP server (Chapter 2, Section 2.3.2). Run: python mcp_server.py"""
import os
import sqlite3
from typing import TypedDict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from inventory.db import connect, seed
from inventory.products import search_products_safe
from inventory.reports import low_stock
from inventory.stock import OutOfStock, reserve_stock_atomic

server = MCPServer("stockroom", version="0.2.0",
                   instructions="Inventory for the StockRoom shop. Quantities are units.")


def _db() -> sqlite3.Connection:
    conn = connect(os.environ.get("STOCKROOM_DB", ":memory:"))
    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        seed(conn)
    return conn


CONN = _db()


class Product(TypedDict):
    sku: str
    name: str
    price_cents: int


class StockLevel(TypedDict):
    sku: str
    available: int


class LowStockRow(TypedDict):
    sku: str
    name: str
    available: int


class Reservation(TypedDict):
    sku: str
    reserved: int
    available: int


@server.tool()
def find_products(term: str) -> list[Product]:
    """Search active products by name (case-insensitive substring), cheapest
    first. Returns sku, name and price_cents. Use the sku with the other tools.
    Discontinued products are never returned."""
    return search_products_safe(CONN, term)


@server.tool()
def check_stock(sku: str) -> StockLevel:
    """Units available for one sku, e.g. "MUG-01". Fails if the sku is unknown;
    call find_products first if you only have a product name."""
    row = CONN.execute("SELECT available FROM stock WHERE sku = ?", (sku,)).fetchone()
    if row is None:
        raise ToolError(f"Unknown sku {sku!r}. Call find_products to look up skus by name.")
    return {"sku": sku, "available": row["available"]}


@server.tool()
def low_stock_report(threshold: int = 5) -> list[LowStockRow]:
    """Active products with fewer than `threshold` units, fewest first. One call
    answers "what needs reordering?"; do not loop over check_stock for this."""
    if threshold < 1:
        raise ToolError("threshold must be at least 1.")
    return low_stock(CONN, threshold)


@server.tool()
def reserve_stock(sku: str, qty: int) -> Reservation:
    """Hold `qty` units of `sku` for an order and return the units left. This
    changes stock. Fails without changing anything if fewer than `qty` remain."""
    try:
        left = reserve_stock_atomic(CONN, sku, qty)
    except OutOfStock:
        have = CONN.execute("SELECT available FROM stock WHERE sku = ?", (sku,)).fetchone()
        raise ToolError(f"Only {have['available']} units of {sku} available; nothing reserved.")
    except KeyError:
        raise ToolError(f"Unknown sku {sku!r}. Call find_products to look up skus by name.")
    except ValueError as exc:
        raise ToolError(str(exc))
    return {"sku": sku, "reserved": qty, "available": left}


if __name__ == "__main__":
    server.run()  # stdio transport: JSON-RPC on stdin/stdout, logs on stderr
