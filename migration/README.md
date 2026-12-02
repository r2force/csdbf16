# Перенос csdbf16 на AFCMS

В `main` размещены 236 материалов, включая 221 новость, шесть оглавлений, главная и индекс новостей. Перенесены 457 изображений. В главном меню вынесены ссылки о противодействии терроризму и СВО. «Коллегам» открывается из карточки на главной, «Постановление» — из раздела «Мы модельная библиотека» напрямую по адресу материала со сканами.

Сверка охватывает публичные страницы, найденные по меню и ссылкам исходного сайта. [Источник](https://csdbf16.ufacsdb.ru/) · [Опубликованный сайт](https://r2force.github.io/csdbf16/) · [Аудит переноса](audit-migration-2026-12-02.md) · [Отчёт по AFCMS](audit-afcms-2026-12-02.md) · [Инструкция по миграции](plan_csdbf16_migration_afcms.md)

## Установка и проверка

На Linux или macOS нужен Python 3.12+. Установщик скачивает официальный Release wheel версии из `afcms-version.txt` по закреплённому URL и сохраняет его в `migration/.cache/`. Перед установкой проверяет SHA-256 wheel, версию и совпадение обоих lock-файлов с файлом внутри wheel. Для зависимостей используется `--require-hashes`. В CI передаётся `--current-env`, локально создаётся `.venv`. `--download-only` проверяет wheel и выводит путь к нему для сборки артефакта снимка.

```sh
PYTHON=python3.12 bash migration/tools/install_afcms.sh
bash migration/tools/check_site.sh 2026-12-02T00:00:00Z
.venv/bin/python -m unittest discover -s migration/tests -v
.venv/bin/afcms check --online --as-of 2026-12-02T00:00:00Z
.venv/bin/afcms preview
```

`check_site.sh` запускает `afcms validate` и `afcms build`. Затем `verify_migration.py` сверяет каждый успешный исходный URL с `url-map.csv` и манифестом сборки. Отсутствующие и лишние опубликованные страницы прерывают проверку. Скрипт также сверяет заголовки, текст, семантические элементы, ссылки, alt, порядок и вложенность меню, ссылки оглавлений и контрольные суммы изображений. Без явного аргумента дата сборки берётся в UTC из системного времени. PR и deploy запускают эту проверку с одним и тем же установщиком.

Команды и JSON-вывод сверены со справкой CLI и файлом `afcms/presets/common/AFCMS-CLI.md` внутри wheel. После скачивания и проверки wheel `extract_afcms_wheel_docs.py` обновляет [перечень файлов wheel 0.2.1](reports/wheel-files-0.2.1.txt) и извлекает lock. Запускайте `validate` отдельно, а для `check`, `build` и `report` используйте один `--as-of` в UTC. Preview выдаёт URL с префиксом `/csdbf16/`. Для повторной проверки медленных внешних ссылок можно добавить `--online-timeout 15` к `check --online`. Значение задаётся в секундах для каждой операции сокета. [Проверка версии 0.2.1](reports/afcms-0.2.1-audit-2026-12-02.md) · [Аудит версии 0.2.0](reports/afcms-0.2.0-audit-2026-12-02.md) · [Отчёт по wheel 0.1.0](reports/afcms-wheel-inspected.md)

## SEO-метаданные

Описания находятся в `seo.description` в Front Matter. Для разделов они составлены по их содержимому, для большинства материалов взяты из первых содержательных абзацев. `seo.title` уточняет заголовки в поиске, `seo.image` использует первое подтверждённое изображение материала для предпросмотра ссылки. AFCMS формирует canonical, Open Graph, JSON-LD, `sitemap.xml` и `robots.txt` из метаданных и `site.base_url`.

После повторной материализации сначала выполните `bash migration/tools/check_site.sh`, затем `.venv/bin/python migration/scripts/add_seo_metadata.py` и ещё раз соберите сайт. Скрипт использует уже сверенную сборку `.build/site` и `source-image-map.csv`. Существующие описания и SEO-поля он сохраняет.

## Даты публикации новостей

221 дата взята из `pubDate` [RSS-ленты прежнего сайта](https://csdbf16.ufacsdb.ru/index.php/novosti?format=feed&type=rss) 2 декабря 2026 года. В [отчёте о датах](reports/news-publication-dates.csv) указаны исходный URL материала, страница ленты и исходная отметка времени. Сопоставление выполнено по каноническому URL. `check_site.sh` проверяет порядок карточек и даты на карточках и страницах.

Команда `.venv/bin/python migration/scripts/import_news_dates.py` повторно читает ленту. Для локальных копий XML можно указать `--rss-dir` с файлами `rss-000.xml`, `rss-005.xml` и так далее, где число соответствует `start` в URL ленты.

## Воспроизведение переноса разделов

```sh
mkdir -p migration/.cache/source-snapshot
unzip -o migration/artifact/csdbf16.zip -d migration/.cache/source-snapshot
.venv/bin/python migration/scripts/sync_sections.py --snapshot migration/.cache/source-snapshot
bash migration/tools/check_site.sh 2026-12-02T00:00:00Z
```

Архив содержит HTML и таблицу медиа исходного обхода [run 46706364073](https://github.com/r2force/csdbf16/actions/runs/46706364073). `sync_sections.py` дополняет уже материализованный архив новостей. Он определяет материалы по контейнерам Joomla и меню, раскрывает алиасы и использует стабильные ID из `config/source-sections.yml`. Для изображений проверяет SHA-256 и декодирование и использует однозначно совпавший предоставленный файл либо файл из архива исходного URL. Для «Контактов» один недоступный файл учтён отдельно, его альтернативный текст сохранён. Это преобразование использует Python 3.12, PyYAML, Pillow и парсер из `snapshot_source.py`. Независимый проверяющий скрипт использует html5lib.

`analyze_source_snapshot.py` и `materialize_snapshot.py` сохраняют исторический процесс первого переноса новостей. Для текущего дерева используйте `sync_sections.py`. `inventory_images.py` составляет перечень файлов, форматов и хешей в `migration/images/`. `crawl_source.py` используется для отдельной быстрой инвентаризации URL.

## Очистка разметки материалов

`clean_legacy_markup.py` работает на Python 3.12 с `markdown-it-py` из закреплённого `requirements.lock`. Он обрабатывает `.md`, `.md.j2` и `.html.j2` в `content/`. Скрипт убирает блоки `<style>`, атрибуты оформления и известные директивы Joomla `loadposition`, `loadmodule`, `loadmoduleid`. Он заменяет устаревшие теги или снимает их обёртки, сохраняя содержимое. Front Matter, Markdown-примеры кода, ссылки, Jinja, `alt` и размеры изображений сохраняются. Материализатор применяет ту же очистку при переносе из снимка.

В тексте материалов `U+00A0`, `&nbsp;`, `&#160;` и `&#xA0;` заменяются обычным пробелом. Скрипт удаляет подтверждённые классы старых редакторов, включая `MsoNormal` и `mceVisualAid`, а также класс размещения `img-fulltext-right`. Остальные классы в том же атрибуте сохраняются.

Скрипт удаляет пустые абзацы и обёртки, включая лишние `<br>`. Внутри абзацев и текстовых блоков он заменяет `<br>` границами абзацев или блоков, сохраняя разделение строк. В цепочках одинаковых вложенных элементов убирает лишнюю обёртку без атрибутов. Сохраняет повторяющийся текст, якоря, пустые ячейки и расстояния между словами.

`&quot;` в тексте заменяется буквальной двойной кавычкой. Для HTML-атрибутов скрипт меняет ограничители либо использует `&#34;`, сохраняя значение атрибута.

В обычном тексте импортированного HTML скрипт сводит повторные горизонтальные пробелы и табуляцию к одному пробелу и убирает лишние пробелы по краям текстовых блоков. Отступы Markdown и пробелы в примерах кода сохраняются.

```sh
.venv/bin/python migration/scripts/clean_legacy_markup.py --write
.venv/bin/python migration/scripts/clean_legacy_markup.py
bash migration/tools/check_site.sh 2026-12-02T08:15:00Z
```

Вызов без `--write` перечисляет файлы, которым нужна очистка, и возвращает код 1, если такие файлы есть.

## Свежий снимок источника

```sh
.venv/bin/python migration/scripts/snapshot_source.py \
  --max-images 0 --output migration/.cache/live-source
MIGRATION_SOURCE_SNAPSHOT=migration/.cache/live-source bash migration/tools/check_site.sh
```

`snapshot_source.py` собирает публичный HTML по внутренним ссылкам, robots.txt и доступным sitemap. Для снимка с медиа уберите `--max-images 0`. Повторная сверка с живым сайтом использует свежий HTML и подтверждённые хеши медиа из архива. Служебный кэш сохраняется в `migration/.cache/`.

Источник можно проверить вручную через Actions **Сверка переноса с живым источником**. Workflow **Source content snapshot** сохраняет более полный снимок с медиа в Actions artifact. `collect_ci_inputs.sh` добавляет проверенный wheel и предоставленные изображения к этому артефакту. Артефакты обоих ручных workflow хранятся 14 дней.

## Артефакты и исключения

- `source-inventory.json` и `.csv` перечисляют материалы и их исходные связи. `source-taxonomy.json` и `data/source-taxonomy.yml` содержат иерархию исходного меню. Поле `source_menu_item_id` содержит ID пункта Joomla.
- `url-map.csv` сопоставляет 291 успешный исходный URL. В ней учтены адреса-алиасы и пагинация архива. `source-image-map.csv` перечисляет перенесённые файлы. `reports/section-migration.json` фиксирует недоступные страницы и изображение с HTTP 404.
- Три внешних адреса обновлены до HTTPS-адресов тех же сайтов. В новостях №57 и №58 сняты ссылки на отсутствующий PDF, изображения сохранены. Адреса с подтверждённым HTTP 404 перечислены в `config/source-sections.yml`, чтобы повторный перенос применял то же правило. [Отчёт AFCMS](reports/afcms-0.2.1-audit-2026-12-02.md)
