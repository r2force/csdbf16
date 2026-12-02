#!/usr/bin/env bash
# Install the pinned AFCMS release in a local venv or the CI Python environment.
set -euo pipefail
cd "$(dirname "$0")/../.."

case "${1:-}" in
  ""|--current-env) ;;
  *) printf 'Usage: %s [--current-env]\n' "$0" >&2; exit 2 ;;
esac

PYTHON="${PYTHON:-python3.12}"
"$PYTHON" - <<'PY'
import sys

if sys.version_info < (3, 12):
    raise SystemExit("AFCMS requires Python 3.12 or newer")
PY

WHEEL='migration/vendor/afcms-0.1.0-py3-none-any.whl'
URL='https://github.com/r2force/AFCMS/releases/download/v0.1.0/afcms-0.1.0-py3-none-any.whl'
EXPECTED='53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22'

verify_wheel() {
  "$PYTHON" - "$1" "$EXPECTED" <<'PY'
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
  curl -fL --retry 3 "$URL" -o "$temporary_wheel"
  verify_wheel "$temporary_wheel"
  mv "$temporary_wheel" "$WHEEL"
fi

if [[ ! -f migration/vendor/afcms-requirements.lock ]]; then
  "$PYTHON" migration/tools/extract_afcms_wheel_docs.py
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
if Path("afcms-version.txt").read_text().strip() != "0.1.0":
    raise SystemExit("afcms-version.txt differs from the pinned wheel")
PY

if [[ "${1:-}" != --current-env ]]; then
  "$PYTHON" -m venv .venv
  PYTHON=.venv/bin/python
fi
"$PYTHON" -m pip install --require-hashes -r requirements.lock
"$PYTHON" -m pip install --no-deps --force-reinstall "$WHEEL"
version=$("$PYTHON" -m afcms --version)
printf '%s\n' "$version"
[[ "$version" == 'afcms 0.1.0' ]]
