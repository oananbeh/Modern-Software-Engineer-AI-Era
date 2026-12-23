"""Expose one MCP server's tools to tinyagent (Section 2.3.2)."""
from anyio.from_thread import start_blocking_portal
from mcp import Client


class MCPTools:
    """Holds one MCP client open on a background event loop."""

    def __init__(self, server, prefix: str):
        self.prefix = prefix + "__"
        self._portal_cm = start_blocking_portal()
        self._portal = self._portal_cm.__enter__()
        self._client_cm = self._portal.wrap_async_context_manager(Client(server))
        self._client = self._client_cm.__enter__()
        listed = self._portal.call(self._client.list_tools).tools
        self.tools = [{"name": self.prefix + t.name, "description": t.description or "",
                       "input_schema": t.input_schema} for t in listed]

    def owns(self, name: str) -> bool:
        return name.startswith(self.prefix)

    def execute(self, call) -> dict:
        name = call.name.removeprefix(self.prefix)
        result = self._portal.call(self._client.call_tool, name, call.input)
        text = "\n".join(c.text for c in result.content if c.type == "text")
        return {"type": "tool_result", "tool_use_id": call.id,
                "content": text or "(empty result)", "is_error": bool(result.is_error)}

    def close(self) -> None:
        self._client_cm.__exit__(None, None, None)
        self._portal_cm.__exit__(None, None, None)
