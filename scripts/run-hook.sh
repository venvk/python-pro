#!/usr/bin/env bash
# scripts/run-hook.sh — Run one Claude Code hook without ever blocking the session.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"

if env_ready; then
    use_env
    exec "$VENV/bin/python" "$ROOT/hooks/$1.py"
fi
if [ "$1" = session_start ]; then
    if [ -e "$FAILED" ]; then
        message="python-pro is inactive: $(head -1 "$FAILED" | tr -d '"\\'). Log: $LOG"
    else
        message="python-pro is installing its tools in the background. Checks start when it finishes."
    fi
    start_setup
    printf '{"systemMessage": "%s"}\n' "$message"
fi
exit 0
