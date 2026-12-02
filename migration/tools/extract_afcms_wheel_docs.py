#!/usr/bin/env python3
"""List AFCMS wheel contents and extract the unique bundled preset requirements lock."""
from __future__ import annotations

import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[2]
RELEASE = (ROOT / "afcms-version.txt").read_text(encoding="utf-8").strip()
WHEEL = ROOT / f"migration/.cache/afcms-{RELEASE}/afcms-{RELEASE}-py3-none-any.whl"
FILE_LIST = ROOT / f"migration/reports/wheel-files-{RELEASE}.txt"
LOCK = ROOT / "migration/vendor/afcms-requirements.lock"
DOC_TOKENS = ("readme", "agents", "skill", "schema", "example", "preset", "workflow")
LOCK_SUFFIX = "presets/common/requirements.lock"


def main() -> int:
    if not WHEEL.is_file():
        print(f"ERROR: wheel not found: {WHEEL}", file=sys.stderr)
        return 2
    try:
        with ZipFile(WHEEL) as archive:
            names = sorted(archive.namelist())
            FILE_LIST.parent.mkdir(parents=True, exist_ok=True)
            FILE_LIST.write_text("\n".join(names) + "\n", encoding="utf-8")
            locks = [name for name in names if name.endswith(LOCK_SUFFIX)]
            if len(locks) != 1:
                print(f"ERROR: expected exactly one *{LOCK_SUFFIX}; found {len(locks)}", file=sys.stderr)
                return 3
            LOCK.parent.mkdir(parents=True, exist_ok=True)
            LOCK.write_bytes(archive.read(locks[0]))
    except BadZipFile as exc:
        print(f"ERROR: invalid wheel ZIP: {exc}", file=sys.stderr)
        return 4

    print(f"Listed {len(names)} wheel files in {FILE_LIST.relative_to(ROOT)}")
    print(f"Extracted {locks[0]} -> {LOCK.relative_to(ROOT)}")
    print("Bundled documentation/schema/example candidates (inspect only these wheel files):")
    candidates = [name for name in names if any(token in name.lower() for token in DOC_TOKENS)]
    for name in candidates:
        print(name)
    if not candidates:
        print("(none present)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
