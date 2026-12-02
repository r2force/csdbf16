#!/usr/bin/env python3
"""Remove legacy presentation and known CMS markup from content sources."""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from markdown_it import MarkdownIt

from snapshot_source import VOID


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
QUOTE_ENTITY = "&quot;"
LEGACY_TEXT = re.compile(r"\u00a0|\{(?:loadposition|loadmodule(?:id)?)(?:\s+[^{}\r\n]+)?\}", re.IGNORECASE)
PRESENTATION = {"style", "font-size", "align", "valign", "bgcolor", "border", "cellpadding", "cellspacing"}
TABLE_ELEMENTS = {"table", "col", "colgroup", "td", "th", "tr"}
MODERN_TAG = {"acronym": "abbr", "center": "div", "font": "span", "strike": "s", "tt": "code"}
LEGACY_WRAPPERS = {"big", "blink", "legacy-widget", "marquee", "nobr"}
INLINE_WRAPPERS = {"span", "b", "i", "strong", "em", "s", "u", "small", "mark", "sub", "sup"}
EMPTY_WRAPPERS = INLINE_WRAPPERS | {"div", "p"}
REDUNDANT_WRAPPERS = INLINE_WRAPPERS | {"div"}
PLAIN_BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)
TRAILING_SPACE = re.compile(r"[ \t]+(?=\r?\n?\Z)")
HORIZONTAL_SPACE = re.compile(r"[ \t]{2,}|\t")
TEXT_BLOCKS = {"div", "p", "dd", "dt", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6"}
PREFORMATTED = {"pre", "code", "textarea", "script", "style"}


class SourceParser(HTMLParser):
    def __init__(self, scan: str) -> None:
        super().__init__(convert_charrefs=False)
        self.scan = scan
        self.line_starts = [0, *(match.end() for match in re.finditer("\n", scan))]

    def source_offset(self) -> int:
        line, column = self.getpos()
        return self.line_starts[line - 1] + column


class LegacyMarkup(SourceParser):
    def __init__(self, source: str, scan: str) -> None:
        super().__init__(scan)
        self.source = source
        self.edits: list[tuple[int, int, str]] = []
        self.style_start: int | None = None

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
            elif attr[2] and QUOTE_ENTITY in attr[2]:
                self.clean_quotes(start, attr)

    def clean_quotes(self, start: int, attr: re.Match) -> None:
        begin, end = (start + offset for offset in attr.span(2))
        value = self.source[begin:end]
        if value.startswith("'"):
            value = value.replace(QUOTE_ENTITY, '"')
        elif value.startswith('"') and "'" not in value:
            value = "'" + value[1:-1].replace(QUOTE_ENTITY, '"') + "'"
        else:
            value = value.replace(QUOTE_ENTITY, "&#34;")
        self.edits.append((begin, end, value))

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
        elif name == "quot" and self.scan.startswith(QUOTE_ENTITY, start):
            self.edits.append((start, start + len(QUOTE_ENTITY), '"'))

    handle_charref = handle_entityref


class BreakMarkup(SourceParser):
    def __init__(self, source: str, scan: str) -> None:
        super().__init__(scan)
        self.source = source
        self.stack: list[tuple[str, bool]] = []
        self.edits: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag == "br":
            self.replace_break(attrs)
        elif tag not in VOID:
            self.stack.append((tag, bool(attrs)))

    def handle_startendtag(self, tag, attrs):
        if tag == "br":
            self.replace_break(attrs)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return

    def replace_break(self, attrs) -> None:
        start = self.source_offset()
        markup = self.get_starttag_text()
        inline = []
        replacement = "\n"
        for tag, has_attrs in reversed(self.stack):
            if has_attrs:
                break
            if tag in {"p", "div"}:
                tags = [*inline, tag]
                replacement = "".join(f"</{name}>" for name in tags) + "\n" + "".join(
                    f"<{name}>" for name in reversed(tags)
                )
                break
            if tag not in INLINE_WRAPPERS:
                break
            inline.append(tag)
        if attrs:
            attr_start = start + TAG_NAME.match(markup).end()
            raw_attrs = self.source[attr_start:start + len(markup) - 1].removesuffix("/")
            replacement = f"<span{raw_attrs}></span>" + replacement
        self.edits.append((start, start + len(markup), replacement))


@dataclass
class Container:
    tag: str
    attrs: list[tuple[str, str | None]]
    start: int
    opening_end: int
    closing_start: int = 0
    end: int = 0
    last_child: Container | None = None


class ContainerMarkup(SourceParser):
    def __init__(self, source: str, scan: str) -> None:
        super().__init__(scan)
        self.visible = list(scan)
        self.output = list(source)
        self.stack: list[Container] = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            start = self.source_offset()
            self.stack.append(Container(tag, attrs, start, start + len(self.get_starttag_text())))

    def handle_startendtag(self, tag, attrs):
        # Leave self-closing nodes in the surrounding source.
        pass

    def handle_data(self, data):
        if not self.stack or any(item.tag in PREFORMATTED for item in self.stack):
            return
        start = self.source_offset()
        for space in HORIZONTAL_SPACE.finditer(data):
            if (space.start() and data[space.start() - 1] in "\r\n"
                    or space.end() < len(data) and data[space.end()] in "\r\n"):
                continue
            self.output[start + space.start()] = " "
            self.erase(start + space.start() + 1, start + space.end())

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            item = self.stack[index]
            if item.tag == tag:
                break
        else:
            return
        balanced = index == len(self.stack) - 1
        del self.stack[index:]
        if not balanced:
            return

        item.closing_start = self.source_offset()
        item.end = self.scan.index(">", item.closing_start) + 1
        body = "".join(self.visible[item.opening_end:item.closing_start])
        if item.tag in EMPTY_WRAPPERS and (not item.attrs or (tag == "p" and item.attrs == [("class", "poems")])):
            empty_body = PLAIN_BREAK.sub("", body) if tag in {"div", "p"} else body
            if not empty_body.strip():
                if tag in {"div", "p"}:
                    for line_break in PLAIN_BREAK.finditer(body):
                        self.erase(item.opening_end + line_break.start(), item.opening_end + line_break.end())
                self.erase_tags(item)
                return

        child = item.last_child
        if (tag in REDUNDANT_WRAPPERS and child and child.tag == tag and not child.attrs
                and not body[:child.start - item.opening_end].strip()
                and not body[child.end - item.opening_end:].strip()):
            self.erase_tags(child)
        if tag in TEXT_BLOCKS and not any(parent.tag in PREFORMATTED for parent in self.stack):
            body = "".join(self.visible[item.opening_end:item.closing_start])
            self.erase(item.opening_end, item.closing_start - len(body.lstrip(" \t")))
            self.erase(item.opening_end + len(body.rstrip(" \t")), item.closing_start)
        if self.stack:
            self.stack[-1].last_child = item

    def erase_tags(self, item: Container) -> None:
        self.erase(item.start, item.opening_end)
        self.erase(item.closing_start, item.end)

    def erase(self, start: int, end: int) -> None:
        self.visible[start:end] = " " * (end - start)
        self.output[start:end] = [""] * (end - start)

    def render(self) -> str:
        lines = []
        for start, end in zip(self.line_starts, [*self.line_starts[1:], len(self.output)]):
            line = "".join(self.output[start:end])
            # A new blank line would end the surrounding raw HTML block in Markdown.
            if len(line) == end - start:
                lines.append(line)
            elif line.strip():
                if not TRAILING_SPACE.search(self.scan[start:end]):
                    line = TRAILING_SPACE.sub("", line)
                lines.append(line)
        return "".join(lines)


def mask(match: re.Match) -> str:
    return re.sub(r"[^\n]", "_", match[0])


def masked_markup(source: str, markdown: bool) -> str:
    scan = JINJA.sub(mask, source)
    if markdown:
        lines = scan.splitlines(keepends=True)
        for token in MarkdownIt("commonmark", {"html": True}).parse(scan):
            if token.type in {"fence", "code_block"}:
                start, end = token.map
                lines[start:end] = [re.sub(r"[^\n]", "_", line) for line in lines[start:end]]
        scan = CODE_SPAN.sub(mask, "".join(lines))

    return scan


def clean_markup(source: str, *, markdown: bool = False) -> str:
    scan = masked_markup(source, markdown)
    parser = LegacyMarkup(source, scan)
    parser.feed(scan)
    parser.close()
    if parser.style_start is not None:
        raise ValueError("Unclosed <style> block")
    cleaned = apply_edits(source, parser.edits)
    breaks = BreakMarkup(cleaned, masked_markup(cleaned, markdown))
    breaks.feed(breaks.scan)
    breaks.close()
    cleaned = apply_edits(cleaned, breaks.edits)
    containers = ContainerMarkup(cleaned, masked_markup(cleaned, markdown))
    containers.feed(containers.scan)
    containers.close()
    return containers.render()


def apply_edits(source: str, edits: list[tuple[int, int, str]]) -> str:
    parts = []
    previous = 0
    for start, end, replacement in edits:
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
