"""Send raw JSON-RPC lines to the StockRoom MCP server over stdio (Section 2.3.1).
Run from code/stockroom: python scripts/wire_demo.py"""
import json, subprocess, sys
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientInfo": {"name": "wire-demo", "version": "0"},
        "io.modelcontextprotocol/clientCapabilities": {}}
reqs = [
 {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {"_meta": META}},
 {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "check_stock", "arguments": {"sku": "MUG-01"}, "_meta": META}},
 {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "check_stock", "arguments": {"sku": "MUG-1"}, "_meta": META}},
]
p = subprocess.Popen([sys.executable, "mcp_server.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True)
for r in reqs:
    p.stdin.write(json.dumps(r) + "\n"); p.stdin.flush()
    print("->", json.dumps(r))
    print("<-", p.stdout.readline().strip())
p.stdin.close(); p.wait(timeout=10)
print("STDERR:", p.stderr.read()[-600:])
