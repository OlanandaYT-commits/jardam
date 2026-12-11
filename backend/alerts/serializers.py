import json

from rest_framework import serializers

from .models import Alert, Subscription


class AlertSerializer(serializers.ModelSerializer):
    area = serializers.SerializerMethodField(help_text="GeoJSON Polygon или null (на весь город)")

    def get_area(self, obj) -> dict | None:
        return json.loads(obj.area.geojson) if obj.area else None

    class Meta:
        model = Alert
        fields = (
            "id",
            "source",
            "external_id",
            "category",
            "severity",
            "headline",
            "description",
            "area",
            "starts_at",
            "ends_at",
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
