from django.urls import path

from .views import AlertListView, SubscriptionListView

app_name = "alerts"

urlpatterns = [
    path("alerts/", AlertListView.as_view(), name="list"),
    path("subscriptions/", SubscriptionListView.as_view(), name="subscriptions"),
]
