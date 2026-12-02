# Сайт AFCMS

`site.yml` задаёт настройки сайта библиотеки. Материалы и навигация находятся в `content/` и `data/`. Инструкции и отчёты о переносе собраны в [документации миграции](migration/README.md).

Чтобы добавить кнопку партнёра на главную, укажите название и ссылку в `data/partners.yml`. Если есть баннер, положите его в `assets/images/partners/` и укажите имя файла в поле `image`.

Для установки используйте Python 3.12 и закреплённую версию AFCMS из `afcms-version.txt`. Один установщик проверяет wheel и в рабочей копии, и в CI.

```sh
PYTHON=python3.12 bash migration/tools/install_afcms.sh
bash migration/tools/check_site.sh
.venv/bin/afcms preview
```

Для GitHub Pages откройте Settings → Pages и выберите GitHub Actions в качестве источника.
При использовании домена репозитория укажите его URL с префиксом в `site.base_url`.
Для собственного домена владелец настраивает DNS, подтверждает Custom domain и включает HTTPS в GitHub.
Запуски по расписанию проверяют актуальные границы публикаций в UTC примерно каждые 15 минут. GitHub может задержать запуск.
