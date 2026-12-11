import math

from django.contrib.gis.geos import Point
from django.db import transaction
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Incident, Report, ReportPhoto
from .photos import PHOTOS_PER_DAY, PHOTOS_WINDOW, prepare_photo
from .policy import display_point, visible_categories

DESCRIPTION_MAX = 2000


def feature_for(incident: Incident, role: str) -> dict:
    """GeoJSON Feature с учётом роли (фаззинг координат)."""
    lon, lat = display_point(incident, role)
    return {
        "type": "Feature",
        "id": str(incident.id),
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "category": incident.category,
            "category_label": incident.get_category_display(),
            "title": incident.title,
            "description": incident.description,
            "status": incident.status,
            "status_label": incident.get_status_display(),
            "severity": incident.severity,
            "visibility": (
                incident.visibility if role in {"agency", "admin"} else "public"
            ),
            "report_count": incident.report_count,
            "confidence": round(incident.confidence, 3),
            "public_radius_m": incident.public_radius_m,
            "occurred_at": incident.occurred_at.isoformat(),
            "updated_at": incident.updated_at.isoformat(),
        },
    }


class IncidentCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=Incident.Category.choices)
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, max_length=DESCRIPTION_MAX)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    severity = serializers.IntegerField(min_value=1, max_value=5, required=False, default=2)
    occurred_at = serializers.DateTimeField(required=False)

    def validate_category(self, value):
        if value == Incident.Category.SOS:
            raise serializers.ValidationError("Для SOS используйте /api/v1/sos/")
        return value

    def create(self, validated_data):
        user = self.context["request"].user
        point = Point(validated_data["lon"], validated_data["lat"], srid=4326)
        extra = {}
        if validated_data.get("occurred_at"):
            extra["occurred_at"] = validated_data["occurred_at"]
        incident = Incident.objects.create(
            category=validated_data["category"],
            title=validated_data.get("title", ""),
            description=validated_data.get("description", ""),
            severity=validated_data.get("severity", 2),
            location=point,
            created_by=user,
            **extra,
        )
        Report.objects.create(
            incident=incident,
            user=user,
            category=incident.category,
            description=incident.description,
            location=point,
        )
        from agencies.routing import ensure_dispatches

        ensure_dispatches(incident)
        return incident


@extend_schema_field(OpenApiTypes.BINARY)
class PhotoField(serializers.FileField):
    pass


class ReportCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=Incident.Category.choices)
    description = serializers.CharField(required=False, allow_blank=True, max_length=DESCRIPTION_MAX)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    accuracy_m = serializers.IntegerField(min_value=1, max_value=100000, required=False, default=50)
    incident_id = serializers.UUIDField(
        required=False,
        allow_null=True,
        help_text="«Я тоже вижу»: подтвердить существующий инцидент вместо поиска по месту",
    )
    photo = PhotoField(
        required=False,
        write_only=True,
        help_text="Фото (JPEG, PNG, WebP до 10 МБ), только в multipart/form-data. Видят только службы",
    )

    def validate_photo(self, value):
        since = timezone.now() - PHOTOS_WINDOW
        user = self.context["request"].user
        if ReportPhoto.objects.filter(report__user=user, created_at__gte=since).count() >= PHOTOS_PER_DAY:
            raise serializers.ValidationError("Слишком много фото за сутки. Отправьте сообщение без фото")
        return prepare_photo(value)

    def validate_category(self, value):
        from .views import role_of

        if value == Incident.Category.SOS:
            raise serializers.ValidationError("Для SOS используйте /api/v1/sos/")
        if value not in visible_categories(role_of(self.context["request"].user)):
            raise serializers.ValidationError(
                "Об этом не сообщают на общей карте: нажмите SOS или звоните 112"
            )
        return value

    def validate(self, attrs):
        incident_id = attrs.get("incident_id")
        if incident_id:
            from .merge import ACTIVE_STATUSES
            from .views import role_of

            role = role_of(self.context["request"].user)
            incident = (
                Incident.objects.visible_to(role)
                .filter(pk=incident_id, status__in=ACTIVE_STATUSES)
                .first()
            )
            if incident is None:
                raise serializers.ValidationError(
                    {"incident_id": "Инцидент не найден или уже закрыт"}
                )
            attrs["incident"] = incident
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        from agencies.routing import ensure_dispatches

        from .merge import attach_report, merge_report_into_incident
        from .views import role_of

        user = self.context["request"].user
        point = Point(validated_data["lon"], validated_data["lat"], srid=4326)
        report = Report.objects.create(
            category=validated_data["category"],
            description=validated_data.get("description", ""),
            location=point,
            accuracy_m=validated_data.get("accuracy_m", 50),
            user=user,
        )
        if validated_data.get("incident"):
            incident = attach_report(report, validated_data["incident"])
        else:
            incident = merge_report_into_incident(report, role=role_of(user))
        if validated_data.get("photo"):
            ReportPhoto.objects.create(report=report, **validated_data["photo"])
            incident.save(update_fields=["updated_at"])  # пульт увидит, что есть новое
        ensure_dispatches(incident)
        return incident


class SOSStatusSerializer(serializers.Serializer):
    """Что автор SOS узнаёт о своём сигнале. Без координат и описания."""

    incident_id = serializers.UUIDField()
    created_at = serializers.DateTimeField()
    state = serializers.ChoiceField(choices=["sent", "accepted", "in_progress", "closed"])
    accepted_by = serializers.CharField(allow_null=True, help_text="Служба, принявшая сигнал")
    accepted_at = serializers.DateTimeField(allow_null=True)


class SOSMineSerializer(serializers.Serializer):
    signal = SOSStatusSerializer(allow_null=True)


def sos_description(device_info: dict) -> str:
    """Что увидит оператор: точность места понятными словами.

    Остальное из device_info не сохраняем. И не отклоняем: SOS важнее формата.
    """
    accuracy = device_info.get("accuracy_m")
    if isinstance(accuracy, (int, float)) and math.isfinite(accuracy) and 0 <= accuracy < 1_000_000:
        return f"Точность места: около {round(accuracy)} м"
    return ""


def sos_status_for(incident: Incident) -> dict:
    accepted = (
        incident.dispatches.filter(ack_at__isnull=False)
        .select_related("agency")
        .order_by("ack_at")
        .first()
    )
    if incident.status in {Incident.Status.RESOLVED, Incident.Status.FALSE_ALARM}:
        state = "closed"
    elif incident.status == Incident.Status.IN_PROGRESS:
        state = "in_progress"
    elif accepted or incident.status == Incident.Status.VERIFIED:
        state = "accepted"
    else:
        state = "sent"
    return {
        "incident_id": incident.id,
        "created_at": incident.created_at,
        "state": state,
        "accepted_by": accepted.agency.name if accepted else None,
        "accepted_at": accepted.ack_at if accepted else None,
    }


class SOSSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    silent = serializers.BooleanField(required=False, default=False)
    device_info = serializers.DictField(required=False, default=dict)
