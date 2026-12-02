#!/usr/bin/env python3
"""Mark legacy photo grids and fix missing or distorted intrinsic image sizes."""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from functools import cache
from html import unescape
from pathlib import Path

from PIL import Image

from clean_legacy_markup import ATTRIBUTE, FRONT_MATTER, ROOT, SourceParser, apply_edits, masked_markup

PHOTO_TAGS = {'tbody', 'tr', 'td', 'img', 'a', 'div', 'p', 'span', 'br'}
IMAGE_REFERENCE = re.compile(r"""\{\{\s*asset_url\(\s*(['"])(images/[^'"<>]+)\1\s*\)\s*\}\}""")


@dataclass
class Table:
    insert_at: int
    attributes: dict[str, str | None]
    photos: int = 0
    photo_only: bool = True


@cache
def dimensions(asset: Path) -> tuple[int, int]:
    with Image.open(asset) as image:
        width, height = image.size
        if image.getexif().get(274) in {5, 6, 7, 8}:
            return height, width
        return width, height


class ArticleMedia(SourceParser):
    def __init__(self, source: str, assets: Path):
        super().__init__(masked_markup(source, markdown=True))
        self.source = source
        self.assets = assets
        self.tables: list[Table] = []
        self.edits: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag, attrs):
        for table in self.tables:
            table.photo_only &= tag in PHOTO_TAGS
            table.photos += tag == 'img'
        start = self.source_offset()
        if tag == 'table':
            self.tables.append(Table(start + len('<table'), dict(attrs)))
        elif tag == 'img':
            markup = self.source[start:start + len(self.get_starttag_text())]
            self.fix_dimensions(markup, start)

    def handle_startendtag(self, tag, attrs):
        if tag == 'img':
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag != 'table' or not self.tables:
            return
        table = self.tables.pop()
        if table.photo_only and table.photos and 'data-photo-gallery' not in table.attributes:
            role = '' if 'role' in table.attributes else ' role="presentation"'
            self.edits.append((table.insert_at, table.insert_at, ' data-photo-gallery' + role))

    def handle_data(self, data):
        if data.strip():
            for table in self.tables:
                table.photo_only = False

    def handle_entityref(self, name):
        self.handle_data(unescape(f'&{name};'))

    handle_charref = handle_entityref

    def fix_dimensions(self, markup, start):
        attrs = {attr[1].lower(): attr for attr in ATTRIBUTE.finditer(markup, len('<img')) if attr[2]}
        reference = attrs.get('src')
        match = IMAGE_REFERENCE.fullmatch(reference[2][1:-1]) if reference else None
        if not match:
            return
        relative = Path(match[2])
        if '..' in relative.parts:
            return
        width, height = dimensions(self.assets / relative)
        image_attrs = [attrs.get('width'), attrs.get('height')]
        numbers = [attr[2].strip('"\'') if attr else '' for attr in image_attrs]
        if all(value.isdecimal() and int(value) > 0 for value in numbers):
            aspect = int(numbers[0]) / int(numbers[1])
            if abs(aspect / (width / height) - 1) <= .04:
                return
        insert_at = start + re.search(r'\s*/?>$', markup).start()
        for name, attr, value in zip(('width', 'height'), image_attrs, (width, height), strict=True):
            if attr:
                self.edits.append((start + attr.start(2), start + attr.end(2), f'"{value}"'))
            else:
                self.edits.append((insert_at, insert_at, f' {name}="{value}"'))


def format_media(source: str, assets: Path) -> str:
    front = FRONT_MATTER.match(source)
    offset = front.end() if front else 0
    parser = ArticleMedia(source[offset:], assets)
    parser.feed(parser.scan)
    parser.close()
    return source[:offset] + apply_edits(source[offset:], sorted(parser.edits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the updated markup to the content files')
    args = parser.parse_args()
    pending = {}
    for path in sorted((ROOT / 'content').rglob('*')):
        if not path.name.endswith(('.md', '.md.j2')):
            continue
        source = path.read_text(encoding='utf-8')
        if (formatted := format_media(source, ROOT / 'assets')) != source:
            pending[path] = formatted
    if args.write:
        for path, markup in pending.items():
            path.write_text(markup, encoding='utf-8', newline='\n')
    print(f'{len(pending)} content files with layout or dimension updates.')
    return bool(pending) and not args.write


if __name__ == '__main__':
    raise SystemExit(main())
