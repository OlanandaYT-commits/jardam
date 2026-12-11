"""Политика видимости — ЕДИНСТВЕННОЕ место, где решается, что видит роль.

Гражданин никогда не получает скрытые категории и точные координаты.
Ведомство и админ видят всё без фаззинга.
"""

import math

from django.utils.crypto import salted_hmac

from .models import Incident

# Категории, которые не показываются публично никогда
HIDDEN_FROM_PUBLIC = {
    Incident.Category.SOS,
    Incident.Category.CRIME_VIOLENT,
}

# Закрытое жителю уже не нужно: на карте остаётся только то, что происходит сейчас
CLOSED_STATUSES = (Incident.Status.RESOLVED, Incident.Status.FALSE_ALARM)

PRIVILEGED_ROLES = {"agency", "admin"}

METERS_PER_DEGREE = 111_320.0
GRID_M = 100
SNAP_ERROR_M = 71  # половина диагонали ячейки


def is_privileged(role: str) -> bool:
    return role in PRIVILEGED_ROLES


def visible_categories(role: str) -> list[str]:
    if is_privileged(role):
        return [c for c, _ in Incident.Category.choices]
    return [
        c
        for c, _ in Incident.Category.choices
        if c not in HIDDEN_FROM_PUBLIC
    ]


def apply_visibility(queryset, role: str = "citizen"):
    """Фильтр на уровне БД: скрытые категории и закрытое не покидают сервер."""
    if is_privileged(role):
        return queryset
    return queryset.filter(
        visibility=Incident.Visibility.PUBLIC,
    ).exclude(category__in=HIDDEN_FROM_PUBLIC).exclude(status__in=CLOSED_STATUSES)


def own_sos(user):
    """SOS самого пользователя — только чтобы отдать ему статус сигнала.

    Скрытая категория остаётся скрытой: сам инцидент (точка, описание) наружу
    не отдаётся, а чужие сигналы сюда не попадают.
    """
    return Incident.objects.filter(category=Incident.Category.SOS, created_by=user)


def _meters_per_degree_lon(lat: float) -> float:
    return METERS_PER_DEGREE * max(0.2, math.cos(math.radians(lat)))


def _snap_to_grid(lon: float, lat: float) -> tuple[float, float]:
    """Центр ячейки сетки GRID_M: точнее неё публичный ответ не бывает."""
    lat_step = GRID_M / METERS_PER_DEGREE
    lat = round(lat / lat_step) * lat_step
    lon_step = GRID_M / _meters_per_degree_lon(lat)
    return round(lon / lon_step) * lon_step, lat


def display_point(incident: Incident, role: str) -> tuple[float, float]:
    """Точка для ответа: гражданину — сдвинутая и привязанная к сетке.

    Сдвиг считается с SECRET_KEY: по id и радиусу из ответа его не отменить.
    Он постоянен для инцидента, поэтому усреднение запросов ничего не даёт.
    """
    lon, lat = incident.location.x, incident.location.y
    if is_privileged(role):
        return lon, lat

    digest = salted_hmac("incidents.fuzz", str(incident.id), algorithm="sha256").digest()
    angle = int.from_bytes(digest[:2]) / 65535 * 2 * math.pi
    # Сдвиг вместе с привязкой не выходит за круг public_radius_m, который рисуют клиенты.
    limit = max(0.0, incident.public_radius_m - SNAP_ERROR_M)
    distance = int.from_bytes(digest[2:4]) / 65535 * limit

    lat_shifted = lat + distance * math.cos(angle) / METERS_PER_DEGREE
    lon_shifted = lon + distance * math.sin(angle) / _meters_per_degree_lon(lat)
    return _snap_to_grid(lon_shifted, lat_shifted)


def fuzz_margin_m(public_radius_m: int) -> int:
    """На сколько метров display_point может уйти от точной точки (с запасом)."""
    return max(GRID_M, public_radius_m)


def distance_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Расстояние по сфере (гаверсинус), метры."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
