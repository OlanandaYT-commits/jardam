from django.urls import path

from .views import (
    IncidentCreateView,
    IncidentDetailView,
    IncidentFeatureCollectionView,
    ReportCreateView,
    SOSView,
)

app_name = "incidents"

urlpatterns = [
    path("", IncidentFeatureCollectionView.as_view(), name="list"),
    path("create/", IncidentCreateView.as_view(), name="create"),
    path("<uuid:pk>/", IncidentDetailView.as_view(), name="detail"),
    path("reports/", ReportCreateView.as_view(), name="reports"),
    path("sos/", SOSView.as_view(), name="sos"),
]
