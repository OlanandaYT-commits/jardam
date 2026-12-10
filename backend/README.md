# jardam — карта ЧС и панель служб

Фундамент системы **оповещения + диспетчеризации**: граждане сообщают о происшествиях и видят их на карте,
ведомства получают сигналы в пульт и подтверждают их. Геоданные — PostGIS, API — Django REST Framework.

## Что уже есть

- Кастомный пользователь с ролями `citizen` / `agency` / `admin`.
- Инциденты и сырые сообщения (`Report`) с автосклейкой по 300 м / 2 ч / категории.
- Политика видимости на сервере: скрытые категории (`sos`, `crime_violent`) и точные координаты
  никогда не уходят гражданину (фаззинг точки).
- SOS: создаёт скрытый инцидент и `Dispatch` ближайшим 3 ведомствам с SLA 60 секунд.
- Пульт ведомства: очередь, `ack`, смена статуса, статистика и просрочки SLA.
- Официальные предупреждения (`Alert`) и подписки.
- Аудит действий операторов.
- Swagger: `/api/docs/`, схема: `/api/schema/`.
- Админка с картой (`GISModelAdmin`): `/admin/`.

## Быстрый старт (локально)

Требуется PostgreSQL с расширением PostGIS и Python 3.14.

```bash
cd backend   # из корня репозитория

# зависимости (уже стоят в .venv)
.venv/bin/python -m pip install -r requirements.txt

# .env (необязательно — есть дефолты)
cp .env.example .env

# миграции
.venv/bin/python manage.py migrate

# демо-данные (идемпотентно)
.venv/bin/python manage.py seed_demo

# запуск (8000 обычно занят — берём 8001)
.venv/bin/python manage.py runserver 8001
```

Проверка:

- `http://127.0.0.1:8001/api/docs/` — Swagger.
- `http://127.0.0.1:8001/admin/` — админка (нужен `createsuperuser`).
- `http://127.0.0.1:8001/api/v1/incidents/` — GeoJSON.

### Подготовка PostGIS (один раз)

```bash
psql -h 127.0.0.1 -U postgres -c "CREATE ROLE rescue LOGIN PASSWORD 'rescue';"
psql -h 127.0.0.1 -U postgres -c "CREATE DATABASE rescue OWNER rescue;"
psql -h 127.0.0.1 -U postgres -d rescue -c "CREATE EXTENSION IF NOT EXISTS postgis;"
```

> Для запуска тестов роли нужны права `CREATEDB` и `SUPERUSER` (создание расширения в тестовой БД):
> `ALTER ROLE rescue SUPERUSER CREATEDB;`

## Быстрый старт (Docker)

```bash
docker compose up --build
```

API будет на `http://127.0.0.1:8001/`, БД — в контейнере `db`.

## Демо-вход

`seed_demo` создаёт пользователей (пароль/код — `0000`):

| Логин | Роль | Ведомство |
|---|---|---|
| `citizen` | citizen | — |
| `police` | agency | Полиция |
| `fire` | agency | Пожарная |
| `ambulance` | agency | Скорая |
| `admin` | admin | — |

```bash
curl -s -X POST http://127.0.0.1:8001/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"phone":"police","code":"0000"}'
```

Дальше передавай `access` в заголовке `Authorization: Bearer <token>`.

## Основные эндпоинты

```
POST /api/v1/auth/register/        {phone, display_name}
POST /api/v1/auth/login/           {phone, code}
GET  /api/v1/auth/me/

GET  /api/v1/incidents/            ?bbox=&from=&to=&since=&categories=&status=&limit=
GET  /api/v1/incidents/{id}/
POST /api/v1/incidents/create/     {category, title, description, lat, lon, severity, occurred_at}
POST /api/v1/reports/              {category, lat, lon, accuracy_m}   # автосклейка
POST /api/v1/sos/                  {lat, lon, silent, device_info}

GET  /api/v1/alerts/
GET  /api/v1/subscriptions/
POST /api/v1/subscriptions/        {lat, lon, radius_m, categories[]}

# роль agency/admin
GET  /api/v1/agency/incidents/     ?status=&since=
POST /api/v1/agency/incidents/{id}/ack/
POST /api/v1/agency/incidents/{id}/status/   {status}
GET  /api/v1/agency/stats/
GET  /api/v1/agency/dispatches/

# роль admin
PATCH /api/v1/admin/incidents/{id}/   {status|visibility|lat,lon}
GET   /api/v1/admin/audit/
```

## Тесты

```bash
.venv/bin/python manage.py test --noinput
```

Покрыто главное: гражданин не видит скрытые категории, фаззинг координат, ведомство видит всё.

## Структура

```
jardam/            settings, urls, api_urls
accounts/          User(role), JWT-логин/регистрация
incidents/         Incident, Report, merge, policy видимости, API, seed_demo
agencies/          Agency, Dispatch, пульт
alerts/            Alert, Subscription
audit/             AuditLog
```

Подробные правила для контрибьюторов и ИИ — в `AGENTS.md`.
