#!/usr/bin/env bash
# Install the pinned AFCMS release in a local venv or the CI Python environment.
set -euo pipefail
cd "$(dirname "$0")/../.."

case "${1:-}" in
  ""|--current-env|--download-only) ;;
  *) printf 'Usage: %s [--current-env|--download-only]\n' "$0" >&2; exit 2 ;;
esac

PYTHON="${PYTHON:-python3.12}"
"$PYTHON" - <<'PY'
import sys

if sys.version_info < (3, 12):
    raise SystemExit("AFCMS requires Python 3.12 or newer")
PY

RELEASE='0.2.1'
WHEEL="migration/.cache/afcms-$RELEASE/afcms-$RELEASE-py3-none-any.whl"
URL="https://github.com/r2force/AFCMS/releases/download/v$RELEASE/${WHEEL##*/}"
EXPECTED='8abc7dd3fd527c1298c63688a8d8cfd6136648b8dda86e441cb94b8db3de2690'

if [[ $(cat afcms-version.txt) != "$RELEASE" ]]; then
  printf 'afcms-version.txt differs from the pinned wheel\n' >&2
  exit 1
fi

verify_wheel() {
  "$PYTHON" - "$1" "$EXPECTED" >&2 <<'PY'
from hashlib import sha256
from pathlib import Path
from sys import argv

actual = sha256(Path(argv[1]).read_bytes()).hexdigest()
if actual != argv[2]:
    raise SystemExit(f"AFCMS wheel SHA-256 mismatch: {actual}")
print(f"AFCMS wheel SHA-256 verified: {actual}")
PY
}

if [[ -f "$WHEEL" ]]; then
  verify_wheel "$WHEEL"
else
  mkdir -p "$(dirname "$WHEEL")"
  temporary_wheel=$(mktemp "$WHEEL.XXXXXX")
  trap 'rm -f "$temporary_wheel"' EXIT
  curl -fsSL --retry 3 --max-time 180 "$URL" -o "$temporary_wheel"
  verify_wheel "$temporary_wheel"
  mv "$temporary_wheel" "$WHEEL"
fi

if [[ "${1:-}" == --download-only ]]; then
  printf '%s/%s\n' "$PWD" "$WHEEL"
  exit 0
fi
"$PYTHON" - "$WHEEL" <<'PY'
from pathlib import Path
from sys import argv
from zipfile import ZipFile

with ZipFile(argv[1]) as wheel:
    locked = wheel.read("afcms/presets/common/requirements.lock")
for name in ("requirements.lock", "migration/vendor/afcms-requirements.lock"):
    if Path(name).read_bytes() != locked:
        raise SystemExit(f"Dependency lock differs from the verified AFCMS wheel: {name}")
PY

if [[ "${1:-}" != --current-env ]]; then
  "$PYTHON" -m venv .venv
  PYTHON=.venv/bin/python
fi
"$PYTHON" -m pip install --require-hashes -r requirements.lock
"$PYTHON" -m pip install --no-deps --force-reinstall "$WHEEL"
version=$("$PYTHON" -m afcms --version)
printf '%s\n' "$version"
[[ "$version" == "afcms $RELEASE" ]]
