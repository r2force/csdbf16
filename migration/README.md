# Перенос csdbf16 → AFCMS

**Состояние:** GitHub Actions snapshot успешно выполнен в run `46691477768`; итоговый artifact `csdbf16-source-snapshot-46691477768` (21,875,613 bytes, SHA-256 `5cdde82670a78d3672a6f3c7cdc27075a0b89533287b622f1b8e0d8a10917b92`) доступен до 2026-12-15 16:36 UTC на [странице run](https://github.com/r2force/csdbf16/actions/runs/46691477768). Этот run включает дополнительные попытки получить pinned AFCMS wheel и настоящие бинарные копии Git LFS изображений в artifact. Однако sandbox не может скачать Actions artifact: GitHub redirect ведёт на `productionresultssa9.blob.core.windows.net`, который недоступен из этой среды. Нужен zip artifact, загруженный пользователем в чат; после этого можно проверить `ci-inputs.json`, разобрать snapshot и перенести статьи. В целевом репозитории статьи, категории, URL mapping и публикационный контент ещё не созданы; ни один материал не объявлен перенесённым.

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

Этот скрипт сохраняет список архива в `migration/reports/wheel-files.txt`, извлекает единственный wheel lock в `migration/vendor/afcms-requirements.lock` и печатает реальные documentation/schema/example кандидаты. Документация AFCMS пока не читалась: получить wheel в этом окружении не удалось; никакой документации извне не использовали.

### Snapshot через GitHub Actions

Workflow [`../.github/workflows/source-snapshot.yml`](../.github/workflows/source-snapshot.yml) запускает `migration/scripts/snapshot_source.py` на GitHub-hosted Ubuntu runner. Он настроен на push в миграционную ветку (только при изменении workflow/scraper/tests) и `workflow_dispatch`; workflow включает ограниченный same-host crawl главной/robots/sitemap/внутренних ссылок, semantic HTML-текстовые фрагменты и ссылки на изображения, скачивание изображений, на которые ссылается HTML, CSV/JSON манифесты и upload как Actions artifact на 14 дней. Не загружает CSS, JS, шрифты, скриншоты и внешние страницы. Лимиты: 2500 HTML URL, 2500 image URL, 20 MiB на файл и 512 MiB суммарного media; crawler уважает robots.txt и делает паузу между запросами. `pages.jsonl` и `media.csv` записываются по мере работы, поэтому artifact содержит максимум уже собранных данных даже при сбое шага; пять последовательных сетевых ошибок прерывают сетевой проход. HTTP 4xx/5xx сохраняются как статусы, а не считаются транспортной недоступностью.

Последующий шаг `migration/tools/collect_ci_inputs.sh` отдельно пробует скачать и проверить точный AFCMS 0.1.0 wheel, запустить `git lfs pull` и добавить настоящие бинарные копии файлов из `migration/images/` в `vendor/` и `provided-images/` внутри artifact. Ошибка одного из этих источников сохраняется в `ci-inputs.json`, не отменяя upload основного snapshot. Репозиторий и оригиналы `migration/images/` не изменяются.

Чтобы получить последний run и скачать artifact после завершения workflow (нужен установленный `gh` с доступом к этому репозиторию):

```bash
gh run list --workflow source-snapshot.yml --branch arena/82b2fadf-csdbf16
gh run download <RUN_ID> --name csdbf16-source-snapshot-<RUN_ID> --dir migration/cache/received
```

`migration/cache/` игнорируется Git; полученные материалы следует анализировать оттуда и не коммитить весь snapshot. Внутри находятся `pages.jsonl` (title, headings, paragraphs, candidate article/main fragments, canonical, links, image references), очищенные от script/style semantic body HTML под `pages/`, локальные `media/`, `media.csv` и `summary.json`. **Это сбор данных для последующего разбора, а не подтверждённый article inventory и не финальные пути контента**: сначала сверить пагинацию, категории, body selectors, дубликаты и ссылки вручную по семантическому HTML; потом исключить декоративные/неиспользуемые media и только затем перенести нужные материалы. Рабочие инструменты не изучают CSS/JS и не оценивают визуальное оформление.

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

- Источник `https://csdbf16.ufacsdb.ru/`: `curl -IL --max-time 20 https://csdbf16.ufacsdb.ru/` завершился TLS `SSL_ERROR_SYSCALL`. Страницу также не удалось получить парсером веб-страниц. Поисковый сниппет не является источником достаточного текста/иерархии и не использовался для миграции.
- AFCMS release metadata доступна через GitHub API, но и прямой wheel URL, и API asset endpoint редиректят на `release-assets.githubusercontent.com`, соединение с которым в этом окружении невозможно. Wheel отсутствует и его хеш не проверен; `afcms` не установлен. Не выполнялись init, validate, check или build.
- Python среды — 3.11.2 (ниже минимальных 3.12 из плана); установщик корректно требует 3.12+.
- В `migration/images/` найдено 162 файла: 156 путей с расширениями изображений, из которых 152 — 129–132-байтные Git LFS pointers (объектов в checkout нет), ещё у 4 файлов распознаны только GIF-сигнатуры (их использование в статьях и полное декодирование не подтверждены); 6 — не изображения (служебные `index.html`). Для LFS объектов нужен рабочий Git LFS client и доступ к LFS object host либо архив исходных изображений.
- Поэтому статьи: обнаружено/перенесено — не определено/0; категории и изображения, использованные статьями — не определено; полнота переноса не подтверждена.

## Дальнейший порядок после снятия блокеров

1. Предоставить рабочий доступ к исходному домену и к GitHub Release asset/LFS objects (или передать владельцем экспорт HTML/JSON и оригиналы изображений). Не подменять их архивами/контентом из другого источника.
2. Скачать wheel, проверить хеш, прочитать только материалы внутри wheel, зафиксировать реально найденные контракты/CLI и создать preset editorial согласно плану.
3. Запустить crawler и сверить discovery с sitemap, категориями, пагинацией и внутренними ссылками; вручную подтвердить body selector по HTML разных шаблонов. Заполнить source-inventory и source-taxonomy.
4. Получить бинарные LFS-файлы. Сопоставить только реально используемые изображения, скачать отсутствующие внешние media, зафиксировать URL, redirect, MIME, OID/SHA-256 и статьи.
5. После утверждения правил ID/slug и проверки контрольной выборки реализовать идемпотентный converter; перенести статьи, структуру и ссылки. Неразрешённое оставить в отчётах, не угадывать.
6. Запустить независимую проверку, AFCMS validate/check/build/preview с одним фиксированным UTC timestamp и подтвердить отсутствие изменений дизайна.

## Ограничения этого запуска

Субагентный механизм в доступных инструментах этой сессии отсутствует, поэтому никто фактически не запускался как subagent. Вместо этого подготовлены отдельные задания для ролей инвентаризации, аудита изображений и независимой проверки; не считать их выполненной делегацией или выполненной проверкой.
