#!/usr/bin/env python3
"""Extend the published news migration using semantic Joomla pages in a snapshot."""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from PIL import Image

from analyze_source_snapshot import collect_article_text
from materialize_snapshot import ROOT, excluded, markdown_escape, read_media, transform_article_html
from snapshot_source import Node, TreeParser, normalize, text_of, walk

LISTING_CLASSES = {"blog", "category-list", "blog-featured"}


def source_path(url: str) -> str:
    path = unquote(urlsplit(url).path).rstrip("/")
    if path == "/index.php" or path.startswith("/index.php/"):
        path = path.removeprefix("/index.php")
    return path or "/"


def has_class(node: Node, name: str) -> bool:
    return name in node.attrs.get("class", "").split()


def source_menu(menu: Node, base: str, ids: dict, ancestors: tuple[str, ...] = ()) -> list[dict]:
    entries = []
    for item in menu.children:
        if not isinstance(item, Node) or item.tag != "li":
            continue
        link = next(node for node in item.children if isinstance(node, Node) and node.tag == "a")
        url = normalize(link.attrs["href"], base, same_host=False)
        if not url:
            raise ValueError(f"Invalid menu link: {link.attrs['href']}")
        label = text_of(link)
        menu_id = re.search(r"\bitem-(\d+)\b", item.attrs.get("class", ""))
        entry = {"label": label, "source_url": url, "source_menu_item_id": menu_id[1] if menu_id else None}
        if normalize(url, base, same_host=True):
            target_id = ids[source_path(url)]
            parts = ancestors + (target_id,)
            route = "/" + "/".join(parts) + "/"
            if target_id == "home":
                route = "/"
            elif target_id == "news-index":
                route = "/news/"
            entry.update(id=target_id, route=route)
            submenu = next((node for node in item.children if isinstance(node, Node) and node.tag == "ul"), None)
            if submenu:
                entry["children"] = source_menu(submenu, base, ids, parts)
        entries.append(entry)
    return entries


def all_entries(entries: list[dict]):
    for entry in entries:
        yield entry
        yield from all_entries(entry.get("children", []))


def body_nodes(node: Node):
    if excluded(node):
        return
    yield node
    for child in node.children:
        if isinstance(child, Node):
            yield from body_nodes(child)


def article_entries(pages: dict, menu_by_path: dict, known_news: dict) -> list[dict]:
    groups = defaultdict(list)
    for url, (record, body) in pages.items():
        if source_path(url) == "/" or url in known_news:
            continue
        items = [node for node in walk(body) if has_class(node, "item-page")]
        if not items:
            continue
        if len(items) != 1:
            raise ValueError(f"Expected one Joomla item-page at {url}, found {len(items)}")
        menu_entry = menu_by_path.get(source_path(url))
        match = re.match(r"(\d+)-", source_path(url).rsplit("/", 1)[-1])
        source_id = match[1] if match else None
        if not source_id and not menu_entry:
            raise ValueError(f"Unclassified short article URL: {url}")
        heading = next(node for node in body_nodes(items[0]) if node.tag in {"h1", "h2"} and text_of(node))
        _, images = collect_article_text(items[0], url)
        groups[source_id or menu_entry["id"]].append({
            "record": record, "body": items[0], "heading": heading, "images": images,
            "menu": menu_entry, "source_id": source_id,
        })
    result = []
    for records in groups.values():
        first = records[0]
        source_id = first["source_id"]
        section_paths = []
        signatures = set()
        for item in records:
            url = item["record"]["source_url"]
            path = source_path(url)
            matching = [entry for name, entry in menu_by_path.items() if name != "/" and (path == name or path.startswith(name + "/"))]
            if not matching:
                raise ValueError(f"Article outside inventoried sections: {url}")
            section_paths.append(matching)
            # The title link and Joomla pagination vary between aliases.
            heading_nodes = {id(node) for node in walk(item["heading"])} | {id(item["heading"])}
            content_nodes = [
                node for node in body_nodes(item["body"])
                if id(node) not in heading_nodes
            ][1:]
            links = [
                normalize(node.attrs.get("href", ""), url, same_host=False) or node.attrs.get("href")
                for node in content_nodes if node.tag == "a"
            ]
            signatures.add((text_of(item["heading"]), tuple(item["images"]),
                            tuple((node.tag, text_of(node)) for node in content_nodes), tuple(links)))
        if len(signatures) != 1:
            raise ValueError(f"Conflicting Joomla article aliases: {[item['record']['source_url'] for item in records]}")
        common = [entry for entry in section_paths[0] if all(entry in path for path in section_paths)]
        entry = first["menu"] or common[-1]
        if first["menu"]:
            target_id, route = entry["id"], entry["route"]
            relative = f"pages/{target_id}.md.j2"
        else:
            target_id = f"article-{source_id}"
            slug = entry["route"].strip("/")
            route = f"/articles/{slug}/{source_id}/"
            relative = f"articles/{slug}/{source_id}.md.j2"
        result.append({
            **first, "id": target_id, "route": route, "file": relative, "section": entry,
            "title": text_of(first["heading"]),
            "source_urls": [item["record"]["source_url"] for item in records],
            "category_path": [item["label"] for item in common],
            "category_paths": [[item["label"] for item in path] for path in section_paths],
        })
    return result


