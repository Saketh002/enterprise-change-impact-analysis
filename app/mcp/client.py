"""MCP protocol client (streamable HTTP transport).

Connects to an MCP server, discovers its registered tools, and invokes them.
Connections are short-lived per call, which keeps the client stateless and
safe under concurrent workflow branches.
"""
import json
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


class McpToolClient:
    def __init__(self, base_url: str, timeout_seconds: float = 15.0) -> None:
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover the tools registered on the server."""
        async with streamablehttp_client(self.base_url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return [
                    {"name": tool.name, "description": tool.description or ""}
                    for tool in result.tools
                ]

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Invoke one tool and parse its structured/JSON result."""
        async with streamablehttp_client(self.base_url) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments)
        if result.isError:
            raise RuntimeError(f"MCP tool {tool_name} failed: {result.content}")
        if result.structuredContent is not None:
            payload = result.structuredContent
            # FastMCP wraps plain dict returns in {"result": ...}
            if isinstance(payload, dict) and set(payload) == {"result"}:
                return payload["result"]
            return payload
        for block in result.content:
            if getattr(block, "type", None) == "text":
                return json.loads(block.text)
        raise RuntimeError(f"MCP tool {tool_name} returned no parseable content")
