from django.contrib import admin
from django.contrib.gis import admin as gis_admin

from .models import Agency, Dispatch


@admin.register(Agency)
class AgencyAdmin(gis_admin.GISModelAdmin):
    list_display = ("name", "type", "phone", "jurisdiction_radius_m")
    list_filter = ("type",)
    search_fields = ("name", "phone")


@admin.register(Dispatch)
class DispatchAdmin(admin.ModelAdmin):
    list_display = ("incident", "agency", "status", "sla_deadline", "ack_at")
    list_filter = ("status", "agency__type")
    autocomplete_fields = ("incident", "agency")
