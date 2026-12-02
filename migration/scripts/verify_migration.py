#!/usr/bin/env python3
"""Compare the materialized site with the archived source DOM and media hashes."""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

import html5lib
import yaml
from afcms.config import load_config
from afcms.content import discover_pages
from PIL import Image

from snapshot_source import ROOT, normalize

CONTENT_TAGS = {
    "a", "p", "ol", "ul", "li", "table", "thead", "tbody", "tr", "th", "td",
    "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "img", "figure", "figcaption",
}
PLACEHOLDER_TAGS = {"p", "div", "span", "br", "b", "i", "strong", "em", "s", "u", "small", "mark", "sub", "sup"}
DECORATIVE_ATTRIBUTES = {"style", "class", "align"}


def parse(markup):
    if isinstance(markup, bytes):
        markup = markup.decode("utf-8")
    return html5lib.HTMLParser(namespaceHTMLElements=False).parse(markup)


def classes(node):
    return set(node.get("class", "").split())


def text(node):
    return re.sub(r"\s+", " ", "".join(node.itertext())).strip()


def semantic_tags(body):
    for node in body.iter():
        if node.tag not in CONTENT_TAGS:
            continue
        if node.tag == "p" and not text(node) and all(
            child.tag in PLACEHOLDER_TAGS and child.attrib.keys() <= DECORATIVE_ATTRIBUTES
            for child in node.iter()
        ):
            continue
        yield node.tag


def verify_article_structure(original, content, url):
    original_tags = list(semantic_tags(original))
    built_tags = list(semantic_tags(content))
    if next(original.iter("br"), None) is not None:
        # Source line breaks may become paragraph boundaries during cleanup.
        original_tags = [tag for tag in original_tags if tag != "p"]
        built_tags = [tag for tag in built_tags if tag != "p"]
        source_paragraphs = " ".join(filter(None, (text(p) for p in original.iter("p"))))
        built_paragraphs = " ".join(filter(None, (text(p) for p in content.iter("p"))))
        if source_paragraphs != built_paragraphs:
            raise ValueError(f"Paragraph text differs at {url}")
    if original_tags != built_tags:
        raise ValueError(f"Semantic HTML sequence differs at {url}")


def remove(parent, position, replacement=""):
    node = list(parent)[position]
    remainder = replacement + (node.tail or "")
    if position:
        previous = list(parent)[position - 1]
        previous.tail = (previous.tail or "") + remainder
    else:
        parent.text = (parent.text or "") + remainder
    parent.remove(node)


def cleaned_body(body, url, unavailable, headings, unavailable_links=(), *,
                 omit_article_info=False, unavailable_image_alt_omissions=None):
    heading = next((node for node in body.iter() if node.tag in headings and text(node)), None)
    if heading is None:
        raise ValueError(f"Missing article heading at {url}")
    unavailable_image_alt_omissions = unavailable_image_alt_omissions or {}
    for parent in list(body.iter()):
        for position, child in reversed(list(enumerate(parent))):
            if child is heading or child.get("id") == "jb-sn" or "pagenav" in classes(child):
                remove(parent, position)
            elif omit_article_info and 'article-info' in classes(child):
                remove(parent, position)
            elif child.tag == "img" and (image_url := normalize(child.get("src", ""), url, same_host=False)) in unavailable:
                alt = child.get("alt", "")
                remove(parent, position, "" if unavailable_image_alt_omissions.get(image_url) == alt else alt)
            elif child.tag == "a" and normalize(child.get("href", ""), url, same_host=False) in unavailable_links:
                child.tag = "span"
                child.attrib.pop("href")
    return text(heading)


def remove_escaped_editor_tags(body):
    prefix = re.compile(r'^\s*(?:<div style="text-align: center;">)+<img [^>]+>(?:</div>)+<p>')
    for paragraph in body.iter('p'):
        cleaned, count = prefix.subn('', paragraph.text or '')
        if count:
            paragraph.text = cleaned
            for node in paragraph:
                if node.tail:
                    node.tail = node.tail.replace('<br>', ' ').rstrip().removesuffix('</p>')


