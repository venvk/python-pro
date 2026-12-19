#!/usr/bin/env bash
# scripts/env.sh — Locate the plugin's Python tools. Sourced by the launchers.
# A development checkout uses its own .venv. An installed plugin gets an environment
# under its persistent data directory, built once per version of requirements.txt.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${CLAUDE_PLUGIN_DATA:-${XDG_DATA_HOME:-$HOME/.local/share}/python-pro}"
# Editors started from a dock or launcher often miss these directories.
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
export PYTHONUTF8=1
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

if [ -x "$ROOT/.venv/bin/python" ]; then
    VENV="$ROOT/.venv"
    READY="$VENV/bin/python"
else
    VENV="$DATA/venv-$(cksum < "$ROOT/requirements.txt" | cut -d' ' -f1)"
    READY="$VENV/.ready"
fi
LOG="$DATA/setup.log"
FAILED="$VENV.failed"

env_ready() { [ -e "$READY" ]; }

# Build in a separate process, so a client timeout cannot interrupt the install.
start_setup() {
    mkdir -p "$DATA"
    rm -f "$FAILED"
    nohup bash "$ROOT/scripts/setup-env.sh" >> "$LOG" 2>&1 < /dev/null &
}

use_env() { export PATH="$VENV/bin:$PATH"; }

# Wait for the environment; explain on stderr when it cannot be built.
require_env() {
    if ! env_ready; then
        echo "python-pro: installing its tools into $VENV (first run only)" >&2
        start_setup
        local waited=0
        until env_ready; do
            if [ -e "$FAILED" ] || [ "$waited" -ge 600 ]; then
                echo "python-pro: setup failed: $(cat "$FAILED" 2>/dev/null || echo timeout)" >&2
                echo "python-pro: full log: $LOG" >&2
                exit 1
            fi
            sleep 1
            waited=$((waited + 1))
        done
    fi
    use_env
}
