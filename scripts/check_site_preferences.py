#!/usr/bin/env python3
"""Validate the accessibility and cookie markup on every published AFCMS page."""

import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import html5lib
import yaml


def check(output, base):
    manifest = json.loads((output / "_afcms/manifest.json").read_text(encoding="utf-8"))
    origin = urlsplit(base)
    prefix = origin.path.rstrip("/")
    problems = []

    def local_file(url):
        parsed = urlsplit(urljoin(base + "/", url))
        if (parsed.scheme, parsed.netloc) != (origin.scheme, origin.netloc):
            raise ValueError(f"Expected a local URL: {url}")
        route = unquote(parsed.path)
        if prefix and not route.startswith(prefix + "/"):
            raise ValueError(f"URL is outside site.base_url: {url}")
        relative = route.removeprefix(prefix).lstrip("/")
        if route.endswith("/"):
            relative += "index.html"
        path = (output / relative).resolve()
        if not path.is_relative_to(output.resolve()) or not path.is_file():
            raise ValueError(f"Missing build file: {url}")
        return path

    pages = manifest["pages"]
    for required in ("cookie-info", "privacy-policy"):
        if required not in pages:
            problems.append({"page": required, "message": "Required page is absent"})

    for page_id, page in pages.items():
        def require(condition, message):
            if not condition:
                problems.append({"page": page_id, "message": message})

        try:
            document = html5lib.parse(local_file(page["url"]).read_text(encoding="utf-8"),
                                      namespaceHTMLElements=False)
            ids = [node.get("id") for node in document.iter() if node.get("id")]
            require(ids.count("low-vision-panel") == 1, "Expected one low-vision-panel")
            panel = document.find('.//*[@id="low-vision-panel"]')
            require(panel is not None, "Accessibility panel missing")
            if panel is not None:
                require("hidden" in panel.attrib, "Panel must start hidden")
                label = panel.get("aria-labelledby")
                require(bool(label) and ids.count(label) == 1, "Panel label missing or duplicated")
                for name in ("size", "font", "theme", "rate", "volume"):
                    fields = panel.findall(f'.//select[@name="{name}"]')
                    require(len(fields) == 1 and len(fields[0].findall("option")) >= 2,
                            f"Missing choices for {name}")
                    require(panel.find(f'.//label/select[@name="{name}"]') is not None,
                            f"Missing label for {name}")
                require(panel.find('.//input[@name="images"][@type="checkbox"]') is not None,
                        "Image checkbox missing")
                for attribute in ("data-read-page", "data-stop-reading", "data-low-vision-reset", "data-low-vision-exit"):
                    require(panel.find(f'.//button[@{attribute}][@type="button"]') is not None,
                            f"Missing action {attribute}")
                require(panel.find('.//*[@data-speech-status][@role="status"]') is not None,
                        "Speech status region missing")
            toggles = document.findall('.//button[@data-low-vision-toggle]')
            require(bool(toggles), "Accessibility trigger missing")
            for button in toggles:
                require(button.get("aria-controls") == "low-vision-panel"
                        and button.get("aria-pressed") == "false" and button.get("type") == "button",
                        "Invalid accessibility trigger")
            notices = document.findall('.//*[@data-cookie-notice]')
            require(len(notices) == 1, "Expected one cookie notice")
            if len(notices) == 1:
                notice = notices[0]
                require("hidden" in notice.attrib and bool(notice.get("aria-label")), "Invalid cookie notice")
                require(notice.find('.//button[@data-cookie-dismiss][@type="button"]') is not None,
                        "Cookie dismiss button missing")
                expected = pages.get("cookie-info", {}).get("url")
                require(any(link.get("href") == expected for link in notice.iter("a")),
                        "Cookie details link missing or incorrect")
                if expected:
                    local_file(expected)
            if page_id == "cookie-info":
                expected = pages.get("privacy-policy", {}).get("url")
                main = document.find(".//main")
                require(main is not None and any(link.get("href") == expected for link in main.iter("a")),
                        "Privacy policy link missing")
                if expected:
                    local_file(expected)
            resources = [
                node.get("src") for node in document.findall('.//script[@type="module"]')
            ] + [
                node.get("href") for node in document.findall(".//link")
                if node.get("rel") in ("stylesheet", "modulepreload")
            ]
            for suffix in ("css/low-vision.css", "js/library.js", "js/site-preferences.js", "js/low-vision-speech.js"):
                matches = [url for url in resources if url and url.endswith("/" + suffix)]
                require(len(matches) == 1, f"Missing or duplicate resource {suffix}")
                for url in matches:
                    local_file(url)
        except (OSError, ValueError) as error:
            require(False, str(error))
    return {"ok": not problems, "pages_checked": len(pages), "problems": problems}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config = yaml.safe_load((args.root / "site.yml").read_text(encoding="utf-8"))
    output = args.output or args.root / config.get("paths", {}).get("output", ".build/site")
    try:
        report = check(output, config["site"]["base_url"])
    except (OSError, ValueError, KeyError) as error:
        report = {"ok": False, "problems": [{"message": str(error)}]}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
