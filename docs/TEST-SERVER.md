# Тестовый сервер для мобилки

Стенд с демо-данными и полным API: чтобы проверять приложение, не трогая боевой
сайт и не засоряя его тестовыми сообщениями.

## Адрес

```
https://preferred-salon-vancouver-basin.trycloudflare.com
```

Это туннель к локальному стенду (`jardam-local`, порт 8001). Адрес **меняется
после перезагрузки машины или перезапуска туннеля**: если не отвечает,
запросите новый. Постоянный адрес — второй сервис на Render, см. конец файла.

Проверка, что стенд жив:

```bash
curl -s https://preferred-salon-vancouver-basin.trycloudflare.com/api/v1/health/
# {"status":"ok","db":true}
```

## Как подключить приложение

Базовый адрес задаётся при сборке; по умолчанию в коде — боевой сайт
(`mobile/lib/config.dart`):

```bash
flutter run --dart-define=API_URL=https://preferred-salon-vancouver-basin.trycloudflare.com
flutter build apk --debug --dart-define=API_URL=https://preferred-salon-vancouver-basin.trycloudflare.com
```

В эмуляторе Android, если стенд на той же машине — `http://10.0.2.2:8001`.

## Вход

Демо-код у всех — `123456`. Поле `phone` совпадает с логином:

| Кто | `phone` |
|---|---|
| житель | `citizen` |
| милиция | `police` |
| пожарные | `fire` |
| скорая | `ambulance` |
| админ | `admin` |

```bash
curl -s -X POST https://preferred-salon-vancouver-basin.trycloudflare.com/api/v1/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"phone":"citizen","code":"123456"}'
```

Ответ: `user`, `access`, `refresh`. Дальше — `Authorization: Bearer <access>`.

Регистрация жителя: `POST /api/v1/auth/register/`, тело
`{"phone": "+996700123456", "password": "<не короче 8 символов, не только цифры>"}`.
Аккаунты служб и админа регистрацией не создаются — только демо-кодом.

## Эндпоинты

Базовый префикс — `/api/v1/`.

| Что | Метод и путь | Доступ |
|---|---|---|
| здоровье | `GET /health/` | все |
| карта событий | `GET /incidents/?bbox=minLon,minLat,maxLon,maxLat` | все, GeoJSON |
| одно событие | `GET /incidents/<uuid>/` | все |
| сообщить о происшествии | `POST /reports/` | житель, токен |
| SOS | `POST /sos/` | житель, токен |
| мой SOS | `GET /sos/mine/` | житель, токен |
| предупреждения | `GET /alerts/` | все |
| подписка на предупреждения | `GET/POST /subscriptions/` | житель |
| вход | `POST /auth/login/` | все |
| регистрация | `POST /auth/register/` | все |
| профиль | `GET /auth/me/` | токен |
| обновить токен | `POST /auth/refresh/` | все |
| выход | `POST /auth/logout/` | токен |
| очередь службы | `GET /agency/incidents/` | служба |
| принять сигнал | `POST /agency/incidents/<uuid>/ack/` | служба |
| сменить статус | `POST /agency/incidents/<uuid>/status/` | служба |
| фото события для службы | `GET /agency/incidents/<uuid>/photos/` | служба |
| статистика службы | `GET /agency/stats/` | служба |
| решения админа | `PATCH /admin/incidents/<uuid>/` | админ |
| аудит | `GET /admin/audit/` | админ |

Полная схема — [`docs/openapi.json`](openapi.json), живая — `/api/schema/`.

### Что важно в API

- Сообщение о происшествии — `POST /reports/`, а не `/incidents/create/`:
  именно `/reports/` склеивает близкие сообщения в одно событие и принимает фото.
  Поля: `category`, `lat`, `lon`, `description`, `accuracy_m`, `incident_id`
  («я тоже вижу»), `photo` (только `multipart/form-data`, JPEG/PNG/WebP до 10 МБ).
- Ответ на `/reports/` — GeoJSON Feature; повторное сообщение рядом даёт то же событие.
- SOS возвращает ключ `dispatches` (массив сигналов службам), не `dispatch`.
- Скрытые от публики категории — `sos` и `crime_violent`; закрытые события
  (`resolved`, `false_alarm`) в публичную карту не попадают.
- Точные координаты публично не отдаются: сервер огрубляет их сеткой 100 м.
- SLA по категории: SOS, пожар и утечка газа 5 минут, скорая, ДТП и разрушения
  после толчков 10, сель 15, имущественное и подтопление 30.

## Демо-данные

На стенде 3 публичных события (пожар, ДТП, подтопление) и активное предупреждение.
Сбросить к исходному состоянию:

```bash
docker exec jardam-local python manage.py seed_demo --reset
```

## Если нужен постоянный адрес

Туннель живёт, пока запущена эта машина. Постоянный тестовый сервер — второй
сервис на Render из ветки `develop`:

1. Render → **New → Web Service** → репозиторий `jardam`, ветка `develop`.
2. Runtime — Docker, Dockerfile — `./Dockerfile.render`, план Free.
3. Переменные: `DATABASE_URL` (своя база), `SECRET_KEY`, `DEMO_LOGIN_CODE`
   (не короче 6 символов), `DEBUG=False`.
4. Health check — `/api/v1/health/`.

Демо-данные создаются сами при старте сервиса.
