from django.contrib.gis.geos import Point
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status as http_status
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog
from accounts.permissions import IsAdminRole
from incidents.models import Incident
from incidents.serializers import feature_for


class AdminIncidentPatchView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT})
    def patch(self, request, pk):
        incident = get_object_or_404(Incident, pk=pk)
        changed = {}

        new_status = request.data.get("status")
        if new_status:
            if new_status not in Incident.Status.values:
                return Response(
                    {"detail": f"unknown status: {new_status}"},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            incident.status = new_status
            changed["status"] = new_status

        new_visibility = request.data.get("visibility")
        if new_visibility:
            if new_visibility not in Incident.Visibility.values:
                return Response(
                    {"detail": f"unknown visibility: {new_visibility}"},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            incident.visibility = new_visibility
            changed["visibility"] = new_visibility

        if request.data.get("lat") is not None and request.data.get("lon") is not None:
            incident.location = Point(
                float(request.data["lon"]),
                float(request.data["lat"]),
                srid=4326,
            )
            changed["location"] = [request.data["lon"], request.data["lat"]]

        if not changed:
            return Response(
                {"detail": "nothing to update"},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        incident.save()
        AuditLog.objects.create(
            actor=request.user,
            action="incident.patch",
            entity="incident",
            entity_id=incident.id,
            meta=changed,
        )
        return Response(feature_for(incident, "admin"))
