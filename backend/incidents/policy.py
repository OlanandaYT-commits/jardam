"""Политика видимости — ЕДИНСТВЕННОЕ место, где решается, что видит роль.

Гражданин никогда не получает скрытые категории и точные координаты.
Ведомство и админ видят всё без фаззинга.
"""

import hashlib
import math

from .models import Incident

# Категории, которые не показываются публично никогда
HIDDEN_FROM_PUBLIC = {
    Incident.Category.SOS,
    Incident.Category.CRIME_VIOLENT,
}

PRIVILEGED_ROLES = {"agency", "admin"}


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
    """Фильтр на уровне БД: скрытые категории не покидают сервер."""
    if is_privileged(role):
        return queryset
    return queryset.filter(
        visibility=Incident.Visibility.PUBLIC,
    ).exclude(category__in=HIDDEN_FROM_PUBLIC)


def own_sos(user):
    """SOS самого пользователя — только чтобы отдать ему статус сигнала.

    Скрытая категория остаётся скрытой: сам инцидент (точка, описание) наружу
    не отдаётся, а чужие сигналы сюда не попадают.
    """
    return Incident.objects.filter(category=Incident.Category.SOS, created_by=user)


def display_point(incident: Incident, role: str) -> tuple[float, float]:
    """Точка для ответа: гражданину — детерминированно сдвинутая (фаззинг)."""
    lon, lat = incident.location.x, incident.location.y
    if is_privileged(role):
        return lon, lat

    digest = hashlib.sha256(str(incident.id).encode()).digest()
    angle = (digest[0] / 255.0) * 2 * math.pi
    distance = (digest[1] / 255.0) * max(50, incident.public_radius_m)

    dlat = distance * math.cos(angle) / 111_320.0
    dlon = distance * math.sin(angle) / (
        111_320.0 * max(0.2, math.cos(math.radians(lat)))
    )
    return lon + dlon, lat + dlat


def max_fuzz_m(incident: Incident) -> int:
    """На сколько метров display_point может уйти от точной точки."""
    return max(50, incident.public_radius_m)


def distance_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Расстояние по сфере (гаверсинус), метры."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
