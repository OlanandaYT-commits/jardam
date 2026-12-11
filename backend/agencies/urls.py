from django.urls import path

from alerts.views import AgencyAlertEndView, AgencyAlertListView

from .views import (
    AgencyAckView,
    AgencyIncidentListView,
    AgencyPhotoListView,
    AgencyPhotoView,
    AgencyStatsView,
    AgencyStatusView,
    DispatchListView,
)

app_name = "agencies"

urlpatterns = [
    path("incidents/", AgencyIncidentListView.as_view(), name="incidents"),
    path("incidents/<uuid:pk>/ack/", AgencyAckView.as_view(), name="ack"),
    path("incidents/<uuid:pk>/status/", AgencyStatusView.as_view(), name="status"),
    path("incidents/<uuid:pk>/photos/", AgencyPhotoListView.as_view(), name="photos"),
    path("incidents/<uuid:pk>/photos/<uuid:photo_id>/", AgencyPhotoView.as_view(), name="photo"),
    path("alerts/", AgencyAlertListView.as_view(), name="alerts"),
    path("alerts/<uuid:pk>/end/", AgencyAlertEndView.as_view(), name="alert-end"),
    path("stats/", AgencyStatsView.as_view(), name="stats"),
    path("dispatches/", DispatchListView.as_view(), name="dispatches"),
]