def menu_links(menu, resolve):
    entries = []
    for li in menu.findall("li"):
        link = li.find("a")
        branch = li.find("ul")
        entries.append((text(link), resolve(link.get("href")), menu_links(branch, resolve) if branch is not None else []))
    return entries


def without_moved_links(entries, moved_urls):
    return [
        (label, href, without_moved_links(children, moved_urls))
        for label, href, children in entries if href not in moved_urls
    ]


def check_publication_time(node, date):
    return node is not None and node.get('datetime') == date.isoformat() and text(node) == date.strftime('%d.%m.%Y')


def verify_news_cards(document, expected):
    cards = document.findall('.//a[@data-news-card]')
    if [card.get('href') for card in cards] != list(expected):
        raise ValueError('News cards differ from the publication order in the RSS inventory')
    for card in cards:
        if not check_publication_time(card.find('.//time'), expected[card.get('href')]):
            raise ValueError(f"Missing or incorrect publication date on news card {card.get('href')}")


def verify_email_reveal(document, address):
    meta = document.find('.//meta[@name="official-email"]')
    button = document.find('.//button[@data-email]')
    exposed = address in text(document) or any(address in value for node in document.iter() for value in node.attrib.values())
    if meta is None or meta.get('content', '')[::-1] != address or button is None or exposed:
        raise ValueError('The email reveal control contains a missing or exposed contact address')


def new_publications(root, published, expected, source_home):
    extra = published.keys() - expected
    if not extra:
        return []
    pages = discover_pages(root, load_config(root))
    new_pages = [pages[page_id] for page_id in sorted(extra)]
    source_host = urlsplit(source_home).hostname
    for page in new_pages:
        if urlsplit(page.metadata.get("source_url") or "").hostname == source_host:
            raise ValueError(f"Migrated page is missing from the URL map: {page.id}")
    news = [page for page in new_pages if page.route.startswith("/articles/news/") and page.visibility == "public"]
    for page in news:
        if not page.date:
            raise ValueError(f"New article is missing a publication date: {page.id}")
    return news


