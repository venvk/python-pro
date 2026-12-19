#!/usr/bin/env bash
# scripts/run-mcp.sh — Launch the python-pro MCP server, installing its tools if needed.
set -euo pipefail
exec "$(dirname "${BASH_SOURCE[0]}")/run-cli.sh" mcp_server.server
