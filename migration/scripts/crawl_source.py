#!/usr/bin/env python3
"""Bounded, same-host HTML discovery for the csdbf16 source site.

This deliberately records discovery signals only; it does not classify articles or
extract bodies. That needs a verified content selector from real source HTML.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.robotparser
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASE = "https://csdbf16.ufacsdb.ru/"
UA = "csdbf16-content-migration/1.0 (bounded content inventory)"


class PageSignals(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.h1 = []
        self.anchors: list[str] = []
        self.images: list[dict[str, str]] = []
        self.canonical = ""
        self._title = self._h1 = False
        self._ignore = 0
        self._anchor: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "noscript"}:
            self._ignore += 1
        if tag == "title": self._title = True
        if tag == "h1": self._h1 = True
        if tag == "a": self._anchor = attrs.get("href")
        if tag == "link" and attrs.get("rel", "").lower() == "canonical":
            self.canonical = attrs.get("href", "")
        if tag == "img":
            self.images.append({k: attrs.get(k, "") for k in ("src", "alt", "srcset", "title")})
        if tag == "source" and attrs.get("srcset"):
            self.images.append({"src": "", "alt": "", "srcset": attrs["srcset"], "title": ""})

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self._ignore:
            self._ignore -= 1
        if tag == "title": self._title = False
        if tag == "h1": self._h1 = False
        if tag == "a" and self._anchor:
            self.anchors.append(self._anchor)
            self._anchor = None

    def handle_data(self, data):
        if self._ignore: return
        text = " ".join(data.split())
        if text and self._title: self.title.append(text)
        if text and self._h1: self.h1.append(text)


def normalized(url: str, base: str) -> str | None:
    absolute = urllib.parse.urljoin(base, url.strip())
    parts = urllib.parse.urlsplit(absolute)
    base_parts = urllib.parse.urlsplit(base)
    if parts.scheme not in {"http", "https"} or parts.hostname != base_parts.hostname:
        return None
    if parts.path.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".pdf", ".zip", ".css", ".js")):
        return None
    path = parts.path or "/"
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def request(url: str, timeout: float) -> tuple[int, str, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xml,*/*;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        final = response.geturl()
        return response.status, response.headers.get("Content-Type", ""), response.read(), final


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE)
    parser.add_argument("--max-pages", type=int, default=2500)
    parser.add_argument("--delay", type=float, default=0.5)
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--output", default="migration/reports/source-discovery.json")
    args = parser.parse_args()
    base = args.base_url.rstrip("/") + "/"
    host = urllib.parse.urlsplit(base).hostname
    robots = urllib.robotparser.RobotFileParser(urllib.parse.urljoin(base, "/robots.txt"))
    try:
        robots.read()
    except Exception as exc:
        print(f"WARNING: robots.txt unavailable: {exc}")
    result = {"source": base, "started_at_utc": datetime.now(timezone.utc).isoformat(), "pages": [], "sitemaps": [], "errors": []}
    seeds = deque([base])
    sitemap_urls = []
    robots_url = urllib.parse.urljoin(base, "/robots.txt")
    try:
        _, _, robots_bytes, _ = request(robots_url, args.timeout)
        for line in robots_bytes.decode("utf-8", "replace").splitlines():
            if line.lower().startswith("sitemap:"):
                sitemap_urls.append(line.split(":", 1)[1].strip())
    except Exception as exc:
        result["errors"].append({"url": robots_url, "error": str(exc)})
    if not sitemap_urls:
        sitemap_urls = [urllib.parse.urljoin(base, "/sitemap.xml")]
    for sitemap in sitemap_urls:
        try:
            status, ctype, body, final = request(sitemap, args.timeout)
            if urllib.parse.urlsplit(final).hostname != host:
                raise ValueError(f"cross-host sitemap redirect: {final}")
            root = ET.fromstring(body)
            locs = [el.text.strip() for el in root.iter() if el.tag.rsplit("}", 1)[-1] == "loc" and el.text]
            result["sitemaps"].append({"url": sitemap, "status": status, "content_type": ctype, "locations": len(locs)})
            for loc in locs:
                candidate = normalized(loc, base)
                if candidate: seeds.append(candidate)
        except Exception as exc:
            result["errors"].append({"url": sitemap, "error": str(exc)})
    queue, seen = deque(seeds), set()
    while queue and len(seen) < args.max_pages:
        url = queue.popleft()
        if url in seen: continue
        seen.add(url)
        if not robots.can_fetch(UA, url):
            result["pages"].append({"url": url, "crawl_status": "disallowed-by-robots"})
            continue
        try:
            status, content_type, body, final = request(url, args.timeout)
            if urllib.parse.urlsplit(final).hostname != host:
                raise ValueError(f"cross-host redirect: {final}")
            record = {"url": url, "canonical_url": "", "final_url": final, "http_status": status,
                      "content_type": content_type, "title": "", "h1": [], "internal_links": [],
                      "image_references": [], "extraction_status": "discovery-only-body-not-extracted"}
            if "html" in content_type.lower() or body.lstrip().lower().startswith((b"<!doctype html", b"<html")):
                dom = PageSignals()
                dom.feed(body.decode("utf-8", "replace"))
                record["title"] = " ".join(dom.title)
                record["h1"] = dom.h1
                record["canonical_url"] = normalized(dom.canonical, base) if dom.canonical else ""
                for href in dom.anchors:
                    dest = normalized(href, base)
                    if dest:
                        record["internal_links"].append(dest)
                        if dest not in seen: queue.append(dest)
                for image in dom.images:
                    image["src"] = urllib.parse.urljoin(final, image["src"]) if image["src"] else ""
                    image["srcset"] = image["srcset"]
                    record["image_references"].append(image)
            result["pages"].append(record)
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, ET.ParseError) as exc:
            result["errors"].append({"url": url, "error": str(exc)})
        time.sleep(max(0, args.delay))
    result["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
    result["pages_discovered"] = len(result["pages"])
    result["pages_attempted"] = len(seen)
    result["queue_remaining"] = len(queue)
    output = (ROOT / args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Visited {len(seen)} URLs; recorded {len(result['pages'])} pages and {len(result['errors'])} errors -> {output.relative_to(ROOT)}")
    print("NOTE: discovery output is not a validated article inventory; inspect source templates and content selectors before extraction.")
    return 0 if not result["errors"] and not queue else 1


if __name__ == "__main__":
    raise SystemExit(main())
