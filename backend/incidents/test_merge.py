"""Склейка: 2 часа считаются от последнего сообщения, а не от начала происшествия."""

from datetime import timedelta

from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from incidents.merge import merge_report_into_incident
from incidents.models import Incident, Report


class MergeWindowTests(TestCase):
    point = Point(74.612204, 42.874621, srid=4326)

    def report(self, name):
        user = User.objects.create_user(username=name, password="x")
        report = Report.objects.create(category=Incident.Category.FIRE, location=self.point, user=user)
        return merge_report_into_incident(report)

    def age(self, incident, started, last_report):
        now = timezone.now()
        Incident.objects.filter(pk=incident.pk).update(occurred_at=now - started)
        Report.objects.filter(incident=incident).update(created_at=now - last_report)

    def test_long_fire_stays_one_incident_while_reports_come(self):
        first = self.report("a")
        self.age(first, started=timedelta(hours=5), last_report=timedelta(minutes=30))
        self.assertEqual(self.report("b").pk, first.pk)
        self.assertEqual(Incident.objects.count(), 1)

    def test_silence_longer_than_window_starts_a_new_incident(self):
        first = self.report("a")
        self.age(first, started=timedelta(hours=5), last_report=timedelta(hours=3))
        self.assertNotEqual(self.report("b").pk, first.pk)

    def test_incident_created_by_service_without_reports_still_merges(self):
        first = Incident.objects.create(category=Incident.Category.FIRE, location=self.point)
        self.assertEqual(self.report("a").pk, first.pk)
