# Перенос csdbf16 на AFCMS

В `main` размещены 236 материалов, включая 221 новость, шесть оглавлений, главная и индекс новостей. Перенесены 457 изображений. На главной сохранены все 16 пунктов первоначального меню, включая вложенные пункты и внешние ссылки. Стандартная навигация AFCMS показывает внутренние разделы верхнего уровня.

Сверка охватывает публичные страницы, найденные по меню и ссылкам исходного сайта. [Источник](https://csdbf16.ufacsdb.ru/) · [Опубликованный сайт](https://r2force.github.io/csdbf16/) · [Аудит переноса](audit-migration-2026-12-02.md) · [Отчёт по AFCMS](audit-afcms-2026-12-02.md) · [Инструкция по миграции](plan_csdbf16_migration_afcms.md)

## Установка и проверка

На Linux или macOS нужен Python 3.12+. Установщик использует проверенный Release wheel 0.1.0 из `migration/vendor/` и скачивает его по закреплённому URL, если файла нет. Перед установкой проверяет SHA-256 wheel, версию и совпадение обоих lock-файлов с файлом внутри wheel. Для зависимостей используется `--require-hashes`. В CI передаётся `--current-env`, локально создаётся `.venv`.

```sh
PYTHON=python3.12 bash migration/tools/install_afcms.sh
bash migration/tools/check_site.sh 2026-12-02T00:00:00Z
.venv/bin/python -m unittest discover -s migration/tests -v
.venv/bin/afcms check --online --as-of 2026-12-02T00:00:00Z
.venv/bin/afcms preview
```

`check_site.sh` запускает `afcms validate` и `afcms build`. Затем `verify_migration.py` сверяет каждый успешный исходный URL с `url-map.csv` и манифестом сборки, а материалы — по заголовку, тексту, семантическим элементам, ссылкам и alt. Сверяет порядок и вложенность меню, ссылки оглавлений и контрольные суммы фактических изображений в сборке. Без явного аргумента дата сборки берётся в UTC из системного времени. PR и deploy запускают эту проверку с одним и тем же установщиком.

Контракты проверены по `afcms --help`, `context`, `schema front_matter`, `list`, `inspect` и Python-коду того же wheel. Список прочитанных документов и полный перечень файлов есть в [отчёте wheel](reports/afcms-wheel-inspected.md) и [перечне файлов wheel](reports/wheel-files.txt). `extract_afcms_wheel_docs.py` обновляет этот перечень и извлекает lock. `validate` запускается без `--as-of`; этот аргумент поддерживают `check`, `build` и `report`. Preview выдаёт URL с префиксом `/csdbf16/`.

## Воспроизведение переноса разделов

```sh
mkdir -p migration/.cache/source-snapshot
unzip -o migration/artifact/csdbf16.zip -d migration/.cache/source-snapshot
.venv/bin/python migration/scripts/sync_sections.py --snapshot migration/.cache/source-snapshot
bash migration/tools/check_site.sh 2026-12-02T00:00:00Z
```

Архив содержит HTML и таблицу медиа исходного обхода [run 46706364073](https://github.com/r2force/csdbf16/actions/runs/46706364073). `sync_sections.py` дополняет уже материализованный архив новостей. Он определяет материалы по контейнерам Joomla и меню, раскрывает алиасы и использует стабильные ID из `config/source-sections.yml`. Для изображений проверяет SHA-256 и декодирование и использует однозначно совпавший предоставленный файл либо файл из архива исходного URL. Для «Контактов» один недоступный файл учтён отдельно, его альтернативный текст сохранён. Это преобразование использует Python 3.12, PyYAML, Pillow и парсер из `snapshot_source.py`. Независимый проверяющий скрипт использует html5lib.

`analyze_source_snapshot.py` и `materialize_snapshot.py` сохраняют исторический процесс первого переноса новостей. Для текущего дерева используйте `sync_sections.py`. `inventory_images.py` составляет перечень файлов, форматов и хешей в `migration/images/`. `crawl_source.py` используется для отдельной быстрой инвентаризации URL.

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
- Внешние ссылки перенесены по источнику. Три адреса обновлены до подтверждённых HTTPS-адресов тех же сайтов в `config/source-sections.yml`. Проблемы с PDF, TLS и изображением «Контактов» описаны в [отчёте AFCMS](audit-afcms-2026-12-02.md).
