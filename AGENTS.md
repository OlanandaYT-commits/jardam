# AGENTS.md — jardam (карта ЧС + панель служб)

> Инструкции для ИИ-агентов и контрибьюторов. Читать перед любой правкой.

## Суть продукта

Это **система оповещения + диспетчеризации**, а не «карта с точками».

- **Публичная часть (гражданин):** сообщить о событии, увидеть события рядом, получить предупреждение, нажать SOS.
- **Пульт (ведомство):** получить сигнал, подтвердить (ack), сменить статус, отследить SLA, закрыть.
- **Общее:** API и модель данных. Права доступа и видимость — разные.

## Структура репозитория

Монорепозиторий: `backend/` (Django), `web/` (фронтенд), `mobile/` (приложение), `docs/` (`openapi.json`).
Пути ниже, если не сказано иное, указаны относительно `backend/`.
Правку в одной части не смешивайте с правкой в другой: отдельная ветка `backend/…`, `web/…` или `mobile/…` и отдельный PR в `develop`.
Перед правкой веба прочитайте [`web/README.md`](web/README.md): где что лежит и что легко сломать.

## Выкладка и проверки

- **Живой сайт собирается из ветки `infra/render`** (Render, `Dockerfile.render`, `render.yaml`). Слияние в `develop` его не обновляет.
- Отправка в `infra/render` — это выкладка: только по прямой просьбе владельца и только после пройденных проверок. Если проверить нечем (например, не запущен Docker), не отправлять и сказать об этом. Шаги — в `docs/RENDER.md`.
- GitHub Actions на этом аккаунте сейчас не запускается. Проверять локально: тесты бэкенда, свежесть `docs/openapi.json`, `npm run build` в `web/`.

## Стек

- Python 3.14 (venv `backend/.venv`, Docker-образ `python:3.14-slim`), Django 6.1.4, DRF, SimpleJWT, drf-spectacular.
- GeoDjango + PostGIS (`geography` Point/Polygon, SRID 4326).
- БД: PostgreSQL + PostGIS `rescue` (локально `127.0.0.1:5432`) или docker-compose для команды.
- Язык/время: `ru-ru`, `Asia/Bishkek` (город демо — Бишкек, Кыргызстан), `USE_TZ=True`.

## Команды

```bash
cd backend

# запуск (8000 часто занят другим проектом)
.venv/bin/python manage.py runserver 8001

# миграции
.venv/bin/python manage.py makemigrations
.venv/bin/python manage.py migrate

# демо-данные
.venv/bin/python manage.py seed_demo

# тесты
.venv/bin/python manage.py test

# обновить контракт API после изменения эндпоинтов
.venv/bin/python manage.py spectacular --file ../docs/openapi.json --format openapi-json

# админка:  /admin/     API docs:  /api/docs/
```

```bash
cd web
npm ci
npm run gen:api   # типы из docs/openapi.json
npm run build     # проверка типов и сборка
```

## Архитектура (приложения)

- `accounts` — кастомный `User` (`role`: citizen | agency | admin, phone, trust_score, is_verified). `AUTH_USER_MODEL` задан; менять до данных осторожно.
- `incidents` — `Incident`, `Report`, автосклейка report → incident.
- `agencies` — `Agency`, `Dispatch`, очередь / SLA / ack.
- `alerts` — официальные предупреждения и подписки.
- `audit` — журнал действий операторов.

## Критические инварианты (не ломать)

1. **Видимость только на сервере.** Матрица «категория × роль» живёт в одном месте — `incidents/policy.py`, доступ через `Incident.objects.visible_to(role)`. Скрытые категории (`sos`, `crime_violent`) никогда не отдаются гражданину.
   Единственное исключение: автор SOS видит **только статус своего сигнала** (`GET /api/v1/sos/mine/`, `policy.own_sos`) — состояние и название принявшей службы, без точки и описания. Не расширять.
2. **Публично — не точная точка, а фаззинг.** Отдаём точку, «прищёлкнутую» к сетке ~100 м, и `public_radius_m`. Точные координаты — только ведомству/админу.
3. **Никакого авто-диспетча нарядов.** SOS/репорт → сигнал в очередь оператору + `Dispatch` с SLA. Подтверждает человек.
4. **Дедупликация.** Новый `Report` склеивается в канонический `Incident` по пространству (300 м) + времени (2 ч) + категории.
5. **Аудит.** Каждое действие оператора пишется в `AuditLog`.
6. **Секреты не хардкодить.** Использовать `backend/.env` (см. `backend/.env.example`).

## API-конвенции

- Всё под `/api/v1/...`.
- Список инцидентов — **GeoJSON FeatureCollection** (`bbox`, `from`/`to`, `categories`, `status`, `since`).
- Роли через JWT; опасные действия — `require_role`.
- Ошибки — стандарт DRF; схема — `drf-spectacular` (`/api/schema/`).
- Контракт для web/mobile — `docs/openapi.json`. Меняете API — обновляете файл в том же PR (CI проверяет).

## Гео

- `PointField(geography=True, srid=4326)`, индексы GiST.
- «Рядом» — `ST_DWithin` / `Distance` через GeoDjango.

## Что НЕ делать в MVP

- Реальный OTP / FCM / изохроны по дорогам / офлайн / SMS / интеграция с 112 / авто-отправка нарядов.
- Клиентскую фильтрацию скрытых категорий.
