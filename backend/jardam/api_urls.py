from django.db import connection
from django.urls import include, path
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from incidents.admin_views import AdminIncidentPatchView
from incidents.urls import urlpatterns as incident_urls
from incidents.views import DistrictListView, ReportCreateView, SOSMineView, SOSView
from translations.views import TranslateView



@extend_schema(
    responses=inline_serializer(
        "Health", {"status": serializers.CharField(), "db": serializers.BooleanField()}
    )
)
@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([])
def health(request):
    """Проверка, что API и БД живы (для docker, мобилки, демо)."""
    try:
        connection.ensure_connection()
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return Response({"status": "ok" if db_ok else "degraded", "db": db_ok}, status=200 if db_ok else 503)


urlpatterns = [
    path("health/", health, name="health"),
    path("districts/", DistrictListView.as_view(), name="districts"),
    path("auth/", include("accounts.urls")),
    path("", include("alerts.urls")),
    path("incidents/", include(incident_urls)),
    path("reports/", ReportCreateView.as_view(), name="reports"),
    path("sos/", SOSView.as_view(), name="sos"),
    path("sos/mine/", SOSMineView.as_view(), name="sos-mine"),
    path("translate/", TranslateView.as_view(), name="translate"),
    path("agency/", include("agencies.urls")),
    path("admin/incidents/<uuid:pk>/", AdminIncidentPatchView.as_view(), name="admin-incident"),
    path("admin/audit/", include("audit.urls")),
]
