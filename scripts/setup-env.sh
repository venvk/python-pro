#!/usr/bin/env bash
# scripts/setup-env.sh — Install the pinned tools for an installed plugin.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
env_ready && exit 0
mkdir -p "$DATA"
# Python and uv read modules and settings from the current directory, which may be an
# untrusted project.
cd "$DATA" || exit 1

# The MCP server, language server and hooks may all start at once. One builds.
LOCK="$VENV.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
    owner="$(cat "$LOCK/pid" 2>/dev/null || true)"
    if [ -z "$owner" ]; then
        sleep 2
        owner="$(cat "$LOCK/pid" 2>/dev/null || true)"
    fi
    if [ -n "$owner" ] && kill -0 "$owner" 2>/dev/null; then
        exit 0
    fi
    rm -rf "$LOCK"
    mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT
env_ready && exit 0

fail() {
    echo "$1" | tee "$FAILED"
    exit 1
}

rm -rf "$VENV" "$FAILED"
if command -v uv > /dev/null; then
    uv venv --quiet --python '>=3.11' "$VENV" \
        || fail "uv could not create a Python 3.11+ environment"
    uv pip install --quiet --python "$VENV/bin/python" -r "$ROOT/requirements.txt" \
        || fail "uv could not install requirements.txt"
else
    base=""
    for candidate in python3.14 python3.13 python3.12 python3.11 python3; do
        if command -v "$candidate" > /dev/null \
            && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
            base="$candidate"
            break
        fi
    done
    [ -n "$base" ] || fail "Python 3.11+ not found. Install uv (https://docs.astral.sh/uv/) or Python 3.11+, then restart"
    "$base" -m venv "$VENV" || fail "$base could not create a virtual environment"
    "$VENV/bin/python" -m pip install --quiet --disable-pip-version-check \
        -r "$ROOT/requirements.txt" || fail "pip could not install requirements.txt"
fi
touch "$VENV/.ready"
echo "ready: $VENV"
