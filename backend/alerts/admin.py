from django.contrib import admin
from django.contrib.gis import admin as gis_admin

from .models import Alert, Subscription


@admin.register(Alert)
class AlertAdmin(gis_admin.GISModelAdmin):
    list_display = ("headline", "category", "severity", "district", "agency", "starts_at", "ends_at")
    list_filter = ("category", "severity")
    search_fields = ("headline", "source")


@admin.register(Subscription)
class SubscriptionAdmin(gis_admin.GISModelAdmin):
    list_display = ("user", "radius_m", "quiet_hours", "created_at")
    list_filter = ("radius_m",)
