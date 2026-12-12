"""Одноразовая чистка живой базы перед показом (решение владельца, 12.12.2026, повторно).

Как и 0003: консоли на бесплатном Render нет, поэтому чистим миграцией. Она
выполняется один раз и только на Render. Свежие демо-события и предупреждение
после неё создаёт seed_demo из start-render.sh. Аккаунты, службы, подписки
и журнал аудита остаются.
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
        ("alerts", "0004_wipe_live_data_12dec"),
        ("incidents", "0003_kg_categories"),
        ("agencies", "0001_initial"),
    ]

    operations = [migrations.RunPython(wipe, migrations.RunPython.noop)]
