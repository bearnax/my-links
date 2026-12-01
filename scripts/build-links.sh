#!/usr/bin/env bash
set -euo pipefail

snapshot=$(mktemp "${TMPDIR:-/tmp}/my-links.XXXXXX.json")
trap 'rm -f "$snapshot"' EXIT
export LINKS_DATA_PATH="$snapshot"

import_args=()
if [[ ${1:-} == --fixture ]]; then
    import_args=(--fixture tests/fixtures/airtable.json)
    shift
fi
python3 scripts/sync_links.py "${import_args[@]}" "$snapshot"
eleventy "$@"
