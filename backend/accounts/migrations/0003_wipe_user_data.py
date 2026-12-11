"""Одноразовая чистка живой базы от пользовательских данных (решение владельца, 11.12.2026).

Консоли на бесплатном Render нет, поэтому чистим миграцией: она выполняется один раз
и только на Render — локальные базы не трогает. Демо-входы, службы и журнал аудита
остаются; демо-события после неё заново создаёт seed_demo из start-render.sh.
"""

import os

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations

DEMO_USERS = ("citizen", "police", "fire", "ambulance", "admin")


def wipe(apps, schema_editor):
    if not os.environ.get("RENDER"):
        return
    for app, model in (
        ("incidents", "Incident"),  # каскадом: сигналы службам, сообщения, фото
        ("incidents", "Report"),
        ("alerts", "Alert"),
        ("alerts", "Subscription"),
        ("translations", "Translation"),
        ("token_blacklist", "OutstandingToken"),
    ):
        apps.get_model(app, model).objects.all().delete()
    users = apps.get_model("accounts", "User").objects
    users.exclude(username__in=DEMO_USERS).delete()
    # Пароль демо-входов = DEMO_LOGIN_CODE из настроек сервера, чтобы тестировщик знал его точно
    for user in users.all():
        user.password = make_password(settings.DEMO_LOGIN_CODE)
        user.save(update_fields=["password"])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_user_agency_alter_user_phone"),
        ("alerts", "0003_wipe_live_data"),
        ("audit", "0001_initial"),
        ("incidents", "0003_kg_categories"),
        ("token_blacklist", "0013_alter_blacklistedtoken_options_and_more"),
        ("translations", "0001_initial"),
    ]

    operations = [migrations.RunPython(wipe, migrations.RunPython.noop)]
