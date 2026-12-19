#!/usr/bin/env bash
# .github/badges/update.sh — Add the latest daily clone counts to the README badge.
set -euo pipefail
cd "$(dirname "$0")"
[ -f history.json ] || echo '{}' > history.json
traffic="$(gh api repos/venvk/python-pro/traffic/clones)"
jq --argjson new "$traffic" '. + ($new.clones | map({(.timestamp[:10]): .count}) | add // {})' history.json > history.tmp
mv history.tmp history.json
jq '{schemaVersion: 1, label: "git clones", message: (add // 0 | tostring), color: "2A6DB2", namedLogo: "git", logoColor: "white"}' history.json > clones.json
