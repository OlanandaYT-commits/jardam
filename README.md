# jardam — карта ЧС и панель служб

Система оповещения и диспетчеризации: граждане сообщают о происшествиях и жмут SOS, ведомства получают сигналы в пульт и подтверждают их.

Живой сайт: <https://jardam-eight.vercel.app>. Веб-разработчику начинать с [`web/README.md`](web/README.md).

## Структура

| Папка | Что внутри |
|---|---|
| `backend/` | Django + DRF + GeoDjango (PostGIS). API под `/api/v1/`. |
| `web/` | Фронтенд: панель ведомства и публичная карта. |
| `mobile/` | Мобильное приложение гражданина. |
| `docs/` | `openapi.json` (контракт API), [`DB.md`](docs/DB.md) (задачи по БД), [`DEMO.md`](docs/DEMO.md) (сценарий показа), [`VERCEL.md`](docs/VERCEL.md) (живой сайт), [`RENDER.md`](docs/RENDER.md) (запасной вариант). |

Правила для людей и ИИ-агентов: [`AGENTS.md`](AGENTS.md).

## Быстрый старт

```bash
docker compose up -d --build                                # PostGIS + API на http://localhost:8001
docker compose exec api python manage.py migrate            # таблицы (сами не создаются)
docker compose exec api python manage.py seed_demo          # демо-данные
```

Без Docker (нужен PostgreSQL с PostGIS и Python 3.14):

```bash
cd backend
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env     # необязательно, есть дефолты
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver 8001
```

Swagger: http://localhost:8001/api/docs/ · админка: http://localhost:8001/admin/

## Контракт API

Схема лежит в [`docs/openapi.json`](docs/openapi.json). Web и mobile генерируют клиент из неё, запросы руками не пишем.
После изменения API обновите схему и закоммитьте её вместе с кодом:

```bash
cd backend && python manage.py spectacular --file ../docs/openapi.json --format openapi-json
```

CI сверяет схему с кодом и падает, если файл устарел.

## Ветки

| Ветка | Назначение |
|---|---|
| `main` | Только то, что можно показать жюри. Вливаем через PR из `develop`. |
| `develop` | Интеграция. Сюда вливаются все фичи. |
| `infra/render` | Не используется. Живой сайт собирается из `main`, см. [`docs/RENDER.md`](docs/RENDER.md). |
| `backend/<фича>`, `web/<фича>`, `mobile/<фича>` | Короткие ветки на одну задачу, PR в `develop`. |
| `fix/<что>` | Багфикс, PR в `develop`. |
| `hotfix/<что>` | Срочный фикс `main` перед демо. |
| `docs/<что>` | Только документация, PR в `develop`. |
| `test/<что>` | Эксперименты, в `develop` не вливаются. |

Коммиты: `feat(backend): …`, `fix(mobile): …`, `chore(web): …`, `docs: …`.

## CI

> Сейчас GitHub Actions на этом аккаунте не запускается (`startup_failure`), поэтому всё проверяйте локально перед PR.

Каждая часть проверяется своим workflow, и он запускается только когда меняется её папка:

- `backend.yml`: PostGIS в сервисе, `check`, проверка миграций, тесты, проверка свежести `openapi.json`.
- `web.yml`: `npm ci`, `lint` / `test` / `build`, если есть `package.json`.
- `mobile.yml`: Flutter (`pubspec.yaml`) или React Native / Expo (`package.json`), определяется автоматически.