def csv_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, fields, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, value) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def write_yaml(path: Path, value) -> None:
    write_text(path, yaml.safe_dump(value, allow_unicode=True, sort_keys=False))


def write_page(root: Path, relative: str, front: dict, body: str) -> None:
    yaml_text = yaml.safe_dump(front, allow_unicode=True, sort_keys=False)
    body = "\n".join(line.rstrip() for line in body.splitlines()).rstrip()
    write_text(root / "content" / relative, f"---\n{yaml_text}---\n\n{body}\n")


def menu_lines(entries: list[dict], indent: str = "") -> list[str]:
    lines = []
    for entry in entries:
        href = entry.get("route") or entry["source_url"]
        lines.append(f"{indent}- [{markdown_escape(entry['label'])}](<{href}>)")
        lines.extend(menu_lines(entry.get("children", []), indent + "  "))
    return lines


def materialize_images(article: dict, snapshot: Path, root: Path, media: dict, provided: dict, unavailable: dict) -> tuple[dict, list[dict], list[dict]]:
    targets, rows, exceptions = {}, [], []
    source_url = article["source_urls"][0]
    source_id = article["source_id"] or article["id"]
    source_alts = {
        normalize(node.attrs.get("src", ""), source_url, same_host=False): node.attrs.get("alt")
        for node in body_nodes(article["body"]) if node.tag == "img"
    }
    for ordinal, url in enumerate(article["images"], start=1):
        details = media.get(url, {})
        if details.get("status") != "downloaded":
            if url not in unavailable or details.get("http_status") != "404":
                raise ValueError(f"Missing verified media {url} for {source_url}")
            exceptions.append({"source_url": source_url, "image_url": url, "reason": unavailable[url]})
            continue
        recorded = snapshot / details["artifact_path"]
        data = recorded.read_bytes()
        digest = sha256(data).hexdigest()
        if digest != details["sha256"]:
            raise ValueError(f"Snapshot checksum mismatch: {recorded}")
        candidates = provided.get(digest, [])
        with Image.open(recorded) as image:
            image.load()
            if image.format != details["format"]:
                raise ValueError(f"Snapshot format mismatch: {recorded}")
        section_slug = article["section"]["route"].strip("/")
        filename = f"{article['id']}-{ordinal:02d}{recorded.suffix.lower()}"
        target = f"images/articles/{section_slug}/{filename}"
        asset = root / "assets" / target
        asset.parent.mkdir(parents=True, exist_ok=True)
        if len(candidates) == 1:
            data = candidates[0].read_bytes()
            transfer = f"matched provided SHA-256: {candidates[0].relative_to(root / 'migration/images')}"
        else:
            transfer = "copied from original URL snapshot; SHA-256 verified"
        asset.write_bytes(data)
        targets[url] = target
        rows.append({
            "source_id": source_id, "article_title": article["title"], "article_url": source_url,
            "source_image_url": url, "downloaded_snapshot_path": details["artifact_path"],
            "target_path": f"assets/{target}", "source_alt_status": (
                "source alt preserved" if source_alts.get(url) is not None
                else "missing in source; emitted empty alt"
            ), "transfer_status": transfer,
        })
    return targets, rows, exceptions


