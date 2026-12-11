"""Одноразовая чистка живой базы (решение владельца, 11.12.2026).

Консоли на бесплатном Render нет, поэтому чистим миграцией: она выполняется один раз
и только на Render — локальные базы не трогает. Демо-данные после неё заново создаёт
seed_demo из start-render.sh. Аккаунты, службы и журнал аудита остаются.
"""

import os

from django.db import migrations


def wipe(apps, schema_editor):
    if not os.environ.get("RENDER"):
        return
    # Сигналы службам, сообщения и фото удаляются вместе с происшествиями
    apps.get_model("incidents", "Incident").objects.all().delete()
    apps.get_model("incidents", "Report").objects.all().delete()
    apps.get_model("alerts", "Alert").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("alerts", "0002_kinds_and_district"),
        ("incidents", "0003_kg_categories"),
        ("agencies", "0001_initial"),
    ]

    operations = [migrations.RunPython(wipe, migrations.RunPython.noop)]
