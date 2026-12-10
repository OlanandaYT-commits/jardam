from django.urls import include, path

from incidents.admin_views import AdminIncidentPatchView
from incidents.urls import urlpatterns as incident_urls
from incidents.views import ReportCreateView, SOSView

urlpatterns = [
    path("auth/", include("accounts.urls")),
    path("", include("alerts.urls")),
    path("incidents/", include(incident_urls)),
    path("reports/", ReportCreateView.as_view(), name="reports"),
    path("sos/", SOSView.as_view(), name="sos"),
    path("agency/", include("agencies.urls")),
    path("admin/incidents/<uuid:pk>/", AdminIncidentPatchView.as_view(), name="admin-incident"),
    path("admin/audit/", include("audit.urls")),
]
