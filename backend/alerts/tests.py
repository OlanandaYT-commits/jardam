from datetime import timedelta

from django.contrib.gis.geos import Polygon
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from alerts.models import Alert


class AlertFilterTests(TestCase):
    def setUp(self):
        now = timezone.now()
        area = Polygon.from_bbox((74.55, 42.84, 74.67, 42.90))
        area.srid = 4326
        self.local = Alert.objects.create(
            category="storm", headline="Шторм в центре", area=area, starts_at=now - timedelta(hours=1)
        )
        self.citywide = Alert.objects.create(
            category="flood", headline="На весь город", starts_at=now - timedelta(hours=1)
        )
        self.expired = Alert.objects.create(
            category="storm",
            headline="Закончилось",
            starts_at=now - timedelta(days=2),
            ends_at=now - timedelta(days=1),
        )
        self.client = APIClient()

    def headlines(self, **params):
        response = self.client.get("/api/v1/alerts/", params)
        self.assertEqual(response.status_code, 200)
        return {a["headline"] for a in response.data}

    def test_all_active(self):
        self.assertEqual(self.headlines(), {"Шторм в центре", "На весь город"})

    def test_point_inside_area(self):
        self.assertEqual(self.headlines(lat=42.8746, lon=74.6122), {"Шторм в центре", "На весь город"})

    def test_point_outside_area(self):
        self.assertEqual(self.headlines(lat=42.50, lon=74.10), {"На весь город"})

    def test_area_is_geojson(self):
        response = self.client.get("/api/v1/alerts/")
        by_headline = {a["headline"]: a for a in response.data}
        self.assertEqual(by_headline["Шторм в центре"]["area"]["type"], "Polygon")
        self.assertIsNone(by_headline["На весь город"]["area"])


class SubscriptionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(username="sub", password="x"))

    def subscribe(self, **extra):
        body = {"lat": 42.8746, "lon": 74.6122, **extra}
        return self.client.post("/api/v1/subscriptions/", body, format="json")

    def test_hidden_or_unknown_categories_rejected(self):
        for categories in (["sos"], ["crime_violent"], ["что-то"], ["x" * 100]):
            self.assertEqual(self.subscribe(categories=categories).status_code, 400, categories)
        self.assertEqual(self.subscribe(categories=["fire"]).status_code, 201)

    def test_long_quiet_hours_rejected(self):
        self.assertEqual(self.subscribe(quiet_hours="1" * 100).status_code, 400)

    def test_count_is_limited(self):
        for _ in range(10):
            self.assertEqual(self.subscribe().status_code, 201)
        self.assertEqual(self.subscribe().status_code, 400)
