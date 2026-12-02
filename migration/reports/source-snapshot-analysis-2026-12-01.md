# Анализ source snapshot — 2026-12-01 UTC

## Источник и run

- Источник: `https://csdbf16.ufacsdb.ru/`.
- Обновлённый GitHub Actions run [`46706364073`](https://github.com/r2force/csdbf16/actions/runs/46706364073) успешно завершился 2026-12-01 19:12 UTC; сканер взят из commit `5dc298c`.
- Handoff commit: `4e3fd53`; ZIP `migration/artifact/csdbf16.zip` загружен с ветки, проверен через `unzip -t` и распакован в игнорируемый `migration/cache/source-snapshot/`.
- Анализ запускается командой `python3 migration/scripts/analyze_source_snapshot.py`. Review-only таблицы: [`source-article-candidates-2026-12-01.csv`](source-article-candidates-2026-12-01.csv) и [`source-image-candidates-2026-12-01.csv`](source-image-candidates-2026-12-01.csv). Исходные semantic HTML и media находятся в ignored cache.

## Страницы и текстовые кандидаты

- Обработано 293 внутренних URL: 291 ответ HTTP 200, два HTTP 404; sitemap не обнаружен; очередь не обрезана page limit.
- 221 уникальная доступная статья-кандидат по URL `/novosti/<numeric-id>-…`; у всех 221 HTTP 200 и обнаружен Joomla-контейнер `.item-page`.
- Наблюдаемые ID: 26–276; между ними 30 числовых пропусков. Пропуски не доказывают, что соответствующие статьи были опубликованы или должны быть восстановлены.
- Извлечено 198,640 символов текста (148–2,365 на статью). Контентный HTML сохраняется, включая абзацы, таблицы, списки, ссылки и размещение иллюстраций.
- Обнаружено 46 URL страницы/пагинации `/novosti`; их ссылки покрывают все 221 найденные article URL. Порядок исходного архива начинается с ID 276 и убывает, с пробелами по реально встреченным URL; materializer сортирует список по внутренним ссылкам страниц пагинации, не по предположительным датам.
- В меню наблюдается раздел «Новости», а также «Информация о работе» с вложенными пунктами, «Павлов родник», «Контакты» и «Коллегам». Это наблюдаемое меню, но не полная выгрузка CMS taxonomy/category IDs.
- На article страницах нет проверенных публикационных дат и source category IDs. В переносимых статьях date намеренно не создаётся; для taxonomy сохраняется только раздел «Новости», а исходные category IDs остаются пустыми/неизвестными.
- В article body исключаются только первый заголовок `<h2>` (он переносится в Front Matter), видимые в HTML внедрённые `#jb-sn` рекламные вставки и `.pagenav` ссылки навигации. Line endings переводятся в LF; только пустые строки между соседними тегами схлопываются, чтобы AFCMS CommonMark трактовал семантический HTML единым raw block. Текстовые узлы и исходное расположение элементов не переписываются. У 14 изображений нет атрибута `alt`; материализатор добавляет пустой `alt`, не придумывая описание. Полный вывод/обоснование записываются в `migration/materialization-report.json`.

## Изображения и входные файлы

- Внутри article-контейнеров обнаружено 409 уникальных URL для 211 статей; все 409 соответствующих URL скачаны CI с успешным image-format sniffing. В CI всего скачано 473 из 474 уникальных media URL; единственный HTTP 404 — общий ресурс `/images/noConflict.jpg` на странице «Контакты», не article image.
- Ссылки на изображения в контенте будут переноситься из файлов именно с этих исходных URL. В `migration/source-image-map.csv` сохраняются URL, статья и новый путь. Скачанные файлы хранятся в `migration/cache/source-snapshot/media/`.
- CI успешно получил все 156 предоставленных image binaries (`24,782,283` bytes; LFS pointers без бинарного содержимого: 0). `migration/images/` не изменён.
- По отдельному указанию владельца сопоставление/checksum reconciliation с `migration/images/` на этом этапе **не выполняется**; его должен сделать следующий аудитор. Наш materializer использует прямые downloads по реально встроенным в article URL и не объявляет совпадение с предоставленным набором.

## Материализация в AFCMS

- Проверенный wheel AFCMS 0.1.0 лежит в `migration/vendor/`; его закреплённый SHA-256 проверяется при установке.
- `migration/scripts/materialize_snapshot.py` и workflow `.github/workflows/materialize-source-content.yml` готовят AFCMS editorial preset во временном каталоге средствами wheel, сохраняют существующие `AGENTS.md` и `.gitignore`, заменяют только демонстрационные content/data, создают статьи/изображения, url map и source inventories. Одна ссылка на непереносимый PDF в статье (source `/../images/23.12.2015/01.pdf`) оставлена абсолютной на исходный домен и зафиксирована в link audit.
- Перед публикацией workflow запускает `afcms validate`, `afcms check` и `afcms build` на Python 3.12. Run [`46810289844`](https://github.com/r2force/csdbf16/actions/runs/46810289844) выполнил все три команды и опубликовал контент коммитом `2b6f918`; run [`46810691999`](https://github.com/r2force/csdbf16/actions/runs/46810691999) подтвердил идемпотентность и сохранил artifact собранного сайта.

## Ограничения и дальнейшая передача

1. Snapshot покрывает опубликованные/доступные по текущим внутренним ссылкам страницы; он не доказывает полноту исторических, удалённых или неопубликованных материалов.
2. Два 404 URL (`/index.php/about-hot-explorer/extensions/hot-full-carousel` и `/index.php/contact`) — не article pages по текущей выборке; оставлены для последующего URL review.
3. После CI материализации проверить список сгенерированных страниц и image references, затем передать `migration/source-image-map.csv` следующему агенту для checksum/duplicate audit предоставленного набора. До этой сверки скачанные исходные URL-картинки сохраняются отдельно.
4. Кандидатные исходные source IDs, section «Новости» и category hierarchy — не эквивалент полного CMS category export. Полная проверка остальных разделов и страниц остаётся открытой.

## Проверки локального анализатора

- `python3 -m unittest discover -s migration/tests -v`: 9 тестов PASS (URL encoding, semantic capture, image signatures, srcset, HTTPS fallback, candidate parser, image/link HTML rewriting, empty alt without invented text, preserving unmigrated same-host PDF links).
- Материализатор прошёл smoke run во временном каталоге на полном snapshot: 221 статья в архивном listing-порядке, 409 downloaded article-image assets, одна same-host PDF-ссылка сохранена на исходном домене и внесена в audit, 14 source images без `alt`. Целевой репозиторий локально не материализован.
- В CI run `46738475525` AFCMS `validate`, `check` и `build` завершились успешно; публикационный шаг не прошёл staged whitespace check из-за лишней пустой строки в `site.yml`. Нарушение LF исправлено, публикация дополнительно падала на push из-за preset workflow-файлов; после их исключения из generated commit run `46810289844` прошёл и запушил контент. В сборке остаются только предупреждения W701 (нет SEO-описаний), W709 (неиспользуемые preset-компоненты) и W705 (один дубликат изображения).
- `python3 -m py_compile migration/scripts/snapshot_source.py migration/scripts/analyze_source_snapshot.py migration/scripts/materialize_snapshot.py`: PASS.
- `git diff --check`: PASS.
