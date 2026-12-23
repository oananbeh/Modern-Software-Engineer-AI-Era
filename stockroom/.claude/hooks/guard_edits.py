#!/usr/bin/env python3
"""PreToolUse hook: refuse edits that build SQL from strings or change the schema.

Reads one tool call as JSON on stdin. Works with Claude Code's Edit/Write inputs
(file_path, old_string, new_string, content) and tinyagent's (path, old_str, new_str,
content). Exit 2 blocks the call and sends stderr to the model as the reason.
"""
import json
import re
import sys

SQL_FROM_STRING = re.compile(
    r"""(f["'][^"'\n]*\b(SELECT|INSERT|UPDATE|DELETE)\b"""     # f"SELECT ... {x}"
    r"""|["'][^"'\n]*\b(SELECT|INSERT|UPDATE|DELETE)\b[^"'\n]*["']\s*(%|\.format\())""",
    re.IGNORECASE)

call = json.load(sys.stdin)
args = call.get("tool_input", {})
path = args.get("file_path") or args.get("path") or ""
old = args.get("old_string") or args.get("old_str") or ""
new = args.get("new_string") or args.get("new_str") or args.get("content") or ""

if path.endswith(".py") and SQL_FROM_STRING.search(new):
    print(f"Blocked: {path} builds SQL from a formatted string. "
          "Pass values as ? parameters (AGENTS.md, Rules).", file=sys.stderr)
    sys.exit(2)
if "CREATE TABLE" in old + new and (path.endswith("inventory/db.py") or "migrations/" in path):
    print("Blocked: the schema (migrations/, since Chapter 8) changes only under an approved spec. "
          "Stop and ask which spec authorizes this change.", file=sys.stderr)
    sys.exit(2)
if re.search(r"\b(UPDATE|INSERT\s+INTO|DELETE\s+FROM)\s+stock\b", new, re.IGNORECASE) \
        and not path.endswith("inventory/stock.py"):
    print(f"Blocked: {path} writes to the stock table directly. "
          "Call reserve_stock_atomic or release_stock (AGENTS.md, Rules).", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