def verify_site_details(home, contacts, hours, hours_url, library, seasons):
    for page in (home, contacts):
        verify_email_reveal(page, library["email"])
        details = page.find(".//dl[@class='contact-details']")
        if details is None or f"{library['address']}, {library['postal_code']}" not in text(details):
            raise ValueError("Missing current library address")
        phone = details.find(f".//a[@href='tel:{library['tel']}']")
        if phone is None or text(phone) != library["phone"]:
            raise ValueError("Missing current library phone")
    if contacts.find(f".//main//a[@href='{hours_url}']") is None:
        raise ValueError("Contacts must link to the current library hours")
    for name, season in seasons.items():
        expected = [season["dates"]]
        expected += [
            f"{shift['label']}: {shift['hours'][0]:02d}:00–{shift['hours'][1]:02d}:00"
            for shift in season["shifts"]
        ]
        expected.append(f"Выходные: {season['closed']}")
        if "cleaning_note" in season:
            expected.append(season["cleaning_note"])
        for page in (home, hours):
            items = page.findall(f".//main//ul[@data-schedule='{name}']/li")
            if [text(item).removeprefix("🧽 ") for item in items] != expected:
                raise ValueError(f"Missing current library hours for {name}")


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(root: Path, archive: ZipFile, output: Path, source_override: Path | None) -> dict:
    migration = root / "migration"
    read_source = (lambda name: (source_override / name).read_bytes()) if source_override else archive.read
    records = [json.loads(line) for line in read_source("pages.jsonl").splitlines()]
    source_home = json.loads(read_source("summary.json"))["source"]
    source_docs = {
        row["source_url"]: parse(read_source(row["semantic_body_file"]))
        for row in records if row.get("http_status") == 200 and row.get("semantic_body_file")
    }
    rows = csv_rows(migration / "url-map.csv")
    mapping = {row["source_url"]: row for row in rows}
    if len(rows) != len(mapping) or source_docs.keys() != mapping.keys():
        missing = sorted(source_docs.keys() - mapping.keys())
        extra = sorted(mapping.keys() - source_docs.keys())
        raise ValueError(f"Incomplete source URL coverage or duplicate rows. Missing {missing}, unexpected {extra}")

    config = yaml.safe_load((migration / "config/source-sections.yml").read_text(encoding="utf-8"))
    site_only_pages = config.get("site_only_pages", {})
    manifest = json.loads((output / "_afcms/manifest.json").read_text(encoding="utf-8"))
    expected_ids = {row["target_id"] for row in rows} | site_only_pages.keys()
    published_pages = manifest["pages"]
    missing_ids = sorted(expected_ids - published_pages.keys())
    if missing_ids:
        raise ValueError(f"Published pages are missing from the build: {missing_ids}")
    new_news = new_publications(root, published_pages, expected_ids, source_home)

    site = yaml.safe_load((root / "site.yml").read_text(encoding="utf-8"))["site"]
    prefix = urlsplit(site["base_url"]).path.rstrip("/")
    for page_id, route in site_only_pages.items():
        if published_pages[page_id]["url"] != prefix + route:
            raise ValueError(f"Route mismatch for site page {page_id}: {route}")
    targets = {}
    for row in rows:
        page_id, route = row["target_id"], row["target_route"]
        if published_pages[page_id]["url"] != prefix + route:
            raise ValueError(f"Route mismatch for {row['source_url']}: {page_id}, {route}")
        if page_id not in targets:
            page_file = output / route.strip("/") / "index.html"
            targets[page_id] = page_file

    image_rows = csv_rows(migration / "source-image-map.csv")
    media = {row["source_url"]: row for row in csv.DictReader(io.StringIO(archive.read("media.csv").decode("utf-8")))}
    image_map = defaultdict(dict)
    for row in image_rows:
        url = row["source_image_url"]
        page_id = mapping[row["article_url"]]["target_id"]
        image_map[page_id][url] = row["target_path"]
        asset = root / row["target_path"]
        if sha256(asset.read_bytes()).hexdigest() != media[url]["sha256"]:
            raise ValueError(f"Asset differs from source media: {asset}")
        with Image.open(asset) as image:
            image.load()
            if image.format != media[url]["format"]:
                raise ValueError(f"Invalid image format: {asset}")
    if sum(map(len, image_map.values())) != len(image_rows):
        raise ValueError("Duplicate source image mapping for a material")

    unavailable = config["unavailable_images"]
    for url in unavailable:
        if media.get(url, {}).get("http_status") != "404":
            raise ValueError(f"Review obsolete image exception: {url}")
    def target_href(raw, source_url):
        absolute = normalize(raw, source_url, same_host=False)
        row = mapping.get(absolute)
        if row:
            fragment = urlsplit(raw).fragment
            return prefix + row["target_route"] + ("#" + fragment if fragment else "")
        return config["external_link_overrides"].get(absolute, absolute or raw)

    home = parse(targets['home'].read_bytes())
    library = yaml.safe_load((root / "data/library.yml").read_text(encoding="utf-8"))
    seasons = yaml.safe_load((root / "data/hours.yml").read_text(encoding="utf-8"))
    verify_site_details(home, parse(targets["contacts"].read_bytes()), parse(targets["hours"].read_bytes()),
                        published_pages["hours"]["url"], library, seasons)
    rendered_menu = home.find('.//details[@id="site-directory"]/nav/ul')
    original_menu = next(node for node in source_docs[source_home].iter("ul") if "mnu_mainmenu" in classes(node))
    spring_index = published_pages['pavlov-spring']['url']
    spring_article = published_pages['article-32']['url']

    def home_menu_href(url):
        target = target_href(url, source_home)
        return spring_article if target == spring_index else target

    source_menu = menu_links(original_menu, home_menu_href)
    information = {target_href(url, source_home) for url in (
        'https://csdb.ufanet.ru/content/category/42/99/399/',
        'http://csdb.ufanet.ru/content/view/11069/394/',
    )}
    colleagues = published_pages['for-colleagues']['url']
    moved_urls = information | {colleagues, published_pages['decree']['url']}
    expected_menu = without_moved_links(source_menu, moved_urls)
    if rendered_menu is None or expected_menu != menu_links(rendered_menu, lambda url: url):
        raise ValueError("Published main menu differs from the source hierarchy or destinations")
    navigation = home.findall('.//header//nav')
    if len(navigation) != 2:
        raise ValueError('Missing desktop or mobile navigation')
    for nav in navigation:
        secondary = nav.find('div[@class="menu-secondary"]')
        if secondary is None or {a.get('href') for a in secondary.findall('a')} != information:
            raise ValueError('Missing information links in the main navigation')
        if colleagues in {a.get('href') for a in nav.iter('a')}:
            raise ValueError('The colleagues link belongs in the path card')
        if nav.find(f'.//a[@href="{spring_article}"]') is None:
            raise ValueError('Pavlov Spring navigation must open the article directly')
    cards = home.find('.//div[@class="card-grid path-grid"]')
    if cards is None or colleagues not in {a.get('href') for a in cards.iter('a')}:
        raise ValueError('Missing the colleagues path card')
    model_library = parse(targets['model-library'].read_bytes()).find('.//main//article')
    decree = published_pages['article-31']['url']
    if model_library is None or decree not in {a.get('href') for a in model_library.iter('a')}:
        raise ValueError('The model library section must link directly to the decree material')

    publications = {}
    news_routes = {row['target_id']: prefix + row['target_route'] for row in rows if row['target_route'].startswith('/articles/news/')}
    for entry in csv_rows(migration / 'reports/news-publication-dates.csv'):
        page_id = entry['target_id']
        date = datetime.fromisoformat(entry['published_at'])
        source = mapping.get(entry['source_url'])
        if page_id in publications or not source or source['target_id'] != page_id or date != parsedate_to_datetime(entry['rss_pub_date']):
            raise ValueError(f'Invalid source record for the publication date of {page_id}')
        publications[page_id] = date
    if publications.keys() != news_routes.keys():
        raise ValueError('RSS publication date coverage differs from the migrated news')
    # AFCMS breaks ties with the page ID and normalizes datetime values to UTC.
    all_news = {page_id: (route, publications[page_id]) for page_id, route in news_routes.items()}
    all_news.update({page.id: (published_pages[page.id]["url"], page.date) for page in new_news})
    ordered_news = dict(sorted(
        (all_news[key] for key in sorted(all_news)),
        key=lambda item: item[1].astimezone(timezone.utc).isoformat()
        if isinstance(item[1], datetime) and item[1].utcoffset() is not None else item[1].isoformat(),
        reverse=True,
    ))
    verify_news_cards(home, dict(list(ordered_news.items())[:15]))
    verify_news_cards(parse(targets['news-index'].read_bytes()), ordered_news)

    materials, used_images = set(), set()
    for url, doc in source_docs.items():
        row = mapping[url]
        page_id = row["target_id"]
        if page_id == "home":
            continue
        output_dom = parse(targets[page_id].read_bytes())
        content = output_dom.find(".//main//article")
        if content is None:
            raise ValueError(f"Missing page content at {url}")
        items = [node for node in doc.iter() if "item-page" in classes(node)]
        if not items:
            rendered_links = {link.get("href") for link in content.iter("a")}
            for listing in (node for node in doc.iter() if classes(node) & {"category-list", "blog", "blog-featured"}):
                for link in (link for link in listing.iter("a") if link.get("href")):
                    target = mapping.get(normalize(link.get("href"), url))
                    if target and target["target_id"] not in {page_id, "home"}:
                        if prefix + target["target_route"] not in rendered_links:
                            raise ValueError(f"Missing listing link from {url} to {link.get('href')}")
            continue
        if len(items) != 1:
            raise ValueError(f"Ambiguous source article: {url}")
        original = items[0]
        source_title = cleaned_body(
            original, url, unavailable, {"h2", "h1"}, config.get("unavailable_links", ()),
            omit_article_info=page_id == 'article-32',
            unavailable_image_alt_omissions=config.get("unavailable_image_alt_omissions"),
        )
        if page_id == 'article-114':
            remove_escaped_editor_tags(original)
        heading = content.find("header/h1")
        if heading is None or text(heading) != source_title:
            raise ValueError(f"Normalized title differs at {url}")
        if page_id in {"contacts", "hours"}:
            # These live service pages are verified against the current library data above.
            materials.add(page_id)
            continue
        if page_id == "article-31":
            for index, node in reversed(list(enumerate(original))):
                if node.tag == "h1" and text(node) == source_title:
                    remove(original, index)
        if page_id in publications and not check_publication_time(content.find('header/time'), publications[page_id]):
            raise ValueError(f'Missing or incorrect publication date on article {url}')
        content = content.find('div[@class="reading-content"]')
        if content is None:
            raise ValueError(f"Missing article body at {url}")
        for line_break in original.iter("br"):
            line_break.tail = " " + (line_break.tail or "")
        if text(original) != text(content):
            raise ValueError(f"Normalized body text differs at {url}")
        verify_article_structure(original, content, url)
        for table in content.iter('table'):
            if 'data-photo-gallery' in table.attrib and (
                text(table) or next(table.iter('img'), None) is None or next(table.iter('th'), None) is not None
            ):
                raise ValueError(f'Photo gallery contains a data table at {url}')

        for source_image, built_image in zip(original.iter("img"), content.iter("img"), strict=True):
            source_image_url = normalize(source_image.get("src", ""), url, same_host=False)
            asset = image_map[page_id].get(source_image_url)
            if not asset:
                raise ValueError(f"No mapped asset for {source_image_url} at {url}")
            destination = unquote(urlsplit(built_image.get("src", "")).path).removeprefix(prefix).lstrip("/")
            if destination not in manifest["files"] or not destination.endswith("/" + asset.removeprefix("assets/")):
                raise ValueError(f"Unexpected image destination at {url}: {destination}")
            digest = media[source_image_url]["sha256"]
            if manifest["files"][destination] != digest or sha256((output / destination).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Built image checksum differs from source at {url}: {destination}")
            if (source_image.get("alt") or "") != built_image.get("alt"):
                raise ValueError(f"Image alt differs at {url}: {destination}")
            used_images.add((page_id, source_image_url))

        for source_link, built_link in zip(original.iter("a"), content.iter("a"), strict=True):
            old_href, new_href = source_link.get("href"), built_link.get("href")
            if not old_href:
                continue
            image_url = normalize(old_href, url, same_host=False)
            if image_url in image_map[page_id]:
                expected_suffix = "/" + image_map[page_id][image_url].removeprefix("assets/")
                if not unquote(urlsplit(new_href).path).endswith(expected_suffix):
                    raise ValueError(f"Image link differs at {url}: {new_href}")
            else:
                expected_href = target_href(old_href, url)
                if image_url in mapping:
                    actual_href = new_href
                else:
                    actual_href = normalize(new_href or "", url, same_host=False) or new_href
                if expected_href != actual_href:
                    raise ValueError(f"Link differs at {url}: {old_href} -> {new_href}")
        materials.add(page_id)

    if used_images != {(page_id, url) for page_id, images in image_map.items() for url in images}:
        raise ValueError("Unused or unverified images in the migration map")
    inventory = json.loads((migration / "source-inventory.json").read_text(encoding="utf-8"))["articles"]
    if len(inventory) != len(materials) or {row["target_id"] for row in inventory} != materials:
        raise ValueError("Source article inventory differs from the observed material set")
    return {"source_urls": len(mapping), "target_pages": len(targets), "materials": len(materials), "images": len(used_images)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--source-snapshot", type=Path, help="Use fresh source HTML with archived media hashes")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        with ZipFile(args.archive or root / "migration/artifact/csdbf16.zip") as archive:
            report = verify(root, archive, args.output or root / ".build/site", args.source_snapshot)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"Migration verification failed: {error}\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
