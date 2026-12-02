#!/usr/bin/env python3
"""Fetch a bounded snapshot of source-page text and referenced image candidates.

Only HTML documents on the configured source host are crawled. No CSS, JS, fonts,
stylesheets, screenshots or unrelated external pages are fetched. The snapshot is
an analysis artifact, not final migrated content: body/article boundaries and media
usage must still be reviewed before publishing anything.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import mimetypes
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASE = "https://csdbf16.ufacsdb.ru/"
UA = "csdbf16-content-migration/1.0 (+https://github.com/r2force/csdbf16; content inventory)"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
SKIP_TEXT = {"script", "style", "noscript", "template"}
NON_PAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".avif", ".bmp", ".tif", ".tiff", ".ico", ".pdf", ".zip", ".rar", ".7z", ".mp3", ".mp4", ".doc", ".docx", ".xls", ".xlsx", ".css", ".js", ".xml")


@dataclass
class Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list["Node | str"] = field(default_factory=list)


class TreeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag.lower(), {str(k).lower(): (v or "") for k, v in attrs})
        self.stack[-1].children.append(node)
        if tag.lower() not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag.lower(), {str(k).lower(): (v or "") for k, v in attrs})
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        tag = tag.lower()
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if data:
            self.stack[-1].children.append(data)


def walk(node: Node):
    for child in node.children:
        if isinstance(child, Node):
            yield child
            yield from walk(child)


def text_of(node: Node) -> str:
    parts: list[str] = []
    def add(current: Node):
        if current.tag in SKIP_TEXT:
            return
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                add(child)
                if child.tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "blockquote"}:
                    parts.append("\n")
    add(node)
    return re.sub(r"[\t\r\f\v ]+", " ", "".join(parts)).strip()


def serialize(node: Node) -> str:
    if node.tag in SKIP_TEXT:
        return ""
    if node.tag == "document":
        return "".join(serialize(c) if isinstance(c, Node) else html.escape(c, quote=False) for c in node.children)
    attrs = "".join(f' {html.escape(k, quote=True)}="{html.escape(v, quote=True)}"' for k, v in node.attrs.items())
    if node.tag in VOID:
        return f"<{node.tag}{attrs}>"
    inside = "".join(serialize(c) if isinstance(c, Node) else html.escape(c, quote=False) for c in node.children)
    return f"<{node.tag}{attrs}>{inside}</{node.tag}>"


def normalize(url: str, base: str, same_host: bool = True, *, allow_non_page: bool = False) -> str | None:
    url = html.unescape(url.strip())
    if not url or url.startswith(("#", "data:", "javascript:", "mailto:", "tel:")):
        return None
    absolute = urllib.parse.urljoin(base, url)
    parts = urllib.parse.urlsplit(absolute)
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        return None
    if same_host and parts.hostname.lower() != urllib.parse.urlsplit(base).hostname.lower():
        return None
    if same_host and not allow_non_page and parts.path.lower().endswith(NON_PAGE_SUFFIXES):
        return None
    tracking = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "_ga", "phpsessid", "sessionid", "sid"}
    query = [(key, value) for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
             if key.lower() not in tracking and not key.lower().startswith("utm_")]
    clean_query = urllib.parse.urlencode(query, doseq=True)
    # urllib.request rejects non-ASCII URL components unless they are percent-encoded.
    encoded_path = urllib.parse.quote(parts.path or "/", safe="/:@!$&'()*+,;=-._~%")
    encoded_query = urllib.parse.quote(clean_query, safe="=&?/:@!$'()*+,;-._~%")
    return urllib.parse.urlunsplit((parts.scheme.lower(), parts.netloc, encoded_path, encoded_query, ""))


def srcset_urls(value: str) -> list[str]:
    found = []
    for part in value.split(","):
        token = part.strip().split()
        if token and not token[0].startswith("data:"):
            found.append(token[0])
    return found


def get(url: str, timeout: float, max_bytes: int) -> tuple[int, dict[str, str], bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,image/*,*/*;q=0.5"})
    try:
        response = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        # Keep ordinary 4xx/5xx responses in the inventory, not as transport failures.
        response = exc
    with response:
        final = response.geturl()
        headers = {k.lower(): v for k, v in response.headers.items()}
        length = headers.get("content-length", "")
        if length.isdigit() and int(length) > max_bytes:
            raise ValueError(f"response too large ({length} > {max_bytes})")
        data = response.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError(f"response exceeded limit {max_bytes}")
        return response.status, headers, data, final


def parse_srcset(value: str, page_url: str) -> list[str]:
    return [u for raw in srcset_urls(value) if (u := normalize(raw, page_url, same_host=False))]


def get_image(url: str, timeout: float, max_bytes: int) -> tuple[int, dict[str, str], bytes, str]:
    try:
        return get(url, timeout, max_bytes)
    except (urllib.error.URLError, TimeoutError):
        original = urllib.parse.urlsplit(url)
        if original.scheme.lower() != "http":
            raise
        secure_url = urllib.parse.urlunsplit(("https", original.netloc, original.path, original.query, ""))
        return get(secure_url, timeout, max_bytes)


def sniff_image(data: bytes, content_type: str) -> tuple[bool, str]:
    if data.startswith(b"\xff\xd8\xff"): return True, "JPEG"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return True, "PNG"
    if data.startswith((b"GIF87a", b"GIF89a")): return True, "GIF"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP": return True, "WEBP"
    if data.startswith(b"BM"): return True, "BMP"
    if data.startswith((b"II*\x00", b"MM\x00*")): return True, "TIFF"
    if b"ftypavif" in data[:32]: return True, "AVIF"
    if content_type.lower().split(";", 1)[0].strip() == "image/svg+xml":
        try:
            root = ET.fromstring(data)
            if root.tag.rsplit("}", 1)[-1].lower() == "svg": return True, "SVG"
        except ET.ParseError:
            pass
    return False, "unknown"


def safe_ext(url: str, content_type: str, fmt: str) -> str:
    ext = Path(urllib.parse.urlsplit(url).path).suffix.lower()
    if ext in {".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".avif", ".bmp", ".tif", ".tiff"}:
        return ext
    guessed = mimetypes.guess_extension(content_type.split(";", 1)[0].strip()) or ""
    if guessed in {".jpe", ".jpeg"}: guessed = ".jpg"
    return guessed or {"JPEG": ".jpg", "PNG": ".png", "GIF": ".gif", "SVG": ".svg", "WEBP": ".webp", "AVIF": ".avif"}.get(fmt, ".bin")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE)
    parser.add_argument("--output", default="migration/.cache/source-snapshot")
    parser.add_argument("--max-pages", type=int, default=2500)
    parser.add_argument("--max-images", type=int, default=2500)
    parser.add_argument("--max-image-bytes", type=int, default=20 * 1024 * 1024)
    parser.add_argument("--max-total-media-bytes", type=int, default=512 * 1024 * 1024)
    parser.add_argument("--max-html-bytes", type=int, default=12 * 1024 * 1024)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    source_host = urllib.parse.urlsplit(base).hostname
    output = (ROOT / args.output).resolve()
    pages_dir, media_dir = output / "pages", output / "media"
    pages_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    report = {"source": base, "started_at_utc": datetime.now(timezone.utc).isoformat(), "pages": 0, "media_references": 0, "media_downloaded": 0, "media_bytes": 0, "errors": [], "sitemaps": [], "limits": vars(args)}

    robots = urllib.robotparser.RobotFileParser()
    robots_url = urllib.parse.urljoin(base, "/robots.txt")
    try:
        _, _, robots_data, _ = get(robots_url, args.timeout, 1024 * 1024)
        robots.parse(robots_data.decode("utf-8", "replace").splitlines())
        sitemap_urls = [line.split(":", 1)[1].strip() for line in robots_data.decode("utf-8", "replace").splitlines() if line.lower().startswith("sitemap:")]
    except Exception as exc:
        report["errors"].append({"url": robots_url, "stage": "robots", "error": str(exc)})
        robots.parse([])
        sitemap_urls = []
    if not sitemap_urls:
        sitemap_urls = [urllib.parse.urljoin(base, "/sitemap.xml")]

    queue = [base]
    seen_sitemaps = set()
    while sitemap_urls and len(seen_sitemaps) < 30:
        sitemap = sitemap_urls.pop(0)
        normalized_map = normalize(sitemap, base, same_host=True, allow_non_page=True)
        if not normalized_map or normalized_map in seen_sitemaps: continue
        seen_sitemaps.add(normalized_map)
        try:
            status, headers, data, final = get(normalized_map, args.timeout, args.max_html_bytes)
            if urllib.parse.urlsplit(final).hostname != source_host:
                raise ValueError(f"cross-host sitemap redirect: {final}")
            if status != 200:
                report["sitemaps"].append({"url": normalized_map, "status": status, "locations": 0})
                continue
            xml = ET.fromstring(data)
            root_name = xml.tag.rsplit("}", 1)[-1].lower()
            locs = [e.text.strip() for e in xml.iter() if e.tag.rsplit("}", 1)[-1].lower() == "loc" and e.text]
            report["sitemaps"].append({"url": normalized_map, "status": status, "content_type": headers.get("content-type", ""), "kind": root_name, "locations": len(locs)})
            if root_name == "sitemapindex": sitemap_urls.extend(locs)
            else:
                queue.extend(u for raw in locs if (u := normalize(raw, base, same_host=True)))
        except Exception as exc:
            report["errors"].append({"url": normalized_map, "stage": "sitemap", "error": str(exc)})
        time.sleep(args.delay)

    pending = list(dict.fromkeys(queue))
    visited: set[str] = set()
    records: list[dict] = []
    pages_path = output / "pages.jsonl"
    pages_stream = pages_path.open("w", encoding="utf-8", newline="\n")
    def append_page(record: dict) -> None:
        records.append(record)
        pages_stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        pages_stream.flush()
    media_refs: dict[str, list[dict]] = {}
    consecutive_page_network_errors = 0
    while pending and len(visited) < args.max_pages:
        page_url = pending.pop(0)
        if page_url in visited: continue
        visited.add(page_url)
        if not robots.can_fetch(UA, page_url):
            append_page({"source_url": page_url, "http_status": None, "extraction_status": "blocked-by-robots"})
            continue
        try:
            status, headers, raw, final = get(page_url, args.timeout, args.max_html_bytes)
            if urllib.parse.urlsplit(final).hostname != source_host:
                raise ValueError(f"cross-host page redirect: {final}")
            ctype = headers.get("content-type", "")
            if "html" not in ctype.lower() and not raw.lstrip().lower().startswith((b"<!doctype html", b"<html")):
                consecutive_page_network_errors = 0
                append_page({"source_url": page_url, "final_url": final, "http_status": status, "content_type": ctype, "extraction_status": "not-html"})
                continue
            charset_match = re.search(r"charset=([\w.-]+)", ctype, re.I)
            encoding = charset_match.group(1) if charset_match else "utf-8"
            try: document = raw.decode(encoding, "replace")
            except LookupError: document = raw.decode("utf-8", "replace")
            dom = TreeParser()
            dom.feed(document)
            nodes = list(walk(dom.root))
            title = next((text_of(n) for n in nodes if n.tag == "title" and text_of(n)), "")
            canonical = ""
            for n in nodes:
                if n.tag == "link" and "canonical" in n.attrs.get("rel", "").lower().split():
                    canonical = normalize(n.attrs.get("href", ""), final, same_host=False) or ""
                    break
            meta = {}
            for n in nodes:
                if n.tag == "meta":
                    key = n.attrs.get("property") or n.attrs.get("name") or n.attrs.get("itemprop")
                    if key and n.attrs.get("content"):
                        meta[key] = n.attrs["content"]
            headings = [{"level": n.tag, "text": text_of(n)} for n in nodes if n.tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and text_of(n)]
            article_candidates = []
            for index, n in enumerate(nodes):
                if n.tag in {"article", "main"} or n.attrs.get("itemprop", "").lower() == "articlebody":
                    article_candidates.append({"ordinal": index, "tag": n.tag, "id": n.attrs.get("id", ""), "class_tokens": n.attrs.get("class", "").split(), "itemprop": n.attrs.get("itemprop", ""), "text": text_of(n), "semantic_html": serialize(n)})
            anchors, images = [], []
            for n in nodes:
                if n.tag == "a" and n.attrs.get("href"):
                    href = normalize(n.attrs["href"], final, same_host=True)
                    if href: anchors.append({"url": href, "text": text_of(n), "rel": n.attrs.get("rel", "")})
                if n.tag == "img" or (n.tag == "source" and n.attrs.get("srcset")):
                    attr_urls = []
                    for key in ("src", "data-src", "data-original", "data-lazy-src"):
                        if n.attrs.get(key): attr_urls.append((key, [n.attrs[key]]))
                    for key in ("srcset", "data-srcset"):
                        if n.attrs.get(key): attr_urls.append((key, srcset_urls(n.attrs[key])))
                    for source_attr, raw_urls in attr_urls:
                        for raw_url in raw_urls:
                            image_url = normalize(raw_url, final, same_host=False)
                            if image_url:
                                ref = {"source_url": image_url, "source_page": page_url, "element": n.tag, "attribute": source_attr, "alt": n.attrs.get("alt", ""), "title": n.attrs.get("title", ""), "page_context": text_of(n.parent) if hasattr(n, "parent") else ""}
                                images.append(ref)
                                media_refs.setdefault(image_url, []).append(ref)
            og_image = meta.get("og:image", "")
            if og_image:
                image_url = normalize(og_image, final, same_host=False)
                if image_url:
                    ref = {"source_url": image_url, "source_page": page_url, "element": "meta", "attribute": "og:image", "alt": "", "title": "", "page_context": "metadata"}
                    images.append(ref)
                    media_refs.setdefault(image_url, []).append(ref)
            body = next((n for n in nodes if n.tag == "body"), dom.root)
            digest = hashlib.sha256(page_url.encode("utf-8")).hexdigest()
            page_file = pages_dir / f"{digest}.html"
            markup = serialize(body).replace("\r\n", "\n").replace("\r", "\n")
            page_file.write_text(markup, encoding="utf-8", newline="\n")
            internal_links = list(dict.fromkeys(a["url"] for a in anchors))
            for link in internal_links:
                if link not in visited and link not in pending: pending.append(link)
            consecutive_page_network_errors = 0
            append_page({
                "source_url": page_url, "canonical_url": canonical or page_url, "final_url": final,
                "http_status": status, "content_type": ctype, "charset": encoding, "title": title,
                "meta": meta, "headings": headings, "paragraphs": [text_of(n) for n in nodes if n.tag == "p" and text_of(n)],
                "article_candidates": article_candidates, "semantic_body_file": f"pages/{page_file.name}",
                "internal_links": anchors, "image_references": images,
                "extraction_status": "html-captured-semantic-only-css-js-not-fetched",
            })
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, UnicodeError) as exc:
            append_page({"source_url": page_url, "extraction_status": "fetch-error", "error": str(exc)})
            report["errors"].append({"url": page_url, "stage": "page", "error": str(exc)})
            if isinstance(exc, (urllib.error.URLError, TimeoutError)):
                consecutive_page_network_errors += 1
                if consecutive_page_network_errors >= 5:
                    report["early_stop_reason"] = "five consecutive page network failures"
                    print("Stopping page crawl after five consecutive network failures", flush=True)
                    break
            else:
                consecutive_page_network_errors = 0
        if len(visited) == 1 or len(visited) % 25 == 0:
            print(f"Page crawl progress: {len(visited)} attempted, {len(records)} recorded, {len(pending)} queued", flush=True)
        time.sleep(args.delay)
    pages_stream.close()

    media_rows = []
    media_csv_path = output / "media.csv"
    media_fields = ["source_url", "referenced_by", "source_pages", "alt_texts", "http_status", "final_url", "content_type", "format", "size_bytes", "sha256", "artifact_path", "status", "error"]
    media_stream = media_csv_path.open("w", encoding="utf-8", newline="")
    media_writer = csv.DictWriter(media_stream, fieldnames=media_fields, lineterminator="\n")
    media_writer.writeheader()
    media_failures_by_host: dict[str, int] = {}
    unavailable_media_hosts: set[str] = set()
    total_media_bytes = 0
    report["media_references"] = len(media_refs)
    report["media_attempted"] = 0
    for index, (image_url, refs) in enumerate(media_refs.items()):
        host = (urllib.parse.urlsplit(image_url).hostname or "").lower()
        result = {"source_url": image_url, "referenced_by": len(refs), "source_pages": ";".join(sorted({r["source_page"] for r in refs})), "alt_texts": " | ".join(dict.fromkeys(r["alt"] for r in refs if r.get("alt"))), "http_status": "", "final_url": "", "content_type": "", "format": "", "size_bytes": "", "sha256": "", "artifact_path": "", "status": "not-downloaded", "error": ""}
        if index >= args.max_images:
            result["status"] = "skipped-image-count-limit"
        elif total_media_bytes >= args.max_total_media_bytes:
            result["status"] = "skipped-total-size-limit"
        elif host in unavailable_media_hosts:
            result["status"] = "skipped-host-after-consecutive-network-failures"
        else:
            try:
                report["media_attempted"] += 1
                media_timeout = min(args.timeout, 10.0)
                status, headers, data, final = get_image(image_url, media_timeout, args.max_image_bytes)
                media_failures_by_host[host] = 0
                ok, fmt = sniff_image(data, headers.get("content-type", ""))
                result.update({"http_status": status, "final_url": final, "content_type": headers.get("content-type", ""), "format": fmt, "size_bytes": len(data)})
                if status < 200 or status >= 300:
                    result["status"] = f"http-{status}"
                elif not ok:
                    result["status"] = "rejected-not-an-image"
                elif urllib.parse.urlsplit(final).scheme not in {"http", "https"}:
                    result["status"] = "rejected-unsafe-redirect"
                else:
                    digest = hashlib.sha256(data).hexdigest()
                    basename = Path(urllib.parse.unquote(urllib.parse.urlsplit(final).path)).name
                    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", basename).strip(".-")[:80] or "image"
                    ext = safe_ext(final, headers.get("content-type", ""), fmt)
                    if Path(safe).suffix.lower() != ext:
                        safe = Path(safe).stem + ext
                    target = media_dir / digest[:2] / f"{digest[:16]}-{safe}"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if not target.exists(): target.write_bytes(data)
                    result.update({"sha256": digest, "artifact_path": target.relative_to(output).as_posix(), "status": "downloaded"})
                    total_media_bytes += len(data)
                    report["media_downloaded"] += 1
                    report["media_bytes"] = total_media_bytes
            except Exception as exc:
                result["status"] = "download-error"
                result["error"] = str(exc)
                report["errors"].append({"url": image_url, "stage": "media", "error": str(exc)})
                if isinstance(exc, (urllib.error.URLError, TimeoutError)):
                    media_failures_by_host[host] = media_failures_by_host.get(host, 0) + 1
                    if media_failures_by_host[host] >= 5:
                        unavailable_media_hosts.add(host)
                        result["status"] = "download-error-host-circuit-opened"
                        print(f"Skipping remaining media URLs for {host} after five network failures", flush=True)
        media_rows.append(result)
        media_writer.writerow(result)
        media_stream.flush()
        if index == 0 or (index + 1) % 25 == 0:
            print(f"Media progress: {index + 1}/{len(media_refs)} URLs, {report['media_downloaded']} downloaded, {total_media_bytes} bytes", flush=True)
        if not result["status"].startswith("skipped-"):
            time.sleep(args.delay)
    media_stream.close()
    report["media_hosts_circuit_opened"] = sorted(unavailable_media_hosts)
    report["pages"] = len(records)
    report["unique_source_urls_attempted"] = len(visited)
    report["urls_remaining_at_page_limit"] = len(pending)
    report["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["media_status_counts"] = {}
    for row in media_rows:
        report["media_status_counts"][row["status"]] = report["media_status_counts"].get(row["status"], 0) + 1
    (output / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("source", "pages", "unique_source_urls_attempted", "media_references", "media_downloaded", "media_bytes", "errors", "urls_remaining_at_page_limit")}, ensure_ascii=False, indent=2))
    print(f"Snapshot written under {output}")
    return 0 if report["pages"] and not report["urls_remaining_at_page_limit"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
