#!/usr/bin/env python3
"""Audit search metadata and real image dimensions in an AFCMS build."""

import argparse
import json
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import html5lib
import yaml
from PIL import Image

SITEMAP = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
IMAGE_SUFFIXES = {".avif", ".gif", ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def audit(output, base):
    origin = urlsplit(base)
    prefix = origin.path
    manifest = json.loads((output / "_afcms/manifest.json").read_text(encoding="utf-8"))
    sitemap = [
        node.text for node in ElementTree.parse(output / "sitemap.xml").findall("sm:url/sm:loc", SITEMAP)
    ]
    indexable = set()
    problems = []
    counts = Counter()
    covers = {}
    media = {}
    image_references = set()
    blank_article_alts = Counter()
    metadata_values = {}

    def local_file(url):
        parsed = urlsplit(url)
        if (parsed.scheme and parsed.scheme != origin.scheme) or (parsed.netloc and parsed.netloc != origin.netloc):
            return None
        path = unquote(parsed.path)
        if prefix and not (path == prefix or path.startswith(prefix + "/")):
            return None
        return path.removeprefix(prefix).lstrip("/")

    for file in sorted(manifest["files"]):
        if Path(file).suffix.lower() in IMAGE_SUFFIXES:
            path = output / file
            with Image.open(path) as image:
                width, height = image.size
            media[file] = {"width": width, "height": height, "bytes": path.stat().st_size}

    for page in manifest["pages"].values():
        route = page["url"]
        canonical = base + route.removeprefix(prefix)
        target = local_file(route)
        if route.endswith("/"):
            target += "index.html"
        document = html5lib.parse((output / target).read_text(encoding="utf-8"), namespaceHTMLElements=False)
        head = document.find("head")
        meta = {node.get("name") or node.get("property"): node.get("content", "") for node in head.findall("meta")}
        robots = {value.strip().lower() for value in meta.get("robots", "").split(",")}
        if "noindex" not in robots:
            indexable.add(canonical)
        canonicals = [link.get("href") for link in head.findall("link") if "canonical" in link.get("rel", "").split()]
        if canonicals != [canonical]:
            problems.append(f"{route} canonical")
        for key in ("description", "og:title", "og:description"):
            if not meta.get(key, "").strip():
                problems.append(f"{route} missing {key}")
        if meta.get("og:url") != canonical:
            problems.append(f"{route} og:url")
        title = head.findtext("title", "").strip()
        if len(head.findall("title")) != 1 or not title:
            problems.append(f"{route} title")
        if canonical in indexable:
            for label, value in (("title", title), ("description", meta.get("description", ""))):
                if value.strip():
                    first_route = metadata_values.setdefault((label, value.strip().casefold()), route)
                    if first_route != route:
                        problems.append(f"{route} {label} duplicates {first_route}")
        main = document.find(".//main")
        if main is None or len(list(main.iter("h1"))) != 1:
            counts["pages_with_multiple_or_missing_h1"] += 1
        cover = meta.get("og:image")
        schemas = head.findall("script[@type='application/ld+json']")
        if not schemas:
            problems.append(f"{route} missing JSON-LD")
        for node in schemas:
            try:
                schema = json.loads(node.text)
                if not isinstance(schema, dict):
                    raise ValueError("Expected a JSON object")
            except (ValueError, TypeError):
                problems.append(f"{route} invalid JSON-LD")
            else:
                counts[f"schema_{schema.get('@type', 'unknown')}"] += 1
                if schema.get("url") != canonical:
                    problems.append(f"{route} JSON-LD URL")
                if schema.get("image") != cover:
                    problems.append(f"{route} JSON-LD image differs from og:image")

        for node in document.iter("img"):
            source = local_file(node.get("src", ""))
            if source in media:
                image_references.add(source)
            if "alt" not in node.attrib:
                problems.append(f"{route} missing alt for {source}")
        for node in document.findall(".//main//*[@class='reading-content']//img"):
            if not node.get("alt", "").strip():
                blank_article_alts[route] += 1
            if not (node.get("width") and node.get("height")):
                counts["article_images_without_html_dimensions"] += 1

        source = local_file(cover) if cover else None
        if cover:
            if not cover.startswith(base + "/") or source not in media:
                problems.append(f"{route} invalid cover URL {cover}")
            else:
                image_references.add(source)
            if meta.get("twitter:image") != cover:
                problems.append(f"{route} twitter:image")
        if canonical not in indexable or not route.removeprefix(prefix).startswith("/articles/news/"):
            continue
        counts["indexable_news"] += 1
        if not cover:
            counts["news_without_cover"] += 1
        if source not in media:
            continue
        width, height = media[source]["width"], media[source]["height"]
        area = width * height
        wide = abs(width / height / (16 / 9) - 1) <= 0.01
        counts["news_with_cover"] += 1
        counts["covers_article_50000_pixels"] += area >= 50_000
        counts["covers_discover_1200px_300000_pixels"] += width >= 1200 and area > 300_000
        counts["covers_discover_16_9"] += wide
        discover_size = width >= 1200 and area > 300_000 and wide
        counts["covers_discover_all_dimensions"] += discover_size
        counts["covers_discover_all_dimensions_and_preview"] += discover_size and "max-image-preview:large" in robots
        covers[route] = {"url": cover, **media[source]}

    if len(sitemap) != len(set(sitemap)) or set(sitemap) != indexable:
        problems.append("Sitemap differs from indexable canonical pages")
    robots_file = (output / "robots.txt").read_text(encoding="utf-8")
    if [line for line in robots_file.splitlines() if line.lower().startswith("sitemap:")] != [f"Sitemap: {base}/sitemap.xml"]:
        problems.append("robots.txt sitemap URL")
    if any(line.partition(":")[2].strip() for line in robots_file.splitlines() if line.lower().startswith("disallow:")):
        problems.append("robots.txt contains a crawl restriction")
    counts.update(pages=len(manifest["pages"]), sitemap_urls=len(sitemap), raster_assets=len(media),
                  referenced_raster_assets=len(image_references), blank_article_alts=sum(blank_article_alts.values()))
    return {
        "base_url": base,
        "counts": dict(sorted(counts.items())),
        "problems": problems,
        "blank_alt_by_route": dict(blank_article_alts),
        "largest_raster_assets": dict(sorted(media.items(), key=lambda item: -item[1]["bytes"])[:10]),
        "news_covers": covers,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".build/site"))
    args = parser.parse_args()
    base = yaml.safe_load(Path("site.yml").read_text(encoding="utf-8"))["site"]["base_url"].rstrip("/")
    report = audit(args.output, base)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report["problems"])


if __name__ == "__main__":
    raise SystemExit(main())
