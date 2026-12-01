# Перенос csdbf16 → AFCMS

**Состояние:** source snapshot run [`46702249175`](https://github.com/r2force/csdbf16/actions/runs/46702249175) успешно завершён; обновлённый handoff ZIP доступен в `migration/artifact/csdbf16.zip` (27,248,049 bytes, SHA-256 `d29fe3cddc4a87ca171d77e645c34fbefc2a7c8c353bf3584025c763d8c69b9e`). Snapshot извлечён в локальный ignored cache и проанализирован: 221 кандидат статьи, 409 article-image URL. Подробности, ограничения охвата и частичной загрузки media: [`reports/source-snapshot-analysis-2026-12-01.md`](reports/source-snapshot-analysis-2026-12-01.md), таблицы кандидатов [`source-article-candidates-2026-12-01.csv`](reports/source-article-candidates-2026-12-01.csv) и [`source-image-candidates-2026-12-01.csv`](reports/source-image-candidates-2026-12-01.csv). Это предварительная инвентаризация; никакие тексты, категории или изображения ещё не перенесены в публикационные AFCMS-пути. Ветка snapshot-а также содержит проверенные бинарные LFS-файлы и wheel AFCMS 0.1.0.

Рабочий план: [`plan_csdbf16_migration_afcms.md`](plan_csdbf16_migration_afcms.md). Ролевые задания для независимых исполнителей: [`agents/source-inventory.md`](agents/source-inventory.md), [`agents/image-audit.md`](agents/image-audit.md), [`agents/independent-review.md`](agents/independent-review.md). Инструкции агентам в корне — [`../AGENTS.md`](../AGENTS.md).

## Воспроизводимые инструменты

Все вспомогательные скрипты используют Python standard library; требования к самому сайту задаются wheel AFCMS, установленному в отдельное `.venv`.

### Проверка/установка AFCMS 0.1.0

```bash
PYTHON=python3.12 bash migration/tools/install_afcms.sh
```

Скрипт качает только Release wheel с URL из плана, сверяет SHA-256 `53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22`, извлекает ровно один `presets/common/requirements.lock` из wheel и ставит AFCMS локальным wheel без поиска самого AFCMS в package index. Для зависимостей использует `--require-hashes`. Скрипт откажется продолжать, если lock отсутствует/не найден однозначно или SHA не совпадает. Требуются Linux/macOS, Python 3.12+, `curl`, `venv`, доступ к GitHub Release и его assets.

После успешного скачивания можно независимо выполнить:

```bash
python3.12 migration/tools/extract_afcms_wheel_docs.py
```

Этот скрипт сохраняет список архива в `migration/reports/wheel-files.txt`, извлекает единственный wheel lock в `migration/vendor/afcms-requirements.lock` и печатает реальные documentation/schema/example кандидаты. Проверенная копия wheel и результаты чтения входящих в него документов, схем, примеров и реализации зафиксированы в [`reports/afcms-wheel-inspected.md`](reports/afcms-wheel-inspected.md); внешняя документация AFCMS не использовалась. CLI/build/validate остаются непроверенными локально из-за Python 3.11 (требуется 3.12+).

### Snapshot через GitHub Actions

Workflow [`../.github/workflows/source-snapshot.yml`](../.github/workflows/source-snapshot.yml) запускает `migration/scripts/snapshot_source.py` на GitHub-hosted Ubuntu runner. Он настроен на push в миграционную ветку (при изменении workflow/scraper/tests) и `workflow_dispatch`; workflow выполняет ограниченный same-host crawl главной/robots/sitemap/внутренних ссылок, сохраняет семантические фрагменты HTML и ссылки на изображения, скачивает media-кандидаты и загружает Actions artifact на 14 дней. CSS, JS, шрифты, скриншоты и внешние страницы не скачиваются. Лимиты: 2500 HTML URL, 2500 image URL, 20 MiB на файл, 512 MiB суммарного media; crawler уважает robots.txt и делает паузу между запросами. `pages.jsonl` и `media.csv` пишутся по мере работы. HTTP 4xx/5xx сохраняются как статусы, а не считаются транспортными сбоями. Для media реализован HTTPS fallback со старых HTTP URL и отдельный host-level circuit breaker: сбой одного media-хоста больше не должен останавливать загрузки с других хостов; результат текущего повторного CI-запуска ещё не проверен.

Последующий шаг `migration/tools/collect_ci_inputs.sh` отдельно пробует скачать и проверить точный AFCMS 0.1.0 wheel, запустить `git lfs pull` и добавить настоящие бинарные копии файлов из `migration/images/` в `vendor/` и `provided-images/` внутри artifact. Ошибка одного из этих источников сохраняется в `ci-inputs.json`, не отменяя upload основного snapshot. Репозиторий и оригиналы `migration/images/` не изменяются.

Чтобы получить последний run и скачать artifact после завершения workflow (нужен установленный `gh` с доступом к этому репозиторию):

```bash
gh run list --workflow source-snapshot.yml --branch arena/82b2fadf-csdbf16
gh run download <RUN_ID> --name csdbf16-source-snapshot-<RUN_ID> --dir migration/cache/received
```

`migration/cache/` игнорируется Git; полученные материалы следует анализировать оттуда и не коммитить весь snapshot. Внутри находятся `pages.jsonl` (title, headings, paragraphs, candidate article/main fragments, canonical, links, image references), semantic body HTML под `pages/`, локальные `media/`, `media.csv` и `summary.json`. После распаковки выполнить `python3 migration/scripts/analyze_source_snapshot.py`: script создаёт review-only CSV кандидатов статей/картинок в `migration/reports/` и JSONL в cache. Подробности текущего результата — [`reports/source-snapshot-analysis-2026-12-01.md`](reports/source-snapshot-analysis-2026-12-01.md). **Кандидатные файлы не являются полной инвентаризацией, финальной категоризацией или опубликованным контентом**: перед переносом сверить пагинацию, категории, даты, ссылки и каждую image-match; не подменять неизвестные значения догадками. Рабочие инструменты не изучают CSS/JS и не оценивают визуальное оформление.

### Обнаружение страниц источника

```bash
python3 migration/scripts/crawl_source.py --max-pages 2500
```

Ограниченный crawler начинает с главной, `robots.txt` и sitemap, не выходит за host источника, учитывает robots и делает паузу между запросами. Результат `migration/reports/source-discovery.json` содержит HTTP/canonical/title/H1/internal-link/image-reference сигналы. **Это только discovery, не article inventory и не извлечение текста**: сначала нужно прочитать реальные HTML нескольких шаблонов, определить контентные контейнеры и отдельно проверить пагинацию/категории. HTML-кеш не сохраняется. Скрипт не смотрит CSS/JS и не оценивает визуальное оформление.

### Инвентаризация предоставленных файлов

```bash
python3 migration/scripts/inventory_images.py
```

Создаёт `migration/images-inventory.csv`: относительный путь, расширение, фактический формат по сигнатуре, доступный размер файла, SHA-256, размеры там, где доступны стандартной библиотеке, и статус сопоставления. Git LFS pointer распознаётся отдельно, его заявленные OID/size добавляются отдельными колонками. Скрипт ничего не меняет в `migration/images/`; он не скачивает LFS-объекты и не делает выбор изображения для статьи. Текущий отчёт сгенерирован на имеющейся копии каталога.

## Текущая инвентаризация и блокеры

Дата проверки: 2026-12-01 UTC. Подробности и точные команды — [`reports/blockers-2026-12-01.md`](reports/blockers-2026-12-01.md).

- Исходный домен недоступен из локального sandbox, но GitHub-hosted Actions runner получил HTML; run `46702249175` содержит 293 внутренних URL, 291 ответ HTTP 200 и два HTTP 404. Sitemap отсутствует; crawl отражает обнаруженный link graph, а не гарантированную полноту старого архива.
- Найдено 221 review-only article candidates под `/novosti/<id>-…`; 30 пропусков числовых ID в пределах 26–276 не являются доказательством пропущенных публикаций. Внутренний контейнер `.item-page` семантически подтверждён, однако taxonomy/category IDs, дата публикации и полнота старых страниц ещё не подтверждены.
- В article-контейнерах обнаружено 409 уникальных image URL для 211 статей. Старый media loop попробовал лишь первые 49 media URL (40 downloaded; затем network errors остановили весь проход); к статье напрямую относятся 31 строки: 26 downloaded, 4 timeout, 1 остановлена. Сейчас добавлена повторная загрузка с HTTPS fallback и circuit breaker по хосту; требуется проверить следующий Actions run.
- CI успешно получил все 156 бинарных входных изображений после `git lfs pull` (24,782,283 bytes; 0 unavailable pointers) и подтвердил AFCMS wheel SHA-256 `53cf903fb89bfdf242e65e76e5761c7d04ba14635925084a8516f1bcf7092a22`.
- Локальный Python 3.11.2 ниже минимума 3.12: AFCMS installed CLI/init/validate/check/build не запускались. Wheel-internal документы/контракты прочитаны и записаны в `reports/afcms-wheel-inspected.md`.
- Перенос в `content/`, `data/` и `assets/images/` ещё не выполнялся. Сопоставление ссылок с 156 provided images даёт 15 exact-path и 5 unique-basename кандидатов, все пока unverified; никаких иллюстраций наугад не копировали.

## Дальнейший порядок после снятия блокеров

1. Предоставить рабочий доступ к исходному домену и к GitHub Release asset/LFS objects (или передать владельцем экспорт HTML/JSON и оригиналы изображений). Не подменять их архивами/контентом из другого источника.
2. Скачать wheel, проверить хеш, прочитать только материалы внутри wheel, зафиксировать реально найденные контракты/CLI и создать preset editorial согласно плану.
3. Запустить crawler и сверить discovery с sitemap, категориями, пагинацией и внутренними ссылками; вручную подтвердить body selector по HTML разных шаблонов. Заполнить source-inventory и source-taxonomy.
4. Получить бинарные LFS-файлы. Сопоставить только реально используемые изображения, скачать отсутствующие внешние media, зафиксировать URL, redirect, MIME, OID/SHA-256 и статьи.
5. После утверждения правил ID/slug и проверки контрольной выборки реализовать идемпотентный converter; перенести статьи, структуру и ссылки. Неразрешённое оставить в отчётах, не угадывать.
6. Запустить независимую проверку, AFCMS validate/check/build/preview с одним фиксированным UTC timestamp и подтвердить отсутствие изменений дизайна.

## Ограничения этого запуска

Субагентный механизм в доступных инструментах этой сессии отсутствует, поэтому никто фактически не запускался как subagent. Вместо этого подготовлены отдельные задания для ролей инвентаризации, аудита изображений и независимой проверки; не считать их выполненной делегацией или выполненной проверкой.
