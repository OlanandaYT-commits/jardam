import uuid

from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone


class IncidentQuerySet(models.QuerySet):
    """Единая точка входа для выборок с учётом роли."""

    def visible_to(self, role: str = "citizen"):
        from .policy import apply_visibility

        return apply_visibility(self, role)


class Incident(models.Model):
    """Каноническое происшествие (склеенное из reports)."""

    class Category(models.TextChoices):
        FIRE = "fire", "Пожар"
        FLOOD = "flood", "Подтопление"
        ACCIDENT = "accident", "ДТП"
        QUAKE = "quake", "Разрушения после толчков"
        MUDFLOW = "mudflow", "Сель или оползень"
        GAS_LEAK = "gas_leak", "Утечка газа"
        MEDICAL = "medical", "Медицина"
        CRIME_VIOLENT = "crime_violent", "Насильственное преступление"
        CRIME_PROPERTY = "crime_property", "Имущественное преступление"
        SOS = "sos", "SOS"
        OTHER = "other", "Другое"

    class Status(models.TextChoices):
        NEW = "new", "Новое"
        VERIFIED = "verified", "Подтверждено"
        IN_PROGRESS = "in_progress", "В работе"
        RESOLVED = "resolved", "Закрыто"
        FALSE_ALARM = "false_alarm", "Ложный вызов"

    class Visibility(models.TextChoices):
        PUBLIC = "public", "Публичное"
        RESTRICTED = "restricted", "Ограниченное"
        AGENCY_ONLY = "agency_only", "Только ведомство"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.CharField(
        max_length=32, choices=Category.choices, db_index=True
    )
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW, db_index=True
    )
    visibility = models.CharField(
        max_length=20, choices=Visibility.choices, default=Visibility.PUBLIC
    )
    severity = models.PositiveSmallIntegerField(default=2)
    location = gis_models.PointField(geography=True, srid=4326)
    public_radius_m = models.PositiveIntegerField(default=300)
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="incidents",
    )
    confidence = models.FloatField(default=0.5)
    report_count = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = IncidentQuerySet.as_manager()

    class Meta:
        ordering = ("-occurred_at",)
        indexes = [
            models.Index(fields=["category", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_category_display()} @ {self.occurred_at:%Y-%m-%d %H:%M}"


class Report(models.Model):
    """Сырое сообщение пользователя; склеивается в Incident."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(
        Incident,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="reports",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reports",
    )
    category = models.CharField(max_length=32, choices=Incident.Category.choices)
    description = models.TextField(blank=True)
    location = gis_models.PointField(geography=True, srid=4326)
    accuracy_m = models.PositiveIntegerField(default=50)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"report {self.category} ({self.incident_id})"


class ReportPhoto(models.Model):
    """Фото к сообщению. Только для служб: на снимке бывают лица и номера машин."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name="photos")
    image = models.BinaryField()  # очищенный JPEG, см. photos.prepare_photo
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

    def __str__(self) -> str:
        return f"photo {self.width}x{self.height} ({self.report_id})"
