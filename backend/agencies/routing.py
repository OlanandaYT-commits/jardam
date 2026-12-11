"""Маршрутизация сигнала: какой службе уходит инцидент.

Наряд НЕ отправляется автоматически (инвариант 3). Создаётся только Dispatch
со SLA: сигнал в очередь оператора нужной службы, подтверждает человек.
"""

from datetime import timedelta

from django.contrib.gis.db.models.functions import Distance
from django.utils import timezone

from incidents.models import Incident

from .models import Agency, Dispatch

C = Incident.Category
T = Agency.Type

# Норматив реакции по категории, минуты. Один общий SLA в 60 секунд делал
# просроченным любой сигнал через минуту — и в жизни, и на показе.
SLA_MINUTES: dict[str, int] = {
    C.SOS: 5,
    C.FIRE: 5,
    C.GAS_LEAK: 5,
    C.QUAKE: 10,
    C.CRIME_VIOLENT: 5,
    C.MEDICAL: 10,
    C.ACCIDENT: 10,
    C.MUDFLOW: 15,
    C.CRIME_PROPERTY: 30,
    C.FLOOD: 30,
    C.OTHER: 30,
}
DEFAULT_SLA_MINUTES = 15


def sla_deadline_for(category: str):
    """Дедлайн реакции для сигнала этой категории."""
    return timezone.now() + timedelta(minutes=SLA_MINUTES.get(category, DEFAULT_SLA_MINUTES))


# Какие службы получают сигнал по категории
CATEGORY_AGENCIES: dict[str, list[str]] = {
    C.FIRE: [T.FIRE, T.AMBULANCE],
    C.FLOOD: [T.RESCUE, T.UTILITY],
    C.ACCIDENT: [T.POLICE, T.AMBULANCE],
    C.QUAKE: [T.RESCUE, T.AMBULANCE],
    C.MUDFLOW: [T.RESCUE, T.UTILITY],
    C.GAS_LEAK: [T.UTILITY, T.FIRE],
    C.MEDICAL: [T.AMBULANCE],
    C.CRIME_VIOLENT: [T.POLICE, T.AMBULANCE],
    C.CRIME_PROPERTY: [T.POLICE],
    C.OTHER: [T.RESCUE],
}


def nearest_agency(agency_type: str, point) -> Agency | None:
    """Ближайшая служба типа; сначала в зоне ответственности, иначе просто ближайшая."""
    candidates = list(
        Agency.objects.filter(type=agency_type)
        .annotate(distance=Distance("center", point))
        .order_by("distance")[:5]
    )
    for agency in candidates:
        if agency.distance.m <= agency.jurisdiction_radius_m:
            return agency
    return candidates[0] if candidates else None


def ensure_dispatches(incident: Incident) -> list[Dispatch]:
    """Идемпотентно: если сигнал уже разослан, ничего не делает."""
    if incident.category == C.SOS or incident.dispatches.exists():
        return []

    created = []
    for agency_type in CATEGORY_AGENCIES.get(incident.category, []):
        agency = nearest_agency(agency_type, incident.location)
        if agency is None:
            continue
        dispatch, was_created = Dispatch.objects.get_or_create(
            incident=incident,
            agency=agency,
            defaults={"sla_deadline": sla_deadline_for(incident.category)},
        )
        if was_created:
            created.append(dispatch)
    return created
