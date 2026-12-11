from django.contrib import admin
from django.contrib.gis import admin as gis_admin

from .models import Incident, Report, ReportPhoto


@admin.register(Incident)
class IncidentAdmin(gis_admin.GISModelAdmin):
    list_display = (
        "category",
        "status",
        "visibility",
        "severity",
        "report_count",
        "occurred_at",
    )
    list_filter = ("category", "status", "visibility", "severity")
    search_fields = ("title", "description", "id")
    readonly_fields = ("id", "created_at", "updated_at", "report_count", "confidence")
    date_hierarchy = "occurred_at"


@admin.register(Report)
class ReportAdmin(gis_admin.GISModelAdmin):
    list_display = ("category", "incident", "user", "accuracy_m", "created_at")
    list_filter = ("category",)
    search_fields = ("description", "id")
    readonly_fields = ("id", "created_at")


@admin.register(ReportPhoto)
class ReportPhotoAdmin(admin.ModelAdmin):
    """Чтобы можно было удалить неуместный снимок."""

    list_display = ("report", "width", "height", "created_at")
    readonly_fields = ("id", "report", "width", "height", "created_at")

    def has_add_permission(self, request):
        return False
