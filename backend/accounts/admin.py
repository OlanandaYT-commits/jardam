from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "phone", "role", "agency", "is_verified", "trust_score")
    list_filter = ("role", "is_verified", "agency")
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Профиль ЧС",
            {
                "fields": (
                    "role",
                    "phone",
                    "agency",
                    "trust_score",
                    "is_verified",
                )
            },
        ),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "Профиль ЧС",
            {
                "fields": (
                    "role",
                    "phone",
                    "agency",
                    "trust_score",
                    "is_verified",
                )
            },
        ),
    )
