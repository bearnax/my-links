#!/usr/bin/env bash
set -euo pipefail

snapshot=$(mktemp "${TMPDIR:-/tmp}/my-links.XXXXXX.json")
trap 'rm -f "$snapshot"' EXIT

# The generated data remains outside the repository and is never published.
export LINKS_STRICT=1
export LINKS_BUILD_MODE=1
export LINKS_DATA_PATH="$snapshot"
python3 scripts/sync-links.py "$snapshot"
npm run build
