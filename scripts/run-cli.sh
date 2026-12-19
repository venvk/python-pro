#!/usr/bin/env bash
# scripts/run-cli.sh — Run a python-pro module, for example: run-cli.sh cli lint app.py
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
require_env
# -P keeps packages in the current project from shadowing the plugin's own.
exec "$VENV/bin/python" -P -m "$@"
