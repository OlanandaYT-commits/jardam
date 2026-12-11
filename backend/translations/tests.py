"""Перевод текстов от людей: только видимое роли, кэш, сбой переводчика не ломает ответ."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from alerts.models import Alert
from incidents.models import Incident

URL = "/api/v1/translate/"
POINT = Point(74.612204, 42.874621, srid=4326)


def fake(text, target):
    source = "en" if text.isascii() else "ru"
    return (text if source == target else f"[{target}] {text}"), source


class TranslateTests(TestCase):
    def setUp(self):
        self.fire = Incident.objects.create(
            category=Incident.Category.FIRE, title="Пожар на складе", description="Сильный дым", location=POINT
        )
        self.sos = Incident.objects.create(
            category=Incident.Category.SOS,
            description="Помогите",
            location=POINT,
            visibility=Incident.Visibility.AGENCY_ONLY,
        )
        self.violent = Incident.objects.create(
            category=Incident.Category.CRIME_VIOLENT, description="Драка", location=POINT
        )
        now = timezone.now()
        self.alert = Alert.objects.create(
            category=Alert.Kind.FLOOD, headline="Паводок", starts_at=now - timedelta(hours=1)
        )
        self.planned = Alert.objects.create(
            category=Alert.Kind.FROST, headline="Завтра мороз", starts_at=now + timedelta(days=1)
        )
        patcher = patch("translations.google.translate", side_effect=fake)
        self.google = patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, *objects, target="en", role=None):
        client = APIClient()
        if role:
            client.force_authenticate(User.objects.create_user(username=role, password="x", role=role))
        items = [{"kind": "alert" if isinstance(o, Alert) else "incident", "id": str(o.id)} for o in objects]
        return client.post(URL, {"target": target, "items": items}, format="json")

    def texts(self, response):
        self.assertEqual(response.status_code, 200, response.content)
        return {(r["id"], r["field"]): r["text"] for r in response.data}

    def test_translates_incident_and_alert_fields(self):
        texts = self.texts(self.post(self.fire, self.alert))
        self.assertEqual(
            texts,
            {
                (str(self.fire.id), "title"): "[en] Пожар на складе",
                (str(self.fire.id), "description"): "[en] Сильный дым",
                (str(self.alert.id), "headline"): "[en] Паводок",
            },
        )

    def test_citizen_gets_nothing_hidden_or_not_yet_published(self):
        for role in (None, "citizen"):
            self.assertEqual(self.texts(self.post(self.sos, self.violent, self.planned, role=role)), {})
        self.google.assert_not_called()

    def test_hidden_categories_never_leave_the_server(self):
        # Даже службе: в SOS и насильственных преступлениях чужие личные данные
        self.assertEqual(self.texts(self.post(self.sos, self.violent, role="admin")), {})
        self.google.assert_not_called()

    def test_service_gets_planned_alert(self):
        self.assertEqual(
            self.texts(self.post(self.planned, role="agency")),
            {(str(self.planned.id), "headline"): "[en] Завтра мороз"},
        )

    def test_same_text_is_sent_to_translator_once(self):
        self.post(self.fire)
        calls = self.google.call_count
        second = self.post(self.fire)
        self.assertEqual(self.google.call_count, calls)
        self.assertEqual(self.texts(second)[(str(self.fire.id), "description")], "[en] Сильный дым")

    def test_same_language_returns_original(self):
        rows = self.post(self.fire, target="ru").data
        self.assertEqual({r["text"] for r in rows}, {"Пожар на складе", "Сильный дым"})
        self.assertFalse(any(r["translated"] or r["pending"] for r in rows))

    def test_translator_failure_returns_original_and_is_not_cached(self):
        self.google.side_effect = OSError("нет сети")
        response = self.post(self.fire)
        self.assertEqual(response.status_code, 200)
        self.assertEqual({r["text"] for r in response.data}, {"Пожар на складе", "Сильный дым"})
        self.assertTrue(all(r["pending"] and not r["translated"] for r in response.data))
        self.assertEqual(self.google.call_count, 1)  # после сбоя не долбим дальше

        self.google.side_effect = fake
        self.assertTrue(all(r["translated"] for r in self.post(self.fire).data))

    def test_rejects_free_text_and_huge_batches(self):
        client = APIClient()
        self.assertEqual(
            client.post(URL, {"target": "en", "items": [{"text": "hi"}]}, format="json").status_code, 400
        )
        self.assertEqual(self.post(*[self.fire] * 51).status_code, 400)
        self.assertEqual(self.post(self.fire, target="de").status_code, 400)


class GoogleParseTests(TestCase):
    def test_joins_sentences_and_reads_source_language(self):
        from translations.google import parse

        payload = [[["Fire. ", "Пожар. "], ["Smoke.", "Дым."]], None, "ru"]
        self.assertEqual(parse(payload), ("Fire. Smoke.", "ru"))
