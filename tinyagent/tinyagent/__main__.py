"""Command line: python -m tinyagent [--mcp "python path/to/server.py"] TASK"""
import argparse
import os
import shlex
import sys

from .loop import run
from .tools import TOOLS, run_tool


def main() -> None:
    from anthropic import Anthropic  # pinned in pyproject.toml
    from mcp import StdioServerParameters

    from .mcp_bridge import MCPTools

    parser = argparse.ArgumentParser(prog="tinyagent")
    parser.add_argument("--mcp", help="command that starts an MCP server over stdio")
    parser.add_argument("task", nargs="+")
    args = parser.parse_args()
    tools, execute, bridge = TOOLS, run_tool, None
    if args.mcp:
        cmd = shlex.split(args.mcp)
        bridge = MCPTools(StdioServerParameters(command=cmd[0], args=cmd[1:]), "stockroom")
        tools = TOOLS + bridge.tools

        def execute(call):
            return bridge.execute(call) if bridge.owns(call.name) else run_tool(call)

    def logged(call):
        print(f"> {call.name} {call.input}", file=sys.stderr)
        result = execute(call)
        print(f"< {'ERROR ' if result.get('is_error') else ''}{str(result['content'])[:200]}",
              file=sys.stderr)
        return result

    model = os.environ.get("TINYAGENT_MODEL", "claude-sonnet-5-5")
    try:
        result = run(" ".join(args.task), Anthropic(), model, tools=tools, execute=logged)
    finally:
        if bridge:
            bridge.close()
    print(result.final_text)
    print(f"[stop={result.stop} turns={result.turns} tokens={result.tokens}]", file=sys.stderr)


if __name__ == "__main__":
    main()
