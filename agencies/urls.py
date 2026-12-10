from django.urls import path

from .views import (
    AgencyAckView,
    AgencyIncidentListView,
    AgencyStatsView,
    AgencyStatusView,
    DispatchListView,
)

app_name = "agencies"

urlpatterns = [
    path("incidents/", AgencyIncidentListView.as_view(), name="incidents"),
    path("incidents/<uuid:pk>/ack/", AgencyAckView.as_view(), name="ack"),
    path("incidents/<uuid:pk>/status/", AgencyStatusView.as_view(), name="status"),
    path("stats/", AgencyStatsView.as_view(), name="stats"),
    path("dispatches/", DispatchListView.as_view(), name="dispatches"),
]
