#!/usr/bin/env python3
"""Analyze a completed source snapshot into a review-only article inventory.

This does not publish AFCMS content or claim that the crawl is complete. It
extracts only candidate Joomla article records under /novosti/<numeric-id>- and
keeps all generated machine data inside the ignored snapshot cache.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from snapshot_source import Node, TreeParser, normalize, text_of, walk  # noqa: E402

ARTICLE_PATH = re.compile(r"/novosti/(\d+)-", re.IGNORECASE)


def descendants(node: Node):
    return list(walk(node))


def collect_article_text(node: Node, page_url: str) -> tuple[list[str], list[str]]:
    paragraphs: list[str] = []
    image_urls: list[str] = []

    def visit(current: Node) -> None:
        classes = set(current.attrs.get("class", "").split())
        if current.attrs.get("id", "").lower() == "jb-sn" or "pagenav" in classes:
            return
        if current.tag == "p":
            text = text_of(current)
            if text:
                paragraphs.append(text)
        if current.tag == "img":
            src = current.attrs.get("src") or current.attrs.get("data-src") or current.attrs.get("data-original")
            if src and (absolute := normalize(src, page_url, same_host=False)):
                image_urls.append(absolute)
        if current.tag == "source":
            src = current.attrs.get("src")
            if src and (absolute := normalize(src, page_url, same_host=False)):
                image_urls.append(absolute)
            for candidate in current.attrs.get("srcset", "").split(","):
                item = candidate.strip().split()
                if item and (absolute := normalize(item[0], page_url, same_host=False)):
                    image_urls.append(absolute)
        for child in current.children:
            if isinstance(child, Node):
                visit(child)

    visit(node)
    return paragraphs, list(dict.fromkeys(image_urls))


def extract(snapshot: Path) -> tuple[list[dict], dict]:
    pages_path = snapshot / "pages.jsonl"
    summary_path = snapshot / "summary.json"
    records = [json.loads(line) for line in pages_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    articles: list[dict] = []
    seen_ids: set[str] = set()
    seen_canonicals: Counter[str] = Counter()

    for record in records:
        match = ARTICLE_PATH.search(record.get("source_url", ""))
        if not match:
            continue
        source_id = match.group(1)
        body_file = record.get("semantic_body_file")
        if not body_file:
            articles.append({
                "source_id": source_id,
                "source_url": record["source_url"],
                "canonical_url": record.get("canonical_url", ""),
                "http_status": record.get("http_status", ""),
                "title": record.get("title", ""),
                "extraction_status": record.get("extraction_status", "missing-semantic-body"),
                "body_paragraphs": [],
                "article_image_urls": [],
                "semantic_body_file": "",
            })
            continue
        path = snapshot / body_file
        parser = TreeParser()
        parser.feed(path.read_text(encoding="utf-8"))
        nodes = descendants(parser.root)
        containers = [
            node for node in nodes
            if node.tag == "div" and "item-page" in node.attrs.get("class", "").split()
        ]
        if not containers:
            articles.append({
                "source_id": source_id,
                "source_url": record["source_url"],
                "canonical_url": record.get("canonical_url", ""),
                "http_status": record.get("http_status", ""),
                "title": record.get("title", ""),
                "extraction_status": "article-container-not-found",
                "body_paragraphs": [],
                "article_image_urls": [],
                "semantic_body_file": body_file,
            })
            continue
        # A single item-page was observed per article. If not, retain the first
        # and make the ambiguity explicit instead of merging unrelated content.
        container = containers[0]
        paragraphs, image_urls = collect_article_text(container, record["source_url"])
        headings = [text_of(node) for node in descendants(container) if node.tag in {"h1", "h2"} and text_of(node)]
        title = next((heading for heading in headings if heading.strip()), record.get("title", ""))
        extraction_status = "candidate-body-extracted"
        if len(containers) != 1:
            extraction_status = f"ambiguous-item-page-count-{len(containers)}"
        elif not paragraphs:
            extraction_status = "article-container-without-paragraphs"
        canonical = record.get("canonical_url") or record["source_url"]
        seen_ids.add(source_id)
        seen_canonicals[canonical] += 1
        articles.append({
            "source_id": source_id,
            "source_url": record["source_url"],
            "canonical_url": canonical,
            "http_status": record.get("http_status", ""),
            "title": title,
            "extraction_status": extraction_status,
            "body_paragraphs": paragraphs,
            "article_image_urls": image_urls,
            "semantic_body_file": body_file,
        })

    valid_ids = sorted(int(value) for value in seen_ids)
    status_counts = Counter(article["extraction_status"] for article in articles)
    summary_result = {
        "snapshot_pages": len(records),
        "article_url_candidates": len(articles),
        "article_ids_unique": len(seen_ids),
        "article_id_min": min(valid_ids) if valid_ids else None,
        "article_id_max": max(valid_ids) if valid_ids else None,
        "numeric_id_gaps_within_observed_range": sorted(set(range(min(valid_ids), max(valid_ids) + 1)) - set(valid_ids)) if valid_ids else [],
        "article_extraction_status_counts": dict(status_counts),
        "duplicate_canonical_urls": {url: count for url, count in seen_canonicals.items() if count > 1},
        "snapshot_started_at_utc": summary.get("started_at_utc"),
        "snapshot_completed_at_utc": summary.get("completed_at_utc"),
        "snapshot_early_stop_reason": summary.get("early_stop_reason"),
    }
    return articles, summary_result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default="migration/cache/source-snapshot")
    parser.add_argument("--csv", default="migration/reports/source-article-candidates-2026-12-01.csv")
    parser.add_argument("--image-csv", default="migration/reports/source-image-candidates-2026-12-01.csv")
    args = parser.parse_args()
    snapshot = (ROOT / args.snapshot).resolve()
    csv_path = (ROOT / args.csv).resolve()
    articles, report = extract(snapshot)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "source_id", "title", "source_url", "canonical_url", "http_status",
        "extraction_status", "article_paragraph_count", "article_text_characters",
        "article_image_reference_count", "article_image_urls", "semantic_body_file",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for article in articles:
            writer.writerow({
                "source_id": article["source_id"],
                "title": article["title"],
                "source_url": article["source_url"],
                "canonical_url": article["canonical_url"],
                "http_status": article["http_status"],
                "extraction_status": article["extraction_status"],
                "article_paragraph_count": len(article["body_paragraphs"]),
                "article_text_characters": sum(len(text) for text in article["body_paragraphs"]),
                "article_image_reference_count": len(article["article_image_urls"]),
                "article_image_urls": " | ".join(article["article_image_urls"]),
                "semantic_body_file": article["semantic_body_file"],
            })
    machine_path = snapshot / "article-candidates.jsonl"
    with machine_path.open("w", encoding="utf-8", newline="\n") as stream:
        for article in articles:
            stream.write(json.dumps(article, ensure_ascii=False, separators=(",", ":")) + "\n")

    image_csv_path = (ROOT / args.image_csv).resolve()
    provided_root = snapshot / "provided-images"
    provided_files = [path for path in provided_root.rglob("*") if path.is_file()]
    by_relative = {path.relative_to(provided_root).as_posix(): path for path in provided_files}
    by_basename: dict[str, list[Path]] = {}
    by_sha256: dict[str, list[Path]] = {}
    for path in provided_files:
        by_basename.setdefault(path.name.casefold(), []).append(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        by_sha256.setdefault(digest, []).append(path)
    media_rows = {}
    media_csv = snapshot / "media.csv"
    if media_csv.exists():
        with media_csv.open(encoding="utf-8", newline="") as stream:
            media_rows = {row["source_url"]: row for row in csv.DictReader(stream)}
    image_rows = []
    mapping_counts: Counter[str] = Counter()
    for article in articles:
        for image_url in article["article_image_urls"]:
            url_path = urllib.parse.unquote(urllib.parse.urlsplit(image_url).path)
            source_relative = url_path.split("/images/", 1)[1] if "/images/" in url_path else ""
            exact_path = by_relative.get(source_relative) if source_relative else None
            basename_matches = by_basename.get(Path(url_path).name.casefold(), [])
            local_candidates = [exact_path] if exact_path else basename_matches
            local_candidates = list(dict.fromkeys(local_candidates))
            media = media_rows.get(image_url, {})
            downloaded_path = snapshot / media["artifact_path"] if media.get("artifact_path") else None
            downloaded_sha = media.get("sha256", "")
            hash_matches = by_sha256.get(downloaded_sha, []) if downloaded_sha else []
            if hash_matches:
                local_candidates = hash_matches
            confirmed_by_sha = bool(hash_matches and media.get("status") == "downloaded")
            if confirmed_by_sha:
                local_status = "sha256-confirmed-against-source-download"
            elif exact_path:
                local_status = "exact-relative-path-candidate-unverified"
            elif len(local_candidates) == 1:
                local_status = "unique-basename-candidate-unverified"
            elif len(local_candidates) > 1:
                local_status = "ambiguous-basename-candidates"
            else:
                local_status = "no-provided-file-match"
            mapping_counts[local_status] += 1
            image_rows.append({
                "source_id": article["source_id"],
                "article_title": article["title"],
                "article_url": article["source_url"],
                "image_url": image_url,
                "media_status": media.get("status", "not-attempted-or-not-recorded"),
                "media_http_status": media.get("http_status", ""),
                "downloaded_artifact_path": media.get("artifact_path", ""),
                "provided_image_candidates": " | ".join(path.relative_to(provided_root).as_posix() for path in local_candidates),
                "local_mapping_status": local_status,
                "sha256_confirmed": "yes" if confirmed_by_sha else "no",
            })
    image_csv_path.parent.mkdir(parents=True, exist_ok=True)
    image_fields = [
        "source_id", "article_title", "article_url", "image_url", "media_status",
        "media_http_status", "downloaded_artifact_path", "provided_image_candidates",
        "local_mapping_status", "sha256_confirmed",
    ]
    with image_csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=image_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(image_rows)
    report["article_image_reference_rows"] = len(image_rows)
    report["article_image_urls_unique"] = len({row["image_url"] for row in image_rows})
    report["articles_with_article_images"] = sum(bool(article["article_image_urls"]) for article in articles)
    report["article_image_local_match_status_counts"] = dict(mapping_counts)
    report["image_candidate_csv"] = str(image_csv_path.relative_to(ROOT))
    report["candidate_csv"] = str(csv_path.relative_to(ROOT))
    report["candidate_jsonl"] = str(machine_path.relative_to(ROOT))
    report["note"] = "Review-only URL-based candidates; not a complete source inventory or approved migration content."
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if articles else 1


if __name__ == "__main__":
    raise SystemExit(main())
