#!/usr/bin/env python3
"""Import publication times from the original site's public news RSS feed."""
from __future__ import annotations

import argparse
import csv
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

import yaml

from snapshot_source import DEFAULT_BASE, ROOT, UA, normalize

FEED_URL = DEFAULT_BASE + 'index.php/novosti?format=feed&type=rss'
REPORT = ROOT / 'migration/reports/news-publication-dates.csv'
FIELDS = ('target_id', 'source_url', 'feed_url', 'rss_pub_date', 'published_at')


def feed_url(offset):
    return f'{FEED_URL}&start={offset}'


def feed_items(data):
    channel = ElementTree.fromstring(data).find('channel')
    if channel is None:
        raise ValueError('The response is missing its RSS channel')
    return channel.findall('item')


def live_pages():
    offset = 0
    page_size = None
    while True:
        url = feed_url(offset)
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=20) as response:
            items = feed_items(response.read())
        yield url, items
        if not items or (page_size is not None and len(items) < page_size):
            return
        page_size = len(items)
        offset += page_size


def saved_pages(directory):
    files = sorted(directory.glob('rss-*.xml'))
    if not files:
        raise ValueError(f'No RSS pages found in {directory}')
    for file in files:
        yield feed_url(int(file.stem.removeprefix('rss-'))), feed_items(file.read_bytes())


def collect_dates(pages):
    with (ROOT / 'migration/source-inventory.csv').open(encoding='utf-8', newline='') as inventory:
        news = [row for row in csv.DictReader(inventory) if row['target_route'].startswith('/articles/news/')]
    by_url = {normalize(row['canonical_url'], DEFAULT_BASE): row for row in news}
    if len(by_url) != len(news):
        raise ValueError('Canonical news URLs must be unique')

    seen_urls = set()
    records = {}
    for page_url, items in pages:
        for item in items:
            link = normalize(item.findtext('link', ''), DEFAULT_BASE)
            if not link or link in seen_urls:
                raise ValueError(f'Missing or repeated RSS item URL on {page_url}: {link}')
            seen_urls.add(link)
            if link not in by_url:
                continue
            entry = by_url[link]
            value = item.findtext('pubDate', '')
            published = parsedate_to_datetime(value)
            if published.utcoffset() is None:
                raise ValueError(f'RSS item lacks a publication timezone: {link}')
            records[entry['target_id']] = {
                'target_id': entry['target_id'],
                'source_url': link,
                'feed_url': page_url,
                'rss_pub_date': value,
                'published_at': published.astimezone(timezone.utc).isoformat(),
            }
    missing = {row['target_id'] for row in news} - records.keys()
    if missing:
        raise ValueError(f'No matching RSS dates for {", ".join(sorted(missing))}')
    return records


def updated_news(records):
    updates = {}
    seen = set()
    for path in sorted((ROOT / 'content/articles/news').iterdir()):
        if not path.is_file() or not path.name.endswith(('.md', '.md.j2')):
            continue
        opening, front, body = path.read_text(encoding='utf-8').split('---\n', 2)
        metadata = yaml.safe_load(front)
        target_id = metadata['id']
        if target_id not in records:
            continue
        seen.add(target_id)
        published = records[target_id]['published_at']
        if 'date' in metadata:
            current = metadata['date']
            if not isinstance(current, datetime) or current.utcoffset() is None or current.isoformat() != published:
                raise ValueError(f'Existing date in {path.name} differs from the RSS date')
            continue
        front = re.sub(r'^route: .+\n', lambda match: match[0] + f'date: {published}\n', front, count=1, flags=re.M)
        if f'date: {published}\n' not in front:
            raise ValueError(f'Missing route in {path.name}')
        updates[path] = '---\n'.join((opening, front, body))
    if missing := records.keys() - seen:
        raise ValueError(f'No content files found for {", ".join(sorted(missing))}')
    return updates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rss-dir', type=Path, help='Read saved rss-000.xml, rss-005.xml, etc. rather than requesting the live feed')
    args = parser.parse_args()
    records = collect_dates(saved_pages(args.rss_dir) if args.rss_dir else live_pages())
    updates = updated_news(records)
    for path, markup in updates.items():
        path.write_text(markup, encoding='utf-8', newline='\n')
    with REPORT.open('w', encoding='utf-8', newline='') as report:
        writer = csv.DictWriter(report, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(sorted(records.values(), key=lambda row: row['published_at'], reverse=True))
    print(f'Confirmed {len(records)} RSS dates. Updated {len(updates)} news files.')


if __name__ == '__main__':
    main()
