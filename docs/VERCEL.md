# Деплой на Vercel

Живой сайт: <https://jardam-eight.vercel.app>.
Сайт и API работают одним контейнером из ветки `main`; база — Neon (PostgreSQL + PostGIS), подключённая через Vercel Marketplace.

## Что в репозитории

- `Dockerfile.vercel` — сборка в два этапа: `node:24-slim` собирает `web/` (Vite), затем `python:3.14-slim` ставит `gdal-bin`, `libproj-dev`, `binutils` и зависимости бэкенда. Собранный сайт лежит в `/app/web-dist` (`WEB_DIST`).
- `backend/start-vercel.sh` — команда запуска контейнера: `migrate`, `flushexpiredtokens`, `seed_demo` (вывод скрыт: код входа не должен попадать в логи) и gunicorn на порту `${PORT:-80}` (1 процесс, 8 потоков — счётчики лимитов живут в памяти процесса).
- `render.yaml`, `Dockerfile.render`, `backend/start-render.sh` — запасной вариант на Render; пока не удалять (см. «Откат»).

## Проект в Vercel

| Параметр | Значение |
|---|---|
| Проект | `jardam` |
| Пресет | Container |
| Регион | `fra1` (Франкфурт) |
| Production Branch | `main` |
| Репозиторий | `OlanandaYT-commits/jardam` |
| Домен | `jardam-eight.vercel.app` |

## Переменные окружения

Задаются в Project → Settings → Environment Variables для Production и Preview.

| Переменная | Значение |
|---|---|
| `DATABASE_URL`, `PGHOST`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`, `POSTGRES_*` | добавляет интеграция Neon из Vercel Marketplace; вручную не задавать |
| `SECRET_KEY` | длинная случайная строка, тип Sensitive |
| `DEMO_LOGIN_CODE` | код входа демо-пользователей, не короче 6 цифр, тип Sensitive |
| `DB_SSLMODE` | `require` |
| `ALLOWED_HOSTS` | `.vercel.app` |
| `PORT` | `80` |

`DEBUG=False`, `NUM_PROXIES=1`, `PYTHONUNBUFFERED=1`, `WEB_DIST=/app/web-dist` уже заданы в образе.
Код входа записывается в демо-пользователей при их создании: смена `DEMO_LOGIN_CODE` позже их пароли не меняет.
Neon добавляет ещё `AWS_*` и `NEON_AI_*` — наш код их не использует.

## База

Neon Free во Франкфурте. Расширение PostGIS включает сам Django при миграциях.
Миграции с чисткой данных (`accounts/0003`, `alerts/0003`–`0005`) срабатывают только при `RENDER=true`, поэтому на Vercel данные не стирают.
`seed_demo` при каждом старте контейнера безопасно повторяется.

Данные с Render не переносились: после чисток 11–12.12 там оставались только демо-данные (3 события, 0 объявлений), а Neon создаёт такие же через `seed_demo`.
Фото лежат в базе (`ReportPhoto.image`), отдельное хранилище не нужно.

## Как выложить

1. Проверки пройдены локально (`scripts/check.sh`).
2. Релизный PR `develop → main` слит владельцем.
3. Vercel сам собирает `Dockerfile.vercel` из `main` (обычно 1–2 минуты).
4. Проверить:

```bash
curl -s https://jardam-eight.vercel.app/api/v1/health/
```

```bash
DEMO_LOGIN_CODE=<код> python3 scripts/demo-smoke.py https://jardam-eight.vercel.app
```

Ожидается `{"status":"ok","db":true}` и `Итог: ok 24, FAIL 0` (число проверок может меняться вместе со скриптом).

## Особенности

- Вход по логину/паролю и SMS работает как раньше; лимиты в одном процессе gunicorn действуют.
- Файлы и фото в файловую систему не пишутся — только в БД.
- Контейнер без трафика может отвечать дольше (холодный старт); приложение на это рассчитано.

## Откат

Сервис Render (`https://jardam-r8nu.onrender.com`) и его база ещё несколько дней остаются рабочими.
Чтобы вернуться, достаточно поменять адрес по умолчанию в `mobile/lib/config.dart` и ссылки в документации обратно на Render; код `main` собирается и там, и там.
Удалять сервис или базу Render — только по решению владельца.
