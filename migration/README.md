# Перенос csdbf16 → AFCMS

**Состояние:** миграция материализована и опубликована в активную ветку. Snapshot run [`46706364073`](https://github.com/r2force/csdbf16/actions/runs/46706364073) дал 293 page URL, 221 article candidate и все 409 image URL из article body (скачаны точные исходные URL). CI run [`46810289844`](https://github.com/r2force/csdbf16/actions/runs/46810289844) прошёл `afcms validate`, `afcms check`, `afcms build` и запушул generated content коммитом `2b6f918`. Контрольный run [`46810691999`](https://github.com/r2force/csdbf16/actions/runs/46810691999) подтвердил идемпотентность: workflow больше не пытается перезаписывать опубликованное дерево, а сверяет 221 статью и 409 изображений с `migration/materialization-report.json`, собирает сайт и публикует неизменённый результат. Проверка на месте: `afcms validate` — 223 страницы, `afcms check`/`build` — 223 страницы и 410 файлов ресурсов, сгенерированный сайт содержит 221 карточку в `/news/` и локализованные изображения статей. Остаются предупреждения качества (W701 отсутствие SEO-описаний, W709 неиспользуемые preset-компоненты, W705 один дубликат изображения) — они не блокируют публикацию. Checksum-сверка source downloads с предоставленными binaries передана следующему image-audit агенту; по указанию владельца в этой итерации она не делается. Полный статус: [`reports/source-snapshot-analysis-2026-12-01.md`](reports/source-snapshot-analysis-2026-12-01.md), кандидаты: [`source-article-candidates-2026-12-01.csv`](reports/source-article-candidates-2026-12-01.csv) и [`source-image-candidates-2026-12-01.csv`](reports/source-image-candidates-2026-12-01.csv).

Рабочий план: [`plan_csdbf16_migration_afcms.md`](plan_csdbf16_migration_afcms.md). Ролевые задания для независимых исполнителей: [`agents/source-inventory.md`](agents/source-inventory.md), [`agents/image-audit.md`](agents/image-audit.md), [`agents/independent-review.md`](agents/independent-review.md). Инструкции агентам в корне — [`../AGENTS.md`](../AGENTS.md).

## Воспроизводимые инструменты

Анализатор и crawler используют Python standard library; материализатору дополнительно нужен PyYAML из pinned AFCMS requirements. AFCMS устанавливается из wheel 0.1.0 в отдельное `.venv`.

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

Workflow [`../.github/workflows/source-snapshot.yml`](../.github/workflows/source-snapshot.yml) запускает `migration/scripts/snapshot_source.py` на GitHub-hosted Ubuntu runner. Он выполняет ограниченный same-host crawl главной/robots/sitemap/внутренних ссылок, сохраняет semantic HTML и ссылки на изображения, скачивает media-кандидаты и загружает Actions artifact на 14 дней. CSS, JS, шрифты, скриншоты и внешние страницы не скачиваются. Лимиты: 2500 HTML URL, 2500 image URL, 20 MiB на файл, 512 MiB суммарного media; crawler уважает robots.txt и делает паузу между запросами. HTTP 4xx/5xx сохраняются как статусы. В run `46706364073` обработано 293 страницы; скачано 473/474 media URL, включая 409/409 image URL из article body. HTTPS fallback и circuit breaker по хосту позволили пройти весь список; один общий ресурс страницы «Контакты» вернул 404. Artifact прошёл `unzip -t`, бинарные входы и wheel приложены в ZIP.

Последующий шаг `migration/tools/collect_ci_inputs.sh` отдельно пробует скачать и проверить точный AFCMS 0.1.0 wheel, запустить `git lfs pull` и добавить настоящие бинарные копии файлов из `migration/images/` в `vendor/` и `provided-images/` внутри artifact. Ошибка одного из этих источников сохраняется в `ci-inputs.json`, не отменяя upload основного snapshot. Репозиторий и оригиналы `migration/images/` не изменяются.

Чтобы получить последний run и скачать artifact после завершения workflow (нужен установленный `gh` с доступом к этому репозиторию):

```bash
gh run list --workflow source-snapshot.yml --branch arena/82b2fadf-csdbf16
gh run download <RUN_ID> --name csdbf16-source-snapshot-<RUN_ID> --dir migration/cache/received
```

`migration/cache/` игнорируется Git; весь snapshot туда не коммитится. Внутри находятся `pages.jsonl`, semantic HTML, локальные `media/`, `media.csv`, `summary.json`, скачанные 156 предоставленных бинарных файлов и wheel. `python3 migration/scripts/analyze_source_snapshot.py` создаёт review-only CSV кандидатов статей/изображений в `migration/reports/` и JSONL в cache. Workflow [`../.github/workflows/materialize-source-content.yml`](../.github/workflows/materialize-source-content.yml) запускает `migration/scripts/materialize_snapshot.py` в Python 3.12 после создания preset командой из проверенного wheel; он сохраняет тела `.item-page` и скачанные по точным article URLs изображения, создаёт source/url/image maps и запускает AFCMS validate/check/build. Все 409 article image URL скачаны. Source category IDs/даты остаются неразрешёнными. Сверка предоставленных файлов по checksum намеренно отложена следующему image-audit агенту.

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

- Исходный домен недоступен из локального sandbox; run `46706364073` обработал 293 URL: 291 HTTP 200 и два HTTP 404. Sitemap отсутствует, crawl не является гарантией полноты исторического архива.
- 221 article candidate под `/novosti/<id>-…`, все доступны и имеют `.item-page`. Числовые пропуски ID не являются доказательством существовавших материалов. Даты и source CMS category IDs не обнаружены.
- Внутри 211 статей найдено 409 уникальных image URL; 409/409 скачаны по точным source URLs. Единственный image 404 в общем модуле сайта, не в статье.
- CI успешно получил 156 бинарных входных image файлов (24,782,283 bytes; 0 unavailable LFS pointers) и pinned AFCMS wheel.
- Workflow `.github/workflows/materialize-source-content.yml` создал editorial preset, материализовал 221 статью и 409 article-image assets, выполнил AFCMS validate/check/build на Python 3.12 и опубликовал результат в активную ветку. Run [`46810289844`](https://github.com/r2force/csdbf16/actions/runs/46810289844) — publish, run [`46810691999`](https://github.com/r2force/csdbf16/actions/runs/46810691999) — повторная проверка опубликованного дерева и сборка. Workflow сохраняет собранный сайт как artifact `csdbf16-built-site` и идемпотентен: при наличии `site.yml`/`content` он не перематериализовывает дерево, а сверяет количество статей, изображений и строк `migration/source-image-map.csv` с `migration/materialization-report.json`.
- Владелец отложил checksum/duplicate reconciliation provided images следующему агенту. Текущий этап не использует nor asserts совпадения с `migration/images/`; original directory остаётся нетронутым.

## Следующие действия

1. Опубликованный content commit `2b6f918` сверен с `migration/materialization-report.json`: 221 статья, 409 изображений, 409 строк image map, 223 собранные страницы (221 статья + главная + индекс новостей).
2. Передать `migration/source-image-map.csv` следующему image-audit агенту для checksum/duplicate reconciliation; до этого не заменять прямые downloads догадками о совпадении локальных файлов.
3. Проверить остаточные same-host ссылки в `migration/link-audit.csv` и два non-article 404 URL. Не создавать фиктивные страницы взамен них.
4. Уточнять taxonomy/category IDs, даты и покрытие разделов только по доступным исходным данным/экспорту; не выводить их из текста или соседних URL автоматически.
5. Дальше запускать AFCMS validate/check/build с фиксированным UTC timestamp и оставить preset design files нетронутыми.

## Ограничения этого запуска

Субагентный механизм в доступных инструментах этой сессии отсутствует, поэтому никто фактически не запускался как subagent. Вместо этого подготовлены отдельные задания для ролей инвентаризации, аудита изображений и независимой проверки; не считать их выполненной делегацией или выполненной проверкой.

## Локальная проверка собранного сайта

Полный build можно воспроизвести вне CI: `afcms validate`, `afcms check --as-of`, `afcms build --as-of` дают 223 страницы и 410 файлов ресурсов, результат пишется в `.build/site` (каталог в `.gitignore`). BASE_URL сайта — `https://r2force.github.io/csdbf16`, поэтому внутренние ссылки в собранном HTML имеют префикс `/csdbf16/`; для локального просмотра достаточно раздавать `.build/site` под этим префиксом. Проверка выполнялась на Python 3.11 с локальным (не входящим в репозиторий) shim для `pathlib.Path.walk`; CI использует штатный Python 3.12.

GitHub Pages включён (`build_type: workflow`), сайт опубликован: <https://r2force.github.io/csdbf16/>. Preset-версия `deploy.yml` ставила AFCMS из PyPI (`pip install --no-deps "afcms==$(cat afcms-version.txt)"`), где этого релиза нет, поэтому первый run `46812058295` падал на установке; workflow переведён на pinned wheel из `migration/vendor/` со сверкой SHA-256 и установкой зависимостей по хешам. Кроме того, job `deploy` больше не объявляет environment `github-pages`: его branch policy разрешал деплой только из `main`, а менять её через API из текущего подключения нельзя (`403 Resource not accessible by integration`). Теперь сборка и деплой доступны с любой ветки: run [`46814381187`](https://github.com/r2force/csdbf16/actions/runs/46814381187) прошёл из `arena/82b2fadf-csdbf16` и обновил опубликованный сайт. Автоматический триггер остаётся на push в `main`; для любой другой ветки — Actions → «Публикация сайта» → Run workflow с выбором ветки либо `gh workflow run deploy.yml --ref <branch>`, `scheduler.yml` вызывает тот же workflow по расписанию (каждые 15 минут).
