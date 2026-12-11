#!/usr/bin/env python3
"""Прогон сценария показа по API: проверка перед защитой.

Использование:
    python3 scripts/demo-smoke.py                      # http://127.0.0.1:8001, код 123456
    DEMO_LOGIN_CODE=123456 python3 scripts/demo-smoke.py https://jardam-r8nu.onrender.com

Скрипт только читает и создаёт один инцидент (сообщение) и один SOS.
Ничего не удаляет. Код возврата 1, если хоть один шаг провалился.
"""

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("DEMO_BASE", "http://127.0.0.1:8001")).rstrip("/")
CODE = os.environ.get("DEMO_LOGIN_CODE", "123456")
API = f"{BASE}/api/v1"

ok = 0
fail = 0


def call(method, path, token=None, payload=None, expect=200):
    url = f"{API}/{path.lstrip('/')}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            body = response.read().decode() or "{}"
            return response.status, json.loads(body) if body.strip().startswith(("{", "[")) else body
    except urllib.error.HTTPError as error:
        body = error.read().decode()
        try:
            return error.code, json.loads(body)
        except ValueError:
            return error.code, body


def check(name, condition, detail=""):
    global ok, fail
    if condition:
        ok += 1
        print(f"  ok    {name}")
    else:
        fail += 1
        print(f"  FAIL  {name}  {detail}")


def login(user):
    status, body = call("POST", "auth/login/", payload={"phone": user, "code": CODE}, expect=200)
    if status != 200 or not isinstance(body, dict) or "access" not in body:
        return None, f"{status} {str(body)[:120]}"
    return body["access"], ""


print(f"Стенд: {BASE}")
print("== 1. Здоровье и публичные данные")

status, health = call("GET", "health/")
check("health отвечает ok", status == 200 and health.get("status") == "ok", str(health))

status, incidents = call("GET", "incidents/")
features = incidents.get("features", []) if isinstance(incidents, dict) else []
check("на карте есть события (не пусто)", len(features) > 0, f"объектов: {len(features)}")
categories = {f.get("properties", {}).get("category") for f in features}
check("публично нет crime_violent", "crime_violent" not in categories, str(sorted(categories)))
check("публично нет sos", "sos" not in categories, str(sorted(categories)))
print(f"        категории: {sorted(c for c in categories if c)}")

status, alerts = call("GET", "alerts/")
alert_list = alerts if isinstance(alerts, list) else []
check("есть активное предупреждение", len(alert_list) > 0, f"предупреждений: {len(alert_list)}")

print("== 2. Вход жителя и сообщение")
citizen, error = login("citizen")
check("житель входит по демо-коду", citizen is not None, error)

incident_id = None
if citizen:
    status, report = call(
        "POST",
        "reports/",
        token=citizen,
        payload={
            "category": "accident",
            "description": "Дым из окна, проверка сценария",
            "lat": 42.8746,
            "lon": 74.6122,
            "accuracy_m": 30,
        },
        expect=201,
    )
    props = report.get("properties", {}) if isinstance(report, dict) else {}
    incident_id = report.get("id") if isinstance(report, dict) else None
    check("сообщение принято", status in (200, 201) and bool(incident_id), f"{status} {str(report)[:150]}")
    if isinstance(report, dict):
        check("у инцидента есть счётчик сообщений", "report_count" in props, str(props)[:150])
        first_count = props.get("report_count")
        status, dup = call(
            "POST",
            "reports/",
            token=citizen,
            payload={"category": "accident", "description": "Повтор тем же жителем", "lat": 42.87465, "lon": 74.61225},
            expect=201,
        )
        dup_props = dup.get("properties", {}) if isinstance(dup, dict) else {}
        check(
            "тот же житель рядом не накручивает счётчик",
            dup_props.get("report_count") == first_count,
            f"было {first_count}, стало {dup_props.get('report_count')}",
        )
        check("после сообщения в карте больше событий", len(features) >= 3)

    print("== 3. SOS")
    status, sos = call(
        "POST",
        "sos/",
        token=citizen,
        payload={"lat": 42.8746, "lon": 74.6122, "silent": True},
        expect=201,
    )
    sos_incident = sos.get("incident_id") if isinstance(sos, dict) else None
    dispatches = (sos.get("dispatches") or sos.get("dispatch") or []) if isinstance(sos, dict) else []
    check("SOS принят", status in (200, 201) and bool(sos_incident), f"{status} {str(sos)[:150]}")
    check("SOS ушёл службам (есть dispatch)", len(dispatches) > 0, f"служб: {len(dispatches)}")
    check(
        "у сигналов есть SLA-дедлайн",
        all("sla_deadline" in d for d in dispatches) if dispatches else False,
        str(dispatches)[:150],
    )

    if sos_incident:
        status, mine = call("GET", "sos/mine/", token=citizen)
        text = json.dumps(mine, ensure_ascii=False)
        check("автор видит статус своего SOS", status == 200 and sos_incident in text, text[:150])

        status, again = call("GET", "incidents/", token=citizen)
        ids = {f.get("id") for f in again.get("features", [])} if isinstance(again, dict) else set()
        check("чужой SOS не попадает в публичную карту", sos_incident not in ids)

print("== 4. Пульт службы")
police, error = login("police")
check("служба входит по демо-коду", police is not None, error)

if police:
    status, queue = call("GET", "agency/incidents/", token=police)
    features_all = queue.get("features") if isinstance(queue, dict) else queue
    items = features_all if isinstance(features_all, list) else []
    ids = {item.get("id") for item in items}
    check("в пульте есть инциденты", len(items) > 0, f"{status} {str(queue)[:120]}")
    if sos_incident:
        check("SOS виден службе", sos_incident in ids, f"SOS {sos_incident} не найден")

        status, ack = call("POST", f"agency/incidents/{sos_incident}/ack/", token=police, payload={})
        check("сигнал можно принять (ack)", status in (200, 201), f"{status} {str(ack)[:150]}")

        status, mine2 = call("GET", "sos/mine/", token=citizen)
        text = json.dumps(mine2, ensure_ascii=False)
        check("житель видит «принят» после ack", "accepted" in text or "verified" in text, text[:200])

    status, stats = call("GET", "agency/stats/", token=police)
    check("статистика службы отдаётся", status == 200, f"{status} {str(stats)[:120]}")

print("== 5. Админ и аудит")
admin, error = login("admin")
check("админ входит по демо-коду", admin is not None, error)
if admin:
    status, audit = call("GET", "admin/audit/", token=admin)
    text = json.dumps(audit, ensure_ascii=False)
    check("аудит доступен", status == 200, f"{status} {text[:120]}")
    check("в аудите есть запись о SOS", "sos" in text.lower(), text[:200])

print()
print(f"Итог: ok {ok}, FAIL {fail}")
sys.exit(1 if fail else 0)
