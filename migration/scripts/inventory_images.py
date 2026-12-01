#!/usr/bin/env python3
"""Inventory supplied migration files without modifying them (Python stdlib only)."""
from __future__ import annotations

import csv
import hashlib
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "migration/images"
OUTPUT = ROOT / "migration/images-inventory.csv"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".svg", ".avif"}
FIELDS = [
    "relative_path", "source_name", "extension", "detected_format", "size_bytes",
    "declared_lfs_oid", "declared_lfs_size", "width", "height", "sha256", "decode_status", "source_urls",
    "used_by_articles", "target_path", "mapping_status",
]


def jpeg_size(data: bytes) -> tuple[int | None, int | None]:
    if not data.startswith(b"\xff\xd8"):
        return None, None
    i = 2
    while i + 4 <= len(data):
        while i < len(data) and data[i] != 0xFF:
            i += 1
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            continue
        if i + 2 > len(data):
            break
        length = int.from_bytes(data[i:i + 2], "big")
        if length < 2 or i + length > len(data):
            break
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            if length >= 7:
                height, width = struct.unpack(">HH", data[i + 3:i + 7])
                return width, height
            break
        i += length
    return None, None


def inspect(path: Path) -> tuple[str, int | None, int | None, str]:
    data = path.read_bytes()
    if data.startswith(b"version https://git-lfs.github.com/spec/v1"):
        return "Git LFS pointer", None, None, "lfs-object-not-present"
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        return "PNG", width, height, "header-ok"
    if data[:3] == b"GIF" and len(data) >= 10:
        width, height = struct.unpack("<HH", data[6:10])
        return "GIF", width, height, "header-ok"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        # WebP dimensions vary by chunk encoding; record recognized format even if unknown.
        return "WEBP", None, None, "header-ok-dimensions-unparsed"
    dims = jpeg_size(data)
    if dims != (None, None):
        return "JPEG", dims[0], dims[1], "header-ok"
    if path.suffix.lower() == ".svg":
        try:
            root = ET.fromstring(data)
            if root.tag.rsplit("}", 1)[-1].lower() != "svg":
                return "SVG", None, None, "invalid-svg-root"
            return "SVG", None, None, "xml-ok"
        except ET.ParseError as exc:
            return "SVG", None, None, f"invalid-svg:{exc}"
    magic = {
        b"BM": "BMP",
        b"II*\x00": "TIFF", b"MM\x00*": "TIFF",
        b"\x00\x00\x00\x18ftypavif": "AVIF",
    }
    for prefix, fmt in magic.items():
        if data.startswith(prefix):
            return fmt, None, None, "header-ok-dimensions-unparsed"
    return "unknown", None, None, "not-decodable-by-stdlib-probe"


def main() -> int:
    if not SOURCE.is_dir():
        print(f"ERROR: source directory missing: {SOURCE}", file=sys.stderr)
        return 2
    rows = []
    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        ext = path.suffix.lower()
        content_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        if ext not in IMAGE_EXTENSIONS:
            fmt, width, height, status = "not-image", None, None, "excluded-non-image"
        else:
            try:
                fmt, width, height, status = inspect(path)
            except OSError as exc:
                fmt, width, height, status = "unknown", None, None, f"read-error:{exc}"
        raw = path.read_text(encoding="utf-8", errors="ignore") if status == "lfs-object-not-present" else ""
        lfs_oid = next((line.split(" ", 1)[1] for line in raw.splitlines() if line.startswith("oid sha256:")), "")
        lfs_size = next((line.split(" ", 1)[1] for line in raw.splitlines() if line.startswith("size ")), "")
        mapping_status = ("missing-lfs-object-and-source-pages-unavailable" if status == "lfs-object-not-present"
                          else "not-evaluated-source-pages-unavailable" if fmt != "not-image" else "not-an-image")
        rows.append({
            "relative_path": rel,
            "source_name": path.name,
            "extension": ext,
            "detected_format": fmt,
            "size_bytes": path.stat().st_size,
            "declared_lfs_oid": lfs_oid,
            "declared_lfs_size": lfs_size,
            "width": width or "",
            "height": height or "",
            "sha256": content_hash,
            "decode_status": status,
            "source_urls": "",
            "used_by_articles": "",
            "target_path": "",
            "mapping_status": mapping_status,
        })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Inventory: {len(rows)} files ({sum(r['detected_format'] != 'not-image' for r in rows)} image candidates)")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
