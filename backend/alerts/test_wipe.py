"""Одноразовая чистка живой базы перед релизом (решение владельца)."""

import os
from importlib import import_module
from unittest.mock import patch

from django.apps import apps
from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from agencies.models import Agency, Dispatch
from alerts.models import Alert
from audit.models import AuditLog
from incidents.models import Incident, Report

wipe = import_module("alerts.migrations.0003_wipe_live_data").wipe


class WipeLiveDataTests(TestCase):
    wipe = staticmethod(wipe)

    def setUp(self):
        point = Point(74.6122, 42.8746, srid=4326)
        user = User.objects.create_user(username="u", password="x")
        agency = Agency.objects.create(name="МЧС", type=Agency.Type.RESCUE, center=point)
        incident = Incident.objects.create(category="other", location=point)
        Report.objects.create(incident=incident, user=user, category="other", location=point)
        Report.objects.create(category="other", location=point)  # ещё не склеенное
        Dispatch.objects.create(incident=incident, agency=agency)
        Alert.objects.create(category="wind", headline="Старое", starts_at=timezone.now())
        AuditLog.objects.create(actor=user, action="incident.ack", entity="incident")

    def counts(self):
        return [m.objects.count() for m in (Incident, Report, Dispatch, Alert)]

    def test_local_databases_are_not_touched(self):
        with patch.dict(os.environ):
            os.environ.pop("RENDER", None)
            self.wipe(apps, None)
        self.assertEqual(self.counts(), [1, 2, 1, 1])

    def test_on_render_events_and_alerts_are_removed(self):
        with patch.dict(os.environ, {"RENDER": "true"}):
            self.wipe(apps, None)
        self.assertEqual(self.counts(), [0, 0, 0, 0])
        # аккаунты, службы и журнал остаются
        self.assertEqual((User.objects.count(), Agency.objects.count(), AuditLog.objects.count()), (1, 1, 1))
