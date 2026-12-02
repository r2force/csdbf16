#!/usr/bin/env python3
"""Remove legacy presentation and known CMS markup from content sources."""
from __future__ import annotations

import argparse
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[2]
FRONT_MATTER = re.compile(r"\A---\n.*?\n---(?:\n|\Z)", re.DOTALL)
JINJA = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)
CODE_SPAN = re.compile(r"(?<![`\\])(`+)(?!`).*?(?<!`)\1(?!`)", re.DOTALL)
TAG_NAME = re.compile(r"</?[^\s/>]+")
ATTRIBUTE = re.compile(r"""\s+([^\s=/>]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]+))?""")
CLASS_TOKEN = re.compile(r"[^\t\n\f\r ]+")
CLASS_SPACE = re.compile(r"[\t\n\f\r ]*")
LEGACY_CLASSES = {
    "msonormal", "msonormaltable", "msohyperlink", "mcevisualaid",
    "apple-converted-space", "western", "img-fulltext-right",
}
NBSP_ENTITY = re.compile(r"&(?:nbsp|#0*160|#[xX]0*[aA]0);")
LEGACY_TEXT = re.compile(r"\u00a0|\{(?:loadposition|loadmodule(?:id)?)(?:\s+[^{}\r\n]+)?\}", re.IGNORECASE)
PRESENTATION = {"style", "font-size", "align", "valign", "bgcolor", "border", "cellpadding", "cellspacing"}
TABLE_ELEMENTS = {"table", "col", "colgroup", "td", "th", "tr"}
MODERN_TAG = {"acronym": "abbr", "center": "div", "font": "span", "strike": "s", "tt": "code"}
LEGACY_WRAPPERS = {"big", "blink", "legacy-widget", "marquee", "nobr"}


class LegacyMarkup(HTMLParser):
    def __init__(self, source: str, scan: str) -> None:
        super().__init__(convert_charrefs=False)
        self.source = source
        self.scan = scan
        self.line_starts = [0, *(match.end() for match in re.finditer("\n", scan))]
        self.edits: list[tuple[int, int, str]] = []
        self.style_start: int | None = None

    def source_offset(self) -> int:
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag == "style":
            self.style_start = self.source_offset()
        else:
            self.clean_starttag(tag)

    def handle_startendtag(self, tag, attrs):
        if tag == "style":
            start = self.source_offset()
            self.edits.append((start, start + len(self.get_starttag_text()), ""))
        else:
            self.clean_starttag(tag)

    def clean_starttag(self, tag: str) -> None:
        start = self.source_offset()
        markup = self.get_starttag_text()
        if tag in LEGACY_WRAPPERS:
            self.edits.append((start, start + len(markup), ""))
            return
        name = TAG_NAME.match(markup)
        if tag in MODERN_TAG:
            self.edits.append((start + 1, start + name.end(), MODERN_TAG[tag]))
        for attr in ATTRIBUTE.finditer(markup, name.end()):
            key = attr[1].lower()
            if (key in PRESENTATION or (tag in TABLE_ELEMENTS and key in {"width", "height"})
                    or (tag == "font" and key in {"size", "face", "color"})):
                self.edits.append((start + attr.start(), start + attr.end(), ""))
            elif key == "class" and attr[2]:
                self.clean_classes(start, attr)

    def clean_classes(self, start: int, attr: re.Match) -> None:
        value_start, value_end = attr.span(2)
        if attr[2][0] in {'"', "'"}:
            value_start += 1
            value_end -= 1
        begin = start + value_start
        end = start + value_end
        tokens = list(CLASS_TOKEN.finditer(self.scan[begin:end]))
        removed = [token for token in tokens if unescape(token[0]).lower() in LEGACY_CLASSES]
        if not removed:
            return
        if len(removed) == len(tokens):
            self.edits.append((start + attr.start(), start + attr.end(), ""))
            return
        value = self.source[begin:end]
        for token in reversed(removed):
            end_of_token = CLASS_SPACE.match(value, token.end()).end()
            value = value[:token.start()] + value[end_of_token:]
        self.edits.append((begin, end, value.strip("\t\n\f\r ")))

    def handle_endtag(self, tag):
        start = self.source_offset()
        if tag == "style" and self.style_start is not None:
            self.edits.append((self.style_start, self.scan.index(">", start) + 1, ""))
            self.style_start = None
        elif tag in LEGACY_WRAPPERS:
            self.edits.append((start, self.scan.index(">", start) + 1, ""))
        elif tag in MODERN_TAG:
            name = TAG_NAME.match(self.scan, start)
            self.edits.append((start + 2, name.end(), MODERN_TAG[tag]))

    def handle_data(self, data):
        if self.style_start is None:
            start = self.source_offset()
            for match in LEGACY_TEXT.finditer(data):
                replacement = " " if match[0] == "\u00a0" else ""
                self.edits.append((start + match.start(), start + match.end(), replacement))

    def handle_entityref(self, name):
        start = self.source_offset()
        match = NBSP_ENTITY.match(self.scan, start)
        if match:
            self.edits.append((start, match.end(), " "))

    handle_charref = handle_entityref


def mask(match: re.Match) -> str:
    return re.sub(r"[^\n]", "_", match[0])


def clean_markup(source: str, *, markdown: bool = False) -> str:
    scan = JINJA.sub(mask, source)
    if markdown:
        lines = scan.splitlines(keepends=True)
        for token in MarkdownIt("commonmark", {"html": True}).parse(scan):
            if token.type in {"fence", "code_block"}:
                start, end = token.map
                lines[start:end] = [re.sub(r"[^\n]", "_", line) for line in lines[start:end]]
        scan = CODE_SPAN.sub(mask, "".join(lines))

    parser = LegacyMarkup(source, scan)
    parser.feed(scan)
    parser.close()
    if parser.style_start is not None:
        raise ValueError("Unclosed <style> block")

    parts = []
    previous = 0
    for start, end, replacement in parser.edits:
        parts.extend((source[previous:start], replacement))
        previous = end
    parts.append(source[previous:])
    return "".join(parts)


def clean_page(source: str, *, markdown: bool) -> str:
    front_matter = FRONT_MATTER.match(source)
    body_start = front_matter.end() if front_matter else 0
    return source[:body_start] + clean_markup(source[body_start:], markdown=markdown)


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--content", type=Path, default=ROOT / "content")
    cli.add_argument("--write", action="store_true", help="Write changes. Without this flag, check only.")
    args = cli.parse_args()
    if not args.content.is_dir():
        cli.error(f"Content directory not found: {args.content}")

    changes = {}
    for path in sorted(args.content.rglob("*")):
        if path.is_file() and path.name.endswith((".md", ".md.j2", ".html.j2")):
            original = path.read_bytes().decode("utf-8")
            try:
                cleaned = clean_page(original, markdown=not path.name.endswith(".html.j2"))
            except ValueError as exc:
                cli.error(f"{path}: {exc}")
            if cleaned != original:
                changes[path] = cleaned

    for path, cleaned in changes.items():
        print(path.relative_to(args.content))
        if args.write:
            path.write_bytes(cleaned.encode("utf-8"))
    print(f"{'Updated' if args.write else 'Files requiring cleanup'}: {len(changes)}")
    return int(bool(changes) and not args.write)


if __name__ == "__main__":
    raise SystemExit(main())
