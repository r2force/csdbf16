#!/usr/bin/env python3
"""Fill missing SEO metadata from a verified build and its source image map."""
import json
import re
import subprocess
import sys

import yaml

from verify_migration import ROOT, csv_rows, parse, text


DESCRIPTIONS = {
    "home": "Модельная детская библиотека №47 «РОДник» в Шакше. Новости, режим работы, услуги, электронный каталог и контакты.",
    "news-index": "Архив новостей модельной детской библиотеки №47. Рассказы о мероприятиях, выставках, чтениях и встречах с читателями.",
    "work": "Информация о работе модельной детской библиотеки №47: режим работы, бесплатные услуги, «Пушкинская карта» и досуг в Шакше.",
    "decree": "Раздел модельной детской библиотеки №47, в котором опубликовано постановление.",
    "model-library": "О модельной детской библиотеке №47 «РОДник» и правилах пользования детскими библиотеками.",
    "shaksha-leisure": "Кружки при Башкирской гимназии №122 и СОШ №78, детско-юношеский центр «Виктория» и объединение «Радуга» в Шакше.",
    "pavlov-spring": "Материалы библиотеки о Павловом роднике, который находится в Шакше на берегу реки Уфимки.",
    "for-colleagues": "Материалы для коллег от модельной детской библиотеки №47: «Военная проза 20 - го века» и «Волшебство пушкинских строк».",
    "hours": "Летний и зимний графики работы модельной детской библиотеки №47, выходные дни и санитарный день.",
    "services": "Бесплатные услуги модельной детской библиотеки №47: выдача книг, доступ к электронным ресурсам, консультации, выставки и экскурсии.",
    "contacts": "Адрес модельной детской библиотеки №47 в Уфе, телефон, электронная почта и режим работы.",
    "pushkin-card": "Информация о проекте «Пушкинская карта» из архива модельной детской библиотеки №47.",
    "article-31": "Постановление из архива модельной детской библиотеки №47, опубликованное в виде сканов.",
    "article-32": "Дневник Павлова родника в микрорайоне Шакша на берегу реки Уфимки.",
    "article-34": "Правила пользования детскими библиотеками, опубликованные модельной детской библиотекой №47 в виде сканов.",
    "article-47": "Кружки при СОШ №78: компьютерная графика, юный журналист, бисероплетение, баскетбол, «Патриот» и «Волшебная кисточка».",
    "article-48": "Кружки при Башкирской гимназии №122: краеведение, башкирский фольклор, информатика, судомоделирование, баскетбол и волейбол.",
    "article-50": "Подборка произведений военной прозы XX века в разделе библиотеки для коллег.",
}

TITLES = {
    "home": "Модельная детская библиотека №47 «РОДник» в Уфе",
    "news-index": "Новости модельной детской библиотеки №47",
    "decree": "Постановление — раздел библиотеки №47",
    "pavlov-spring": "Павлов родник — раздел библиотеки №47",
    "article-78": "Читальный зал под открытым небом в парке «Детский дворик»",
    "article-230": "«Пока я помню, я живу» — литературно-музыкальная встреча",
}


def excerpt(body):
    for paragraph in body.iter("p"):
        for line_break in paragraph.iter("br"):
            line_break.tail = " " + (line_break.tail or "")
        value = text(paragraph)
        if sum(char.isalpha() for char in value) >= 45:
            break
    else:
        raise ValueError("No suitable source paragraph for a description")

    if len(value) <= 160:
        return value
    endings = list(re.finditer(r"[.!?][»”]?(?=\s|$)", value[:161]))
    if endings and 70 <= endings[-1].end() <= 160:
        return value[:endings[-1].end()]
    return value[:160].rsplit(" ", 1)[0].rstrip(",;:–—") + "…"


def main():
    output = ROOT / ".build/site"
    manifest = json.loads((output / "_afcms/manifest.json").read_bytes())
    pages = json.loads(subprocess.check_output([
        sys.executable, "-m", "afcms", "list", "pages", "--root", str(ROOT), "--format", "json",
    ]))["items"]
    source_ids = {row["source_url"]: row["target_id"] for row in csv_rows(ROOT / "migration/url-map.csv")}
    images = {}
    for row in csv_rows(ROOT / "migration/source-image-map.csv"):
        page_id = source_ids[row["article_url"]]
        images.setdefault(page_id, row["target_path"].removeprefix("assets/"))

    changes = {}
    for page in pages:
        page_id = page["id"]
        if page_id not in manifest["pages"]:
            continue
        source = ROOT / page["source"]
        raw = source.read_text(encoding="utf-8")
        front, separator, body = raw.partition("\n---\n")
        if not separator or not front.startswith("---\n"):
            raise ValueError(f"Missing front matter in {source}")
        metadata = yaml.safe_load(front[4:])
        if "seo" in metadata or metadata.get("description"):
            continue

        description = DESCRIPTIONS.get(page_id)
        if not description:
            html = output / page["route"].strip("/") / "index.html"
            try:
                description = excerpt(parse(html.read_bytes()).find(".//main/article"))
            except ValueError as error:
                raise ValueError(f"{source}: {error}") from error
        seo = {"description": description}
        if page_id in TITLES:
            seo["title"] = TITLES[page_id]
        if page_id in images:
            seo["image"] = images[page_id]
        seo_yaml = yaml.safe_dump({"seo": seo}, allow_unicode=True, sort_keys=False, width=200).rstrip("\n")
        changes[source] = f"{front}\n{seo_yaml}{separator}{body}"

    for source, updated in changes.items():
        source.write_text(updated, encoding="utf-8")
    print(f"Added SEO metadata to {len(changes)} pages")


if __name__ == "__main__":
    main()
