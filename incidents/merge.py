"""Склейка сырых reports в канонический incident."""

from datetime import timedelta

from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from django.utils import timezone

from .models import Incident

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
) -> Incident | None:
    occurred_at = occurred_at or timezone.now()
    return (
        Incident.objects.filter(
            category=category,
            status__in=ACTIVE_STATUSES,
            occurred_at__gte=occurred_at - MERGE_WINDOW,
            location__dwithin=(point, D(m=MERGE_RADIUS_M)),
        )
        .order_by("-occurred_at")
        .first()
    )


def merge_report_into_incident(report, occurred_at=None) -> Incident:
    """Привязывает report к найденному инциденту или создаёт новый."""
    if report.incident_id:
        return report.incident

    match = find_matching_incident(
        report.category, report.location, occurred_at=occurred_at
    )
    if match is not None:
        match.report_count = match.report_count + 1
        match.confidence = min(1.0, match.confidence + 0.15)
        match.save(update_fields=["report_count", "confidence", "updated_at"])
        report.incident = match
        report.save(update_fields=["incident"])
        return match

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
