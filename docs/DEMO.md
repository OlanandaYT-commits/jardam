# DEMO — сценарий показа (5–7 минут)

## 0. Подготовка

```bash
cd backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver 8001
```

Открыть `http://127.0.0.1:8001/api/docs/`.

## 1. Гражданин видит карту (1 мин)

1. Логин: `POST /api/v1/auth/login/` → `{"phone":"citizen","code":"0000"}`.
2. `GET /api/v1/incidents/` — GeoJSON: пожар, ДТП, подтопление.
3. Показать, что `crime_violent` и `sos` **отсутствуют**.
4. `GET /api/v1/incidents/?categories=crime_violent` — пусто (серверная фильтрация).

**Месседж:** приватность и скрытые категории — на сервере, не на клиенте.

## 2. Склейка сообщений (1 мин)

1. `POST /api/v1/reports/` с `{"category":"accident","lat":42.8766,"lon":74.6142}`.
2. Повторить с точкой в 30 метрах.
3. Оба ответа — **один и тот же `id`**, `report_count` растёт, `confidence` растёт.

**Месседж:** 50 сообщений об одном пожаре = один инцидент, а не 50.

## 3. SOS и диспетчеризация (2 мин)

1. `POST /api/v1/sos/` → `{"lat":42.8746,"lon":74.6122,"silent":true}`.
2. В ответе — `incident_id` и 3 `dispatch` с `sla_deadline`.
3. `GET /api/v1/incidents/` под citizen — SOS **не виден**.
4. Логин `police` / `fire` → `GET /api/v1/agency/incidents/` — SOS виден.
5. `POST /api/v1/agency/incidents/{id}/ack/` — статус `verified`, `ack_at` заполнен.
6. `GET /api/v1/agency/stats/` — счётчики и просрочки SLA.

**Месседж:** нет автоматической отправки наряда — только сигнал оператору и SLA.

## 4. Предупреждения и подписки (1 мин)

1. `GET /api/v1/alerts/` — официальное штормовое предупреждение.
2. `POST /api/v1/subscriptions/` — подписка на район.

## 5. Аудит (30 сек)

Логин `admin` → `GET /api/v1/admin/audit/` — видно `sos.created`, `incident.ack`, `incident.status`.

## Что говорить про ограничения

- Это фундамент для хакатона: без OTP/FCM/офлайн/SMS/интеграции с 112.
- Авто-отправка нарядов не строится без договора с ведомством.
- Дальше: реальные карты, мобильный клиент, CAP-фиды, маршрутизация по времени подъезда.
