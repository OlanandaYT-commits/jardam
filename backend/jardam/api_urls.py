from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from incidents.admin_views import AdminIncidentPatchView
from incidents.urls import urlpatterns as incident_urls

urlpatterns = [
    path("auth/", include("accounts.urls")),
    path("", include("alerts.urls")),
    path("incidents/", include(incident_urls)),
    path("agency/", include("agencies.urls")),
    path("admin/incidents/<uuid:pk>/", AdminIncidentPatchView.as_view(), name="admin-incident"),
    path("admin/audit/", include("audit.urls")),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]
