#!/usr/bin/env bash
# scripts/run-lsp.sh — Launch the python-pro language server, preferring the bundled venv.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -x "$ROOT/.venv/bin/python" ]; then
    PY="$ROOT/.venv/bin/python"
    export PATH="$ROOT/.venv/bin:$PATH"
else
    PY=python3
fi

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
if ! "$PY" -c 'import sys, pygls.lsp.server; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    echo "python-pro requires Python 3.11+ and pygls.lsp.server. From $ROOT, run" >&2
    echo 'python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt' >&2
    exit 1
fi
exec "$PY" -m lsp_server.server
