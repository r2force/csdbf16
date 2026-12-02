#!/usr/bin/env python3
"""Materialize the directly captured Joomla News articles into an AFCMS site.

This script must run only after AFCMS 0.1.0 has initialized the editorial preset
in a clean temporary directory. It keeps owner-provided migration/images intact,
uses the exact media bytes downloaded from each in-article source URL, and does
not compare hashes against provided files.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_source_snapshot import extract  # noqa: E402
from clean_legacy_markup import clean_markup  # noqa: E402
from snapshot_source import Node, TreeParser, normalize, serialize, walk  # noqa: E402

ARTICLE_PATH = re.compile(r"/novosti/(\d+)-", re.IGNORECASE)
SKIP_IDS = {"jb-sn"}
SKIP_CLASSES = {"pagenav"}


def markdown_escape(value: str) -> str:
    special = set('!"#$%&\'()*+,-./:;<=>?@[]\\^_`{|}~')
    escaped = "".join("\\" + char if char in special else char for char in str(value))
    return " ".join(escaped.splitlines())


def yaml_string(value: str) -> str:
    # JSON quoted strings are valid YAML double-quoted scalars.
    return json.dumps(value, ensure_ascii=False)


def jinja_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def jinja_token(token_map: dict[str, str], expression: str) -> str:
    token = f"MIGRATION_AFCMS_TOKEN_{len(token_map):05d}_END"
    token_map[token] = expression
    return token


def clone_node(node: Node) -> Node:
    return Node(node.tag, dict(node.attrs), [clone_node(child) if isinstance(child, Node) else child for child in node.children])


def excluded(node: Node) -> bool:
    return node.attrs.get("id", "").lower() in SKIP_IDS or bool(SKIP_CLASSES & set(node.attrs.get("class", "").split()))


def transform_article_html(
    container: Node,
    *,
    source_url: str,
    source_id: str,
    image_targets: dict[str, str],
    article_ids_by_source_id: dict[str, str],
    news_id: str,
    token_map: dict[str, str],
    unresolved_links: list[dict],
    page_ids_by_url: dict[str, str] | None = None,
    unavailable_images: frozenset[str] = frozenset(),
    unavailable_image_alt_omissions: dict[str, str] | None = None,
    title_tag: str = "h2",
    external_link_overrides: dict[str, str] | None = None,
    unavailable_links: frozenset[str] = frozenset(),
) -> str:
    root = clone_node(container)
    title_removed = False
    page_ids_by_url = page_ids_by_url or {}
    external_link_overrides = external_link_overrides or {}
    unavailable_image_alt_omissions = unavailable_image_alt_omissions or {}

    def visit(node: Node) -> None:
        nonlocal title_removed
        kept = []
        for child in node.children:
            if isinstance(child, str):
                kept.append(child)
                continue
            if excluded(child):
                continue
            if not title_removed and child.tag == title_tag:
                # The Joomla article heading is already stored in front matter.
                title_removed = True
                continue
            if child.tag == "img" and (image_url := normalize(child.attrs.get("src", ""), source_url, same_host=False)) in unavailable_images:
                alt = child.attrs.get("alt")
                if alt and unavailable_image_alt_omissions.get(image_url) != alt:
                    kept.append(alt)
                continue
            visit(child)
            kept.append(child)
        node.children = kept

        if node.tag in {"img", "source"}:
            if node.tag == "img" and "alt" not in node.attrs:
                # AFCMS requires an alt attribute. Preserve the absence of a
                # source description as an empty value; never invent wording.
                node.attrs["alt"] = ""
            for attr in ("src", "data-src", "data-original", "data-lazy-src"):
                raw = node.attrs.get(attr)
                if not raw:
                    continue
                absolute = normalize(raw, source_url, same_host=False)
                target = image_targets.get(absolute or "")
                if target:
                    node.attrs["src"] = jinja_token(token_map, f"{{{{ asset_url({jinja_string(target)}) }}}}")
                    for lazy_attr in ("data-src", "data-original", "data-lazy-src"):
                        node.attrs.pop(lazy_attr, None)
                    break
            for attr in ("srcset", "data-srcset"):
                value = node.attrs.get(attr)
                if not value:
                    continue
                rewritten = []
                for candidate in value.split(","):
                    parts = candidate.strip().split()
                    if not parts:
                        continue
                    absolute = normalize(parts[0], source_url, same_host=False)
                    target = image_targets.get(absolute or "")
                    if not target:
                        continue
                    expression = f"{{{{ asset_url({jinja_string(target)}) }}}}"
                    rewritten.append(" ".join([jinja_token(token_map, expression), *parts[1:]]))
                if rewritten:
                    node.attrs["srcset"] = ", ".join(rewritten)
                    node.attrs.pop("data-srcset", None)

        if node.tag == "a" and node.attrs.get("href"):
            raw = node.attrs["href"]
            image_url = normalize(raw, source_url, same_host=False)
            if image_url in unavailable_links:
                node.tag = "span"
                del node.attrs["href"]
            elif image_url in image_targets:
                node.attrs["href"] = jinja_token(
                    token_map,
                    f"{{{{ asset_url({jinja_string(image_targets[image_url])}) }}}}",
                )
            elif image_url in external_link_overrides:
                node.attrs["href"] = external_link_overrides[image_url]
            else:
                absolute_reference = normalize(raw, source_url, same_host=False)
                source_host = urlsplit(source_url).hostname
                same_source_host = bool(
                    absolute_reference
                    and urlsplit(absolute_reference).hostname == source_host
                )
                page_url = normalize(raw, source_url, same_host=True)
                if page_url:
                    path = urlsplit(page_url).path.lower().rstrip("/")
                    match = ARTICLE_PATH.search(urlsplit(page_url).path)
                    if page_id := page_ids_by_url.get(page_url):
                        fragment = unquote(urlsplit(raw).fragment)
                        anchor = f", anchor={jinja_string(fragment)}" if fragment else ""
                        node.attrs["href"] = jinja_token(token_map, f"{{{{ url_for({jinja_string(page_id)}{anchor}) }}}}")
                    elif match and match.group(1) in article_ids_by_source_id:
                        page_id = article_ids_by_source_id[match.group(1)]
                        node.attrs["href"] = jinja_token(token_map, f"{{{{ url_for({jinja_string(page_id)}) }}}}")
                    elif path in {"/novosti", "/index.php/novosti"}:
                        node.attrs["href"] = jinja_token(token_map, f"{{{{ url_for({jinja_string(news_id)}) }}}}")
                    else:
                        node.attrs["href"] = page_url
                        unresolved_links.append({"source_id": source_id, "source_url": source_url, "href": raw, "normalized_url": page_url})
                elif same_source_host and absolute_reference:
                    # Non-page targets such as PDFs are intentionally not
                    # downloaded; keep the original destination on the source.
                    node.attrs["href"] = absolute_reference
                    unresolved_links.append({"source_id": source_id, "source_url": source_url, "href": raw, "normalized_url": absolute_reference})

    visit(root)
    html = serialize(root)
    for token, expression in token_map.items():
        if token not in html:
            continue
        html = html.replace(token, expression)
    if "MIGRATION_AFCMS_TOKEN_" in html:
        raise ValueError(f"Unresolved Jinja token in source article {source_id}")
    html = clean_markup(html)
    # AFCMS 0.1.0 uses CommonMark: blank lines terminate raw-HTML blocks.
    # Drop only empty whitespace between adjacent tags so the semantic HTML
    # remains one raw block; textual content and preformatted nodes are intact.
    html = html.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"(?<=>)[ \t]*\n(?:[ \t]*\n)+(?=[ \t]*<)", "\n", html)


def order_from_archive_listing(snapshot: Path, articles: list[dict]) -> tuple[list[dict], list[str]]:
    by_source_id = {article["source_id"]: article for article in articles}
    pages = [
        json.loads(line)
        for line in (snapshot / "pages.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    listings = []
    for record in pages:
        parts = urlsplit(record.get("source_url", ""))
        if not parts.path.lower().endswith("/novosti"):
            continue
        query = parse_qs(parts.query)
        offset = int(query.get("start", query.get("limitstart", ["0"]))[0])
        listings.append((offset, record.get("source_url", ""), record))
    ordered_ids = []
    for _, _, listing in sorted(listings, key=lambda item: (item[0], item[1])):
        for link in listing.get("internal_links", []):
            match = ARTICLE_PATH.search(urlsplit(link.get("url", "")).path)
            source_id = match.group(1) if match else None
            if source_id in by_source_id and source_id not in ordered_ids:
                ordered_ids.append(source_id)
    missing = [article["source_id"] for article in articles if article["source_id"] not in ordered_ids]
    ordered = [by_source_id[source_id] for source_id in ordered_ids]
    ordered.extend(by_source_id[source_id] for source_id in missing)
    return ordered, missing


def read_media(snapshot: Path) -> dict[str, dict]:
    with (snapshot / "media.csv").open(encoding="utf-8", newline="") as stream:
        return {row["source_url"]: row for row in csv.DictReader(stream)}


def copy_preset(preset_root: Path, target_root: Path) -> list[str]:
    if (target_root / "content").exists() or (target_root / "site.yml").exists():
        raise RuntimeError("Refusing to overwrite an existing site.yml/content tree")
    skipped = {"AGENTS.md", ".gitignore"}
    files = sorted(path for path in preset_root.rglob("*") if path.is_file())
    conflicts = [path.relative_to(preset_root).as_posix() for path in files if path.relative_to(preset_root).as_posix() not in skipped and (target_root / path.relative_to(preset_root)).exists()]
    if conflicts:
        raise RuntimeError("Preset conflicts with existing repository files: " + ", ".join(conflicts))
    copied = []
    for source in files:
        relative = source.relative_to(preset_root).as_posix()
        if relative in skipped:
            continue
        destination = target_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        copied.append(relative)
    return copied


def materialize(snapshot: Path, site_root: Path) -> dict:
    articles, analysis = extract(snapshot)
    articles, listing_order_missing = order_from_archive_listing(snapshot, articles)
    media = read_media(snapshot)
    article_ids: dict[str, str] = {}
    for article in articles:
        article_ids[article["source_id"]] = f"article-{article['source_id']}"
    news_id = "news-index"

    # Discard only the untouched editorial demo content created in the temporary
    # preset root. The live repository content tree must not pre-exist.
    content_root = site_root / "content"
    if not content_root.is_dir():
        raise RuntimeError("The editorial preset was not copied into the target root")
    for child in content_root.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    (content_root / "articles" / "news").mkdir(parents=True)
    (content_root / "pages").mkdir(parents=True, exist_ok=True)
    (content_root / "snippets").mkdir(parents=True, exist_ok=True)
    # These two files are the editorial preset's sample article images, not
    # design assets. Remove them with the sample pages they accompanied.
    for sample_name in ("park.svg", "river.svg"):
        (site_root / "assets" / "images" / sample_name).unlink(missing_ok=True)

    data_root = site_root / "data"
    (data_root / "collections").mkdir(parents=True, exist_ok=True)
    for item in (data_root / "collections").iterdir():
        if item.is_file() and item.suffix.lower() in {".yml", ".yaml"}:
            item.unlink()
        elif item.is_dir():
            raise RuntimeError(f"Unexpected preset collection directory: {item}")
    (data_root / "categories.yml").write_text("- id: news\n  label: Новости\n", encoding="utf-8", newline="\n")
    (data_root / "navigation.yml").write_text(
        "- id: home\n  label: Главная\n- id: news-index\n  label: Новости\n",
        encoding="utf-8", newline="\n",
    )
    (data_root / "collections" / "news.yml").write_text(
        "paths: [articles/news]\norder: id\n", encoding="utf-8", newline="\n"
    )
    taxonomy = {
        "source": "https://csdbf16.ufacsdb.ru/",
        "status": "partial-observed-section; not a complete Joomla category export",
        "nodes": [{
            "id": None,
            "title": "Новости",
            "parent_id": None,
            "observed_from": ["article URL prefix /novosti/", "news archive pagination links", "site menu label"],
            "source_cms_category_id": None,
            "note": "The source category ID and any deeper category ancestry were not exposed in captured semantic HTML.",
        }],
    }
    (data_root / "source-taxonomy.json").write_text(json.dumps(taxonomy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # markdown-it's raw HTML option is required to preserve original semantic
    # tables, lists, links and in-article image placement verbatim.
    try:
        import yaml
    except ImportError as error:
        raise RuntimeError("PyYAML from the AFCMS 0.1.0 lock is required") from error
    source_config = yaml.safe_load((ROOT / "migration/config/source-sections.yml").read_text(encoding="utf-8"))
    unavailable_links = frozenset(source_config.get("unavailable_links", ()))
    config_path = site_root / "site.yml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config.setdefault("build", {})["markdown_html"] = True
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")
    validate_workflow = '''name: Проверка сайта\non: pull_request\n\npermissions:\n  contents: read\n\njobs:\n  check:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - uses: actions/setup-python@v5\n        with:\n          python-version: "3.12"\n      - name: Install the pinned AFCMS wheel\n        run: |\n          python - <<'PY'\n          from hashlib import sha256\n          from pathlib import Path\n          wheel = Path("migration/vendor/afcms-0.1.0-py3-none-any.whl")\n          expected = "53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22"\n          actual = sha256(wheel.read_bytes()).hexdigest()\n          if actual != expected:\n              raise SystemExit(f"AFCMS wheel SHA-256 mismatch: {actual}")\n          PY\n          python -m pip install --require-hashes -r requirements.lock\n          python -m pip install --no-deps migration/vendor/afcms-0.1.0-py3-none-any.whl\n      - run: afcms validate\n      - run: afcms check --as-of "2026-12-01T00:00:00Z"\n'''
    workflow_path = site_root / ".github" / "workflows" / "validate.yml"
    workflow_path.parent.mkdir(parents=True, exist_ok=True)
    workflow_path.write_text(validate_workflow, encoding="utf-8", newline="\n")

    pages_by_url = {json.loads(line)["source_url"]: json.loads(line) for line in (snapshot / "pages.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()}
    asset_root = site_root / "assets" / "images" / "articles" / "news"
    asset_root.mkdir(parents=True, exist_ok=True)
    inventory = []
    image_mapping = []
    link_audit = []
    news_links = []
    image_files = 0
    for article in articles:
        source_id = article["source_id"]
        candidate = pages_by_url.get(article["source_url"])
        if not candidate or not candidate.get("semantic_body_file"):
            raise RuntimeError(f"Missing saved semantic HTML for source article {source_id}")
        page = TreeParser()
        page.feed((snapshot / candidate["semantic_body_file"]).read_text(encoding="utf-8"))
        nodes = list(walk(page.root))
        containers = [node for node in nodes if node.tag == "div" and "item-page" in node.attrs.get("class", "").split()]
        if len(containers) != 1:
            raise RuntimeError(f"Expected exactly one .item-page for source article {source_id}; got {len(containers)}")
        source_images_without_alt = set()
        for node in walk(containers[0]):
            if node.tag == "img" and "alt" not in node.attrs:
                source_url = normalize(node.attrs.get("src", ""), article["source_url"], same_host=False)
                if source_url:
                    source_images_without_alt.add(source_url)
        urls = article["article_image_urls"]
        image_targets = {}
        for ordinal, image_url in enumerate(urls, start=1):
            media_row = media.get(image_url)
            if not media_row or media_row.get("status") != "downloaded" or not media_row.get("artifact_path"):
                raise RuntimeError(f"Article image was not downloaded: {image_url}")
            source_file = snapshot / media_row["artifact_path"]
            if not source_file.is_file():
                raise RuntimeError(f"Downloaded article image is missing: {source_file}")
            extension = Path(media_row["artifact_path"]).suffix.lower()
            if extension not in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".bmp", ".tif", ".tiff", ".svg"}:
                raise RuntimeError(f"Unexpected image extension for {image_url}: {extension}")
            local_name = f"article-{source_id}-{ordinal:02d}{extension}"
            local_path = asset_root / local_name
            shutil.copyfile(source_file, local_path)
            image_targets[image_url] = f"images/articles/news/{local_name}"
            image_files += 1
            image_mapping.append({
                "source_id": source_id,
                "article_title": article["title"],
                "article_url": article["source_url"],
                "source_image_url": image_url,
                "downloaded_snapshot_path": media_row["artifact_path"],
                "target_path": f"assets/{image_targets[image_url]}",
                "source_alt_status": "missing-in-source; emitted empty alt, wording not invented" if image_url in source_images_without_alt else "source alt preserved",
                "transfer_status": "copied-from-direct-source-url; checksum reconciliation deferred",
            })
        token_map: dict[str, str] = {}
        unresolved_for_article: list[dict] = []
        body = transform_article_html(
            containers[0],
            source_url=article["source_url"],
            source_id=source_id,
            image_targets=image_targets,
            article_ids_by_source_id=article_ids,
            news_id=news_id,
            token_map=token_map,
            unresolved_links=unresolved_for_article,
            unavailable_links=unavailable_links,
        )
        link_audit.extend(unresolved_for_article)
        page_id = article_ids[source_id]
        route = f"/articles/news/{source_id}/"
        title = article["title"]
        front_matter = "\n".join([
            "---",
            f"id: {page_id}",
            f"title: {yaml_string(title)}",
            "status: published",
            f"route: {route}",
            "tags:",
            "  - Новости",
            "metadata:",
            f"  source_id: {yaml_string(source_id)}",
            f"  source_url: {yaml_string(article['source_url'])}",
            "  source_category_ids: []",
            "  source_category_path:",
            "    - Новости",
            "  source_category_status: unresolved-source-cms-id",
            "---",
            "",
            body,
            "",
        ])
        target = content_root / "articles" / "news" / f"{source_id}.md.j2"
        target.write_text(front_matter, encoding="utf-8", newline="\n")
        inventory.append({
            "source_listing_order": len(inventory) + 1,
            "source_url": article["source_url"],
            "canonical_url": article["canonical_url"],
            "source_id": source_id,
            "title": title,
            "date": None,
            "category_ids": [],
            "category_path": ["Новости"],
            "category_status": "section-level candidate; source CMS category ID unresolved",
            "body_selector": ".item-page (Joomla semantic HTML)",
            "image_urls": urls,
            "target_id": page_id,
            "target_route": route,
            "http_status": article["http_status"],
            "extraction_status": article["extraction_status"],
            "migration_status": "materialized; candidate coverage only",
        })

    (content_root / "pages" / "home.md").write_text(
        "---\nid: home\ntitle: ЦСДБ, филиал №16\nstatus: published\nroute: /\n---\n\n[Новости библиотеки](/news/)\n",
        encoding="utf-8", newline="\n",
    )
    news_page = [
        "---", "id: news-index", "title: Новости", "status: published", "route: /news/", "---", "",
        "## Новости библиотеки", "",
    ]
    for article in articles:
        target_route = f"/articles/news/{article['source_id']}/"
        news_page.append(f"- [{markdown_escape(article['title'])}]({target_route})")
    news_page.append("")
    (content_root / "pages" / "news.md").write_text("\n".join(news_page), encoding="utf-8", newline="\n")

    migration_root = site_root / "migration"
    migration_root.mkdir(parents=True, exist_ok=True)
    (migration_root / "source-inventory.json").write_text(json.dumps({
        "source": "https://csdbf16.ufacsdb.ru/",
        "inventory_status": "partial-current-crawl; not a complete historical export",
        "snapshot_pages": analysis["snapshot_pages"],
        "candidate_article_count": len(inventory),
        "articles": inventory,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with (migration_root / "url-map.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["source_id", "title", "source_url", "target_id", "target_route", "status"], lineterminator="\n")
        writer.writeheader()
        writer.writerows({"source_id": x["source_id"], "title": x["title"], "source_url": x["source_url"], "target_id": x["target_id"], "target_route": x["target_route"], "status": x["migration_status"]} for x in inventory)
    with (migration_root / "source-image-map.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["source_id", "article_title", "article_url", "source_image_url", "downloaded_snapshot_path", "target_path", "source_alt_status", "transfer_status"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(image_mapping)
    with (migration_root / "link-audit.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = ["source_id", "source_url", "href", "normalized_url"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(link_audit)
    migration_report = {
        "materialized_articles": len(inventory),
        "listing_page_count": len({
            record.get("source_url")
            for record in pages_by_url.values()
            if urlsplit(record.get("source_url", "")).path.lower().endswith("/novosti")
        }),
        "article_ids_absent_from_listing_sequence": listing_order_missing,
        "article_images_copied": image_files,
        "source_images_without_alt": sum(row["source_alt_status"].startswith("missing-in-source") for row in image_mapping),
        "unresolved_same_host_body_links": len(link_audit),
        "source_numeric_id_gaps": analysis["numeric_id_gaps_within_observed_range"],
        "coverage_note": "Only currently crawled /novosti/<id>- article pages were materialized. Missing numeric IDs and other site pages are not presumed to be articles.",
        "checksum_reconciliation": "deferred to the next image-audit agent as requested; no comparison with migration/images/ was made",
        "source_text_policy": "raw semantic article HTML retained; only first h2 title, #jb-sn injected blocks, and .pagenav controls were removed from article body",
        "source_date_policy": "no source publication dates were present in the captured page metadata; front matter date is omitted",
        "source_category_policy": "section-level News association only; no source category IDs were invented",
    }
    (migration_root / "materialization-report.json").write_text(json.dumps(migration_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return migration_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default="migration/.cache/source-snapshot")
    parser.add_argument("--root", default=".")
    parser.add_argument("--preset-root", required=True, help="Root initialized by afcms init-site 0.1.0")
    args = parser.parse_args()
    snapshot = (ROOT / args.snapshot).resolve()
    site_root = (ROOT / args.root).resolve()
    preset_root = (ROOT / args.preset_root).resolve()
    copied = copy_preset(preset_root, site_root)
    print(json.dumps({"preset_files_copied": len(copied)}, ensure_ascii=False))
    print(json.dumps(materialize(snapshot, site_root), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
