#!/usr/bin/env python3
# .github/smoke.py — Start the packaged MCP server and check that it lists its tools.
from __future__ import annotations

from asyncio import run

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from mcp_server.catalog import tool_catalog


async def main() -> None:
    """Fail unless the running server offers every tool in the catalog."""
    async with (
        stdio_client(StdioServerParameters(command="python-pro")) as (read, write),
        ClientSession(read, write) as session,
    ):
        await session.initialize()
        served = {tool.name for tool in (await session.list_tools()).tools}
    expected = {tool.name for tool in tool_catalog()}
    if served != expected:
        raise SystemExit(f"tools differ: {sorted(served ^ expected)}")
    print(f"{len(served)} tools")


if __name__ == "__main__":
    run(main())
