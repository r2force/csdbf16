#!/usr/bin/env bash
# Collect CI-only copies of pinned AFCMS wheel and owner-provided LFS images.
# All outputs stay inside the Actions artifact directory; repository inputs are untouched.
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${1:-"$ROOT/migration/.cache/source-snapshot"}
mkdir -p "$OUT/vendor" "$OUT/provided-images"

WHEEL_URL='https://github.com/r2force/AFCMS/releases/download/v0.1.0/afcms-0.1.0-py3-none-any.whl'
WHEEL_HASH='53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22'
WHEEL="$OUT/vendor/afcms-0.1.0-py3-none-any.whl"
wheel_status='not-attempted'
if command -v curl >/dev/null 2>&1 && curl -fL --retry 2 --max-time 180 "$WHEEL_URL" -o "$WHEEL"; then
  actual=$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$WHEEL")
  if [[ "$actual" == "$WHEEL_HASH" ]]; then
    wheel_status="verified:$actual"
  else
    rm -f "$WHEEL"
    wheel_status="sha256-mismatch:$actual"
  fi
else
  rm -f "$WHEEL"
  wheel_status='download-failed'
fi

lfs_status='git-lfs-unavailable'
if command -v git-lfs >/dev/null 2>&1; then
  if git -C "$ROOT" lfs pull; then lfs_status='git-lfs-pull-ok'; else lfs_status='git-lfs-pull-failed'; fi
fi

python3 - "$ROOT" "$OUT" "$wheel_status" "$lfs_status" <<'PY'
import json, shutil, sys
from pathlib import Path
root, output = Path(sys.argv[1]), Path(sys.argv[2])
wheel_status, lfs_status = sys.argv[3], sys.argv[4]
source = root / "migration/images"
target = output / "provided-images"
extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg", ".avif"}
pointers, copied, bytes_total, invalid = [], [], 0, []
for path in sorted(source.rglob("*")):
    if not path.is_file() or path.suffix.lower() not in extensions:
        continue
    data = path.read_bytes()
    if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
        pointers.append(path.relative_to(source).as_posix())
        continue
    rel = path.relative_to(source)
    dest = target / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    copied.append(rel.as_posix())
    bytes_total += len(data)
manifest = {
    "git_lfs_status": lfs_status,
    "image_paths_seen": len(pointers) + len(copied),
    "lfs_pointers_without_bytes": len(pointers),
    "actual_files_copied": len(copied),
    "copied_bytes": bytes_total,
    "copied_paths": copied,
    "unavailable_pointer_paths": pointers,
    "wheel_status": wheel_status,
}
(output / "ci-inputs.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: manifest[k] for k in ("git_lfs_status", "lfs_pointers_without_bytes", "actual_files_copied", "copied_bytes", "wheel_status")}, ensure_ascii=False))
PY
