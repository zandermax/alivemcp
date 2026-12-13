#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3"]
# ///
"""
ALiveMCP MCP Server - Exposes Ableton Live control to AI agents via Model Context Protocol.

Bridges MCP to the ALiveMCP Remote Script TCP socket on 127.0.0.1:9004.
Ableton Live must be running with the ALiveMCP Remote Script loaded.
Targets the mcp 2.x low-level server API (handlers passed to the constructor).
"""

import asyncio
import json

import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from ableton_client import _call_ableton
from mcp_server_tool_defs import TOOL_DEFS

SERVER_NAME = "alivemcp"
SERVER_VERSION = "2.1.0"


def build_tools():
    """MCP Tool objects for every definition in mcp_tool_defs/."""
    return [
        types.Tool(name=name, description=desc, input_schema=schema)
        for name, desc, schema in TOOL_DEFS
    ]


async def handle_list_tools(ctx, params):
    """tools/list: every ALiveMCP tool. Small enough to return in one page."""
    return types.ListToolsResult(tools=build_tools())


async def handle_call_tool(ctx, params):
    """tools/call: forward to the Remote Script; Remote Script errors become is_error results."""
    result = await asyncio.to_thread(_call_ableton, params.name, params.arguments or {})
    is_error = isinstance(result, dict) and result.get("ok") is False
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=json.dumps(result, indent=2))],
        is_error=is_error,
    )


server = Server(
    SERVER_NAME,
    version=SERVER_VERSION,
    on_list_tools=handle_list_tools,
    on_call_tool=handle_call_tool,
)


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
