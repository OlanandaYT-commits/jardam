from rest_framework import serializers

from incidents.models import ReportPhoto

from .models import Agency, Dispatch


class AgencySerializer(serializers.ModelSerializer):
    type_label = serializers.CharField(source="get_type_display", read_only=True)

    class Meta:
        model = Agency
        fields = ("id", "name", "type", "type_label", "phone", "jurisdiction_radius_m")


class DispatchSerializer(serializers.ModelSerializer):
    agency = AgencySerializer(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Dispatch
        fields = (
            "id",
            "incident",
            "agency",
            "status",
            "status_label",
            "sla_deadline",
            "ack_at",
            "closed_at",
            "created_at",
        )


class PhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportPhoto
        fields = ("id", "width", "height", "created_at")
