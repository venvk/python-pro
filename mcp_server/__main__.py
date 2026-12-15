#!/usr/bin/env python3
# mcp_server/__main__.py — Start the stdio server.

from __future__ import annotations

from asyncio import run

from mcp_server.server import main


def start() -> None:
    """Run the MCP event loop."""
    run(main())


if __name__ == "__main__":
    start()
