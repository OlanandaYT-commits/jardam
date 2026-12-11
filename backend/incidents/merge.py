"""Склейка сырых reports в канонический incident."""

from datetime import timedelta

from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import Incident, Report

MERGE_RADIUS_M = 300
MERGE_WINDOW = timedelta(hours=2)
ACTIVE_STATUSES = (
    Incident.Status.NEW,
    Incident.Status.VERIFIED,
    Incident.Status.IN_PROGRESS,
)


def point_from_latlon(lat: float, lon: float) -> Point:
    return Point(float(lon), float(lat), srid=4326)


def find_matching_incident(
    category: str,
    point: Point,
    occurred_at=None,
    role: str = "citizen",
) -> Incident | None:
    """Ищем только среди того, что отправителю и так видно: ответ уходит ему."""
    occurred_at = occurred_at or timezone.now()
    since = occurred_at - MERGE_WINDOW
    # Долгий пожар остаётся тем же, пока о нём продолжают сообщать
    still_reported = Exists(Report.objects.filter(incident=OuterRef("pk"), created_at__gte=since))
    return (
        Incident.objects.visible_to(role)
        .filter(
            Q(occurred_at__gte=since) | still_reported,
            category=category,
            status__in=ACTIVE_STATUSES,
            location__dwithin=(point, D(m=MERGE_RADIUS_M)),
        )
        .order_by("-occurred_at")
        .first()
    )


@transaction.atomic
def attach_report(report, incident: Incident) -> Incident:
    """Ещё одно подтверждение инцидента. Один человек считается один раз."""
    # Блокируем строку: параллельные подтверждения не теряются и не задваиваются.
    incident = Incident.objects.select_for_update().get(pk=incident.pk)
    already_counted = report.user_id is not None and (
        incident.reports.filter(user_id=report.user_id).exclude(pk=report.pk).exists()
    )
    report.incident = incident
    report.save(update_fields=["incident"])
    if not already_counted:
        incident.report_count += 1
        incident.confidence = min(1.0, incident.confidence + 0.15)
        incident.save(update_fields=["report_count", "confidence", "updated_at"])
    return incident


def merge_report_into_incident(report, occurred_at=None, role: str = "citizen") -> Incident:
    """Привязывает report к найденному инциденту или создаёт новый."""
    if report.incident_id:
        return report.incident

    match = find_matching_incident(
        report.category, report.location, occurred_at=occurred_at, role=role
    )
    if match is not None:
        return attach_report(report, match)

    incident = Incident.objects.create(
        category=report.category,
        description=report.description,
        location=report.location,
        occurred_at=occurred_at or timezone.now(),
        created_by=report.user,
        report_count=1,
    )
    report.incident = incident
    report.save(update_fields=["incident"])
    return incident
