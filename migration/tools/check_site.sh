#!/usr/bin/env bash
# Build the site and verify the migrated content against its source snapshot.
set -euo pipefail
cd "$(dirname "$0")/../.."

site_python="${PYTHON:-.venv/bin/python}"
as_of="${1:-$(date -u +%FT%TZ)}"
result=$(mktemp)
trap 'rm -f "$result"' EXIT

"$site_python" -m afcms validate
if ! "$site_python" -m afcms build --as-of "$as_of" --format json > "$result"; then
  cat "$result"
  exit 1
fi

output_dir=$("$site_python" - "$result" <<'PY'
import json
import os
import sys
from collections import Counter
from pathlib import Path

result = json.loads(Path(sys.argv[1]).read_bytes())
codes = dict(sorted(Counter(item["code"] for item in result["diagnostics"]).items()))
print(f"Built {result['pages_built']} pages and {result['assets_written']} assets. Diagnostics: {codes}", file=sys.stderr)
if path := os.environ.get("GITHUB_OUTPUT"):
    with Path(path).open("a", encoding="utf-8") as output:
        for key in ("output_dir", "manifest_path"):
            print(f"{key}={result[key]}", file=output)
print(result["output_dir"])
PY
)
"$site_python" scripts/check_site_preferences.py --output "$output_dir"
if [[ -n "${MIGRATION_SOURCE_SNAPSHOT:-}" ]]; then
  "$site_python" migration/scripts/verify_migration.py --output "$output_dir" --source-snapshot "$MIGRATION_SOURCE_SNAPSHOT"
else
  "$site_python" migration/scripts/verify_migration.py --output "$output_dir"
fi
