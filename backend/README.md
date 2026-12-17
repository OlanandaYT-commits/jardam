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

## Деплой на Vercel

Живой сайт работает на Vercel из ветки `main`: <https://jardam-eight.vercel.app>. Подробная инструкция — [`docs/VERCEL.md`](../docs/VERCEL.md).

Сайт и API собираются одним контейнером из `Dockerfile.vercel` в корне репозитория: `node:24-slim` собирает `web/`, затем `python:3.14-slim` ставит `gdal-bin`, `libproj-dev`, `binutils` и зависимости Python. При старте контейнера `backend/start-vercel.sh` выполняет `migrate`, `flushexpiredtokens`, `seed_demo` и запускает gunicorn на порту 80.

Проект в Vercel — `jardam`, пресет Container, регион `fra1`. База — Neon из Vercel Marketplace (PostgreSQL + PostGIS): расширение включает Django при миграциях. Интеграция сама добавляет `DATABASE_URL` и переменные `PG*`; вручную их не задавать.

**Переменные окружения проекта (Production и Preview):**

| Переменная | Значение |
|---|---|
| `SECRET_KEY` | длинная случайная строка, Sensitive |
| `DEMO_LOGIN_CODE` | свой код, не короче 6 цифр, Sensitive |
| `DB_SSLMODE` | `require` |
| `ALLOWED_HOSTS` | `.vercel.app` |
| `PORT` | `80` |

`DEBUG=False`, `NUM_PROXIES=1` и `WEB_DIST` уже заданы в образе. Код входа записывается в пользователей при их создании: смена `DEMO_LOGIN_CODE` позже их пароли не меняет.

Проверка: `curl -s https://jardam-eight.vercel.app/api/v1/health/` → `{"status":"ok","db":true}`.

Ограничения демо: код входа общий для всех, включая `admin`, поэтому не раздавайте его посторонним.
Контейнер без трафика может отвечать медленнее (холодный старт).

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
`access` живёт 60 минут, `refresh` 7 дней (`JWT_ACCESS_MINUTES`, `JWT_REFRESH_DAYS`).
Новый `access` берётся через `POST /api/v1/auth/refresh/ {refresh}`.
Выход: `POST /api/v1/auth/logout/ {refresh}` — этот `refresh` перестаёт действовать.

## Аккаунты

- **Жители** регистрируются сами и задают личный пароль (не короче 8 символов, не только цифры).
- **Службы** не регистрируются: администратор заводит их в `/admin/` → Users → Add,
  с ролью «Ведомство» и своей службой в поле agency.
- Демо-пользователи из `seed_demo` входят по общему `DEMO_LOGIN_CODE`.

Смены и восстановления пароля пока нет: пароль меняет администратор в `/admin/`.

## Основные эндпоинты

```
POST /api/v1/auth/register/        {phone, password, display_name}   # только жители
POST /api/v1/auth/login/           {phone, code}        # code = пароль
POST /api/v1/auth/refresh/         {refresh}
POST /api/v1/auth/logout/          {refresh}
GET  /api/v1/auth/me/
GET  /api/v1/health/               # API и БД живы?

GET  /api/v1/incidents/            ?bbox=&from=&to=&since=&categories=&status=&limit=
                                   ?lat=&lon=&radius_m=   # «рядом со мной», 100–50000 м
GET  /api/v1/incidents/{id}/
POST /api/v1/incidents/create/     {category, title, description, lat, lon, severity, occurred_at}  # только службы
POST /api/v1/reports/              {category, lat, lon, accuracy_m}   # автосклейка + сигнал службам
                                   {..., incident_id}     # «я тоже вижу» существующий
POST /api/v1/sos/                  {lat, lon, silent, device_info}
GET  /api/v1/sos/mine/             # статус своего SOS за сутки: sent|accepted|in_progress|closed

GET  /api/v1/alerts/               ?lat=&lon=   # только те, чья зона накрывает точку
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

Кому уходит сигнал по категории, задано в `agencies/routing.py`: пожар → пожарная + скорая, ДТП → полиция + скорая и т. д.
Берётся ближайшая служба нужного типа (сначала в зоне ответственности). Наряд не отправляется: создаётся `Dispatch` со SLA, подтверждает оператор.

### Что видит житель

Публичная точка сдвинута (с `SECRET_KEY`) и привязана к сетке 100 м: по ответу точную не восстановить.
Смена `SECRET_KEY` переставит публичные точки. Сообщения жителей склеиваются только с тем, что им видно,
и один человек увеличивает `report_count` инцидента один раз.

### Лимиты запросов

Чтобы один человек не завалил пульт спамом, запись ограничена (ответ `429` с заголовком `Retry-After`):

| Что | Лимит по умолчанию | Переменная в `.env` | Считается по |
|---|---|---|---|
| `auth/login/`, `auth/register/` | 20 в минуту | `THROTTLE_AUTH` | IP |
| `reports/`, `incidents/create/` | 10 в минуту | `THROTTLE_REPORTS` | пользователю |
| `sos/` | 5 в минуту | `THROTTLE_SOS` | пользователю |
| `auth/refresh/`, `auth/logout/` | 60 в минуту | `THROTTLE_REFRESH` | IP или пользователю |
| всё остальное | по 300 в минуту | `THROTTLE_ANON`, `THROTTLE_USER` | IP / пользователю |

Перебор пароля: после 10 неудач на один аккаунт с одного адреса (или 100 со всех) вход закрыт на 15 минут.
Вход в `/admin/` — 10 неудач с адреса.

Счётчики хранятся в памяти процесса. На демо это нормально. Если запустить несколько процессов (gunicorn с воркерами), нужен общий кэш (Redis).
За прокси (nginx) все клиенты будут с одного IP, так что вход для всех упрётся в общий лимит: тогда задайте в `.env` `NUM_PROXIES=1`.
В тестах лимиты выключены, их проверяет отдельный `ThrottleTests`.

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
agencies/          Agency, Dispatch, пульт, routing (кому уходит сигнал)
alerts/            Alert, Subscription
audit/             AuditLog
```

Подробные правила для контрибьюторов и ИИ — в `AGENTS.md`.
