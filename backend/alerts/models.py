import uuid

from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.contrib.postgres.fields import ArrayField
from django.db import models


class Alert(models.Model):
    """Официальное предупреждение (CAP-подобное)."""

    class Kind(models.TextChoices):
        """Угрозы, о которых службы предупреждают в Кыргызстане."""

        EARTHQUAKE = "earthquake", "Подземные толчки"
        FROST = "frost", "Сильный мороз"
        HEAT = "heat", "Сильная жара"
        SNOW_ICE = "snow_ice", "Снегопад и гололёд"
        MUDFLOW = "mudflow", "Сель и оползни"
        AVALANCHE = "avalanche", "Лавинная опасность"
        SMOG = "smog", "Загрязнение воздуха"
        WIND = "wind", "Сильный ветер"
        OUTAGE = "outage", "Отключение света, газа или воды"
        FLOOD = "flood", "Паводок"
        OTHER = "other", "Другое"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.CharField(max_length=100, blank=True)
    external_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    category = models.CharField(max_length=32, choices=Kind.choices)
    severity = models.PositiveSmallIntegerField(default=2)
    headline = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    # Polygon или MultiPolygon: часть районов Бишкека состоит из двух кусков
    area = gis_models.GeometryField(geography=True, srid=4326, null=True, blank=True)
    district = models.CharField(max_length=100, blank=True)
    agency = models.ForeignKey(
        "agencies.Agency", null=True, blank=True, on_delete=models.SET_NULL, related_name="alerts"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="alerts"
    )
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-starts_at",)

    def __str__(self) -> str:
        return self.headline


class Subscription(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    center = gis_models.PointField(geography=True, srid=4326)
    radius_m = models.PositiveIntegerField(default=3000)
    categories = ArrayField(
        models.CharField(max_length=32), default=list, blank=True
    )
    quiet_hours = models.CharField(max_length=32, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"subscription {self.user_id} r={self.radius_m}"
