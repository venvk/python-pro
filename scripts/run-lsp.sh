#!/usr/bin/env bash
# scripts/run-lsp.sh — Launch the python-pro language server, installing its tools if needed.
set -euo pipefail
exec "$(dirname "${BASH_SOURCE[0]}")/run-cli.sh" lsp_server.server
