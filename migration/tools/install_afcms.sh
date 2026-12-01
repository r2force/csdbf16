#!/usr/bin/env bash
# Install only the pinned AFCMS v0.1.0 GitHub Release wheel.
set -euo pipefail
cd "$(dirname "$0")/../.."

EXPECTED='53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22'
URL='https://github.com/r2force/AFCMS/releases/download/v0.1.0/afcms-0.1.0-py3-none-any.whl'
WHEEL='migration/vendor/afcms-0.1.0-py3-none-any.whl'
PYTHON="${PYTHON:-python3.12}"

"$PYTHON" -c 'import sys; assert sys.version_info >= (3, 12), sys.version'
mkdir -p migration/vendor migration/reports
curl -fL --retry 3 "$URL" -o "$WHEEL"
ACTUAL=$("$PYTHON" -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$WHEEL")
if [[ "$ACTUAL" != "$EXPECTED" ]]; then
  echo "Wheel SHA-256 mismatch: expected $EXPECTED, got $ACTUAL" >&2
  exit 1
fi
"$PYTHON" migration/tools/extract_afcms_wheel_docs.py

if [[ ! -f migration/vendor/afcms-requirements.lock ]]; then
  echo 'Wheel did not provide its pinned dependency lock; do not install dependencies from an unpinned index.' >&2
  exit 1
fi
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --require-hashes -r migration/vendor/afcms-requirements.lock
.venv/bin/python -m pip install --no-deps "$WHEEL"
.venv/bin/afcms --version
