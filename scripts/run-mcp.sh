#!/usr/bin/env bash
# scripts/run-mcp.sh — Launch the python-pro MCP server, preferring the bundled venv.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
    export PATH="$ROOT/.venv/bin:$PATH"
else
    PY=python3
fi

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
if ! "$PY" -c 'import sys, mcp.server.stdio; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    echo "python-pro requires Python 3.11+ and mcp.server.stdio. From $ROOT, run" >&2
    echo 'python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt' >&2
    exit 1
fi
exec "$PY" -m mcp_server.server
