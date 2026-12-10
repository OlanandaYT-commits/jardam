"""Маршрутизация сигнала: какой службе уходит инцидент.

Наряд НЕ отправляется автоматически (инвариант 3). Создаётся только Dispatch
со SLA: сигнал в очередь оператора нужной службы, подтверждает человек.
"""

from django.contrib.gis.db.models.functions import Distance

from incidents.models import Incident

from .models import Agency, Dispatch

C = Incident.Category
T = Agency.Type

# Какие службы получают сигнал по категории
CATEGORY_AGENCIES: dict[str, list[str]] = {
    C.FIRE: [T.FIRE, T.AMBULANCE],
    C.FLOOD: [T.RESCUE, T.UTILITY],
    C.ACCIDENT: [T.POLICE, T.AMBULANCE],
    C.STORM: [T.RESCUE, T.UTILITY],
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
            incident=incident, agency=agency
        )
        if was_created:
            created.append(dispatch)
    return created