def sync(snapshot: Path, root: Path) -> dict:
    migration = root / "migration"
    config = yaml.safe_load((migration / "config/source-sections.yml").read_text(encoding="utf-8"))
    records = [json.loads(line) for line in (snapshot / "pages.jsonl").read_text(encoding="utf-8").splitlines()]
    base = json.loads((snapshot / "summary.json").read_text(encoding="utf-8"))["source"]
    pages = {}
    for record in records:
        if record.get("http_status") != 200 or not record.get("semantic_body_file"):
            continue
        parser = TreeParser()
        parser.feed((snapshot / record["semantic_body_file"]).read_text(encoding="utf-8"))
        pages[record["source_url"]] = record, parser.root

    menu_container = next(node for node in walk(pages[base][1]) if node.tag == "ul" and has_class(node, "mnu_mainmenu"))
    menu = source_menu(menu_container, base, config["menu_ids"])
    local_menu = {source_path(entry["source_url"]): entry for entry in all_entries(menu) if "id" in entry}
    if set(local_menu) != set(config["menu_ids"]):
        raise ValueError("Menu paths differ from the configured source inventory")

    inventory = json.loads((migration / "source-inventory.json").read_text(encoding="utf-8"))
    news_inventory = [row for row in inventory["articles"] if row["target_route"].startswith("/articles/news/")]
    news_rows = [row for row in csv_rows(migration / "url-map.csv") if row["target_route"].startswith("/articles/news/")]
    known_news = {row["source_url"]: row["target_id"] for row in news_rows}
    if not known_news or set(known_news) - pages.keys():
        raise ValueError("Snapshot must cover the already published news")
    articles = article_entries(pages, local_menu, known_news)

    article_by_url = {url: article for article in articles for url in article["source_urls"]}
    page_ids_by_url = {
        **known_news, **{url: article["id"] for url, article in article_by_url.items()},
        **{entry["source_url"]: entry["id"] for entry in local_menu.values()},
    }
    mapping = list(news_rows)
    for url, (record, body) in pages.items():
        if url in known_news:
            continue
        path = source_path(url)
        article = article_by_url.get(url)
        entry = local_menu.get(path)
        if path in {"/", "/novosti"}:
            page_ids_by_url[url] = entry["id"]
        if article:
            status = "materialized" if url == article["source_urls"][0] else "alias"
            target_id, route, source_id = article["id"], article["route"], article["source_id"]
        elif entry:
            if path not in {"/", "/novosti"} and not any(LISTING_CLASSES.intersection(node.attrs.get("class", "").split()) for node in walk(body)):
                raise ValueError(f"Menu page has no observed article or listing: {url}")
            status = "merged-index" if url != entry["source_url"] else "materialized"
            target_id, route, source_id = entry["id"], entry["route"], None
        else:
            raise ValueError(f"Unclassified public HTML: {url}")
        mapping.append({
            "source_id": source_id, "title": record["title"], "source_url": url,
            "target_id": target_id, "target_route": route, "status": status,
        })

    old_images = [row for row in csv_rows(migration / "source-image-map.csv") if row["target_path"].startswith("assets/images/articles/news/")]
    link_audit = [row for row in csv_rows(migration / "link-audit.csv") if row["source_url"] in known_news]
    media = read_media(snapshot)
    provided = defaultdict(list)
    for path in sorted((migration / "images").rglob("*")):
        if path.is_file():
            provided[sha256(path.read_bytes()).hexdigest()].append(path)
    image_rows, exceptions, new_inventory = [], [], []
    for article in articles:
        targets, rows, missing = materialize_images(article, snapshot, root, media, provided, config["unavailable_images"])
        image_rows.extend(rows)
        exceptions.extend(missing)
        url = article["source_urls"][0]
        source_id = article["source_id"]
        category_ids = list(dict.fromkeys(
            match[1] for alias in article["source_urls"]
            if (match := re.search(r"/(\d+)-uncategorised/", source_path(alias)))
        ))
        metadata = {
            "source_url": url, "source_category_ids": category_ids,
            "source_category_path": article["category_path"],
        }
        if source_id:
            metadata["source_id"] = source_id
        if len(article["source_urls"]) > 1:
            metadata["source_aliases"] = article["source_urls"][1:]
            metadata["source_category_paths"] = article["category_paths"]
        body = transform_article_html(
            article["body"], source_url=url, source_id=source_id or article["id"],
            image_targets=targets, article_ids_by_source_id={}, news_id="news-index",
            token_map={}, unresolved_links=link_audit, page_ids_by_url=page_ids_by_url,
            unavailable_images=frozenset(item["image_url"] for item in missing),
            unavailable_image_alt_omissions=config.get("unavailable_image_alt_omissions"),
            title_tag=article["heading"].tag,
            external_link_overrides=config["external_link_overrides"],
            unavailable_links=frozenset(config.get("unavailable_links", ())),
        )
        if article["id"] == "contacts":
            fallback = config["contact_email"]["archived_fallback"]
            if body.count(fallback) != 1:
                raise ValueError("Contacts email placeholder changed; confirm the published address")
            address = escape(config["contact_email"]["address"])
            body = body.replace(fallback, f'<a href="mailto:{address}">{address}</a>')
        path = root / "content" / article["file"]
        maintained = article["id"] in {"contacts", "hours"} and path.is_file()
        if not maintained:
            write_page(root, article["file"], {
                "id": article["id"], "title": article["title"], "status": "published",
                "route": article["route"], "metadata": metadata,
            }, body)
        new_inventory.append({
            "source_url": url, "canonical_url": article["record"]["canonical_url"],
            "source_aliases": article["source_urls"][1:], "source_id": source_id,
            "title": article["title"], "date": None, "category_ids": category_ids,
            "category_path": article["category_path"], "category_paths": article["category_paths"],
            "body_selector": ".item-page", "image_urls": article["images"],
            "target_id": article["id"], "target_route": article["route"],
            "http_status": 200, "migration_status": "materialized",
        })

    for entry in local_menu.values():
        if entry["id"] in {"home", "news-index"} or entry["source_url"] in article_by_url:
            continue
        _, page = pages[entry["source_url"]]
        listing = next(node for node in walk(page) if LISTING_CLASSES.intersection(node.attrs.get("class", "").split()))
        linked_articles = {}
        for link in walk(listing):
            if link.tag == "a" and (article := article_by_url.get(normalize(link.attrs.get("href", ""), entry["source_url"]))):
                linked_articles[article["id"]] = article
        for article in articles:
            if article["section"] == entry and article["file"].startswith("articles/"):
                linked_articles.setdefault(article["id"], article)
        links = menu_lines(entry.get("children", []))
        links.extend(menu_lines([{"label": article["title"], "route": article["route"]} for article in linked_articles.values()]))
        write_page(root, f"pages/{entry['id']}.md", {
            "id": entry["id"], "title": entry["label"], "status": "published", "route": entry["route"],
            "metadata": {"source_url": entry["source_url"]},
        }, "\n".join(links))

    home_path = root / "content/pages/home.md"
    _, front, _ = home_path.read_text(encoding="utf-8").split("---", 2)
    write_page(root, "pages/home.md", yaml.safe_load(front), "\n".join(menu_lines(menu)))
    write_yaml(root / "data/navigation.yml", [{"id": entry["id"], "label": entry["label"]} for entry in menu if "id" in entry])
    category_ids = {"work", "shaksha-leisure", "decree", "model-library", "pavlov-spring", "for-colleagues"}
    write_yaml(root / "data/categories.yml", [
        {"id": "news", "label": local_menu["/novosti"]["label"]},
        *({"id": entry["id"], "label": entry["label"]} for entry in all_entries(menu) if entry.get("id") in category_ids),
    ])
    taxonomy = {"source": base, "menu": menu}
    write_yaml(root / "data/source-taxonomy.yml", taxonomy)
    write_json(migration / "source-taxonomy.json", taxonomy)
    for root_section in ("work", "pavlov-spring", "for-colleagues"):
        write_yaml(root / f"data/collections/{root_section}.yml", {"paths": [f"articles/{root_section}"], "order": "id"})

    inventory["articles"] = news_inventory + new_inventory
    inventory["snapshot_pages"] = len(records)
    inventory["candidate_article_count"] = len(inventory["articles"])
    inventory["inventory_status"] = "verified against publicly linked pages in this snapshot"
    write_json(migration / "source-inventory.json", inventory)
    fields = ["source_id", "title", "source_url", "canonical_url", "source_aliases", "category_path", "target_id", "target_route", "http_status", "migration_status"]
    write_csv(migration / "source-inventory.csv", fields, [
        {key: " | ".join(row[key]) if isinstance(row.get(key), list) else row.get(key) for key in fields}
        for row in inventory["articles"]
    ])
    write_csv(migration / "url-map.csv", list(news_rows[0]), mapping)
    write_csv(migration / "source-image-map.csv", list(old_images[0]), old_images + image_rows)
    write_csv(migration / "link-audit.csv", ["source_id", "source_url", "href", "normalized_url"], link_audit)
    unreachable = [
        {"source_url": row["source_url"], "http_status": row.get("http_status"), "status": row.get("extraction_status")}
        for row in records if row["source_url"] not in pages
    ]
    report = {
        "snapshot_pages": len(records), "mapped_source_pages": len(mapping),
        "unique_materials": len(inventory["articles"]), "new_materials": len(articles),
        "new_section_indexes": sum(entry["id"] not in {"home", "news-index"} and entry["source_url"] not in article_by_url for entry in local_menu.values()),
        "copied_article_images": len(old_images) + len(image_rows), "new_article_images": len(image_rows),
        "missing_images": exceptions, "unreachable_source_pages": unreachable,
    }
    write_json(migration / "reports/section-migration.json", report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(sync(args.snapshot.resolve(), args.root.resolve()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
