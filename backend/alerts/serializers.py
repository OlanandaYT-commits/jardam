import json
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from incidents.districts import district_from

from .models import Alert, Subscription

MAX_ALERT_DURATION = timedelta(days=7)
CITY_SOURCE = "Администрация города"


class AlertSerializer(serializers.ModelSerializer):
    area = serializers.SerializerMethodField(help_text="GeoJSON Polygon, MultiPolygon или null (на весь город)")
    category_label = serializers.CharField(source="get_category_display", read_only=True)

    def get_area(self, obj) -> dict | None:
        return json.loads(obj.area.geojson) if obj.area else None

    class Meta:
        model = Alert
        fields = (
            "id",
            "source",
            "external_id",
            "category",
            "category_label",
            "severity",
            "headline",
            "description",
            "district",
            "area",
            "starts_at",
            "ends_at",
        )


def can_end(user, alert) -> bool:
    """Снять объявление может выпустившая служба или админ."""
    if user.is_superuser or user.role == "admin":
        return True
    return user.agency_id is not None and alert.agency_id == user.agency_id


class AgencyAlertSerializer(AlertSerializer):
    can_end = serializers.SerializerMethodField()

    def get_can_end(self, obj) -> bool:
        return can_end(self.context["request"].user, obj)

    class Meta(AlertSerializer.Meta):
        fields = AlertSerializer.Meta.fields + ("can_end",)


class AlertCreateSerializer(serializers.Serializer):
    category = serializers.ChoiceField(choices=Alert.Kind.choices)
    severity = serializers.IntegerField(min_value=1, max_value=3, required=False, default=2)
    headline = serializers.CharField(max_length=200)
    description = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    district = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default="", help_text="Пусто — на весь город"
    )
    ends_at = serializers.DateTimeField()

    def validate_ends_at(self, value):
        now = timezone.now()
        if not now < value <= now + MAX_ALERT_DURATION:
            raise serializers.ValidationError("Срок — в будущем и не дальше 7 дней")
        return value

    def validate(self, attrs):
        attrs["area"] = district_from(attrs)
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        return Alert.objects.create(
            source=user.agency.name[:100] if user.agency_id else CITY_SOURCE,
            agency=user.agency,
            created_by=user,
            starts_at=timezone.now(),
            **validated_data,
        )


MAX_SUBSCRIPTIONS = 10


class SubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subscription
        fields = ("id", "radius_m", "categories", "quiet_hours", "created_at")
        read_only_fields = ("id", "created_at")


class SubscriptionCreateSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)
    radius_m = serializers.IntegerField(min_value=100, max_value=100000, required=False, default=3000)
    categories = serializers.ListField(
        child=serializers.CharField(max_length=32), required=False, default=list, max_length=20
    )
    quiet_hours = serializers.CharField(required=False, allow_blank=True, default="", max_length=32)

    def validate_categories(self, value):
        from incidents.policy import visible_categories
        from incidents.views import role_of

        allowed = set(visible_categories(role_of(self.context["request"].user)))
        unknown = [c for c in value if c not in allowed]
        if unknown:
            raise serializers.ValidationError(f"Неизвестные категории: {', '.join(unknown)}")
        return value

    def validate(self, attrs):
        if Subscription.objects.filter(user=self.context["request"].user).count() >= MAX_SUBSCRIPTIONS:
            raise serializers.ValidationError(f"Не больше {MAX_SUBSCRIPTIONS} подписок")
        return attrs

    def create(self, validated_data):
        from django.contrib.gis.geos import Point

        point = Point(validated_data["lon"], validated_data["lat"], srid=4326)
        return Subscription.objects.create(
            user=self.context["request"].user,
            center=point,
            radius_m=validated_data.get("radius_m", 3000),
            categories=validated_data.get("categories", []),
            quiet_hours=validated_data.get("quiet_hours", ""),
        )
