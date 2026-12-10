import uuid
from datetime import timedelta

from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone

SLA_SECONDS = 60


def default_sla_deadline():
    return timezone.now() + timedelta(seconds=SLA_SECONDS)


class Agency(models.Model):
    class Type(models.TextChoices):
        POLICE = "police", "Полиция"
        FIRE = "fire", "Пожарная"
        AMBULANCE = "ambulance", "Скорая"
        RESCUE = "rescue", "Спасатели"
        UTILITY = "utility", "Коммунальные службы"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=20, choices=Type.choices)
    center = gis_models.PointField(geography=True, srid=4326)
    jurisdiction_radius_m = models.PositiveIntegerField(default=15000)
    phone = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "Ведомства"

    def __str__(self) -> str:
        return f"{self.name} ({self.get_type_display()})"


class Dispatch(models.Model):
    class Status(models.TextChoices):
        SENT = "sent", "Отправлено"
        ACK = "ack", "Подтверждено"
        ENROUTE = "enroute", "В пути"
        ON_SCENE = "on_scene", "На месте"
        CLOSED = "closed", "Закрыто"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    incident = models.ForeignKey(
        "incidents.Incident", on_delete=models.CASCADE, related_name="dispatches"
    )
    agency = models.ForeignKey(
        Agency, on_delete=models.CASCADE, related_name="dispatches"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SENT, db_index=True
    )
    sla_deadline = models.DateTimeField(default=default_sla_deadline)
    ack_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        unique_together = ("incident", "agency")

    def __str__(self) -> str:
        return f"{self.agency_id} -> {self.incident_id} [{self.status}]"
