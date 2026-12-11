"""Новости по району: клиент сам определяет район и присылает только его название."""

import json
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.gis.geos import GEOSGeometry, Point
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from alerts.models import Alert
from incidents.models import Incident

HERE, THERE = "Первомайский район", "Свердловский район"


def district(name):
    data = json.loads(Path(settings.BASE_DIR, "data", "districts.geojson").read_text(encoding="utf-8"))
    feature = next(f for f in data["features"] if f["properties"]["name"] == name)
    return GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)


def inside(name):
    point = district(name).point_on_surface
    return Point(point.x, point.y, srid=4326)


class DistrictTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def incident(self, name, **fields):
        fields.setdefault("category", Incident.Category.FIRE)
        return Incident.objects.create(location=inside(name), **fields)

    def alert(self, headline, area=None):
        Alert.objects.create(
            category="storm", headline=headline, area=area, starts_at=timezone.now() - timedelta(hours=1)
        )

    def ids(self, **params):
        response = self.client.get("/api/v1/incidents/", params)
        self.assertEqual(response.status_code, 200)
        return {f["id"] for f in response.data["features"]}

    def test_district_list(self):
        response = self.client.get("/api/v1/districts/")
        self.assertEqual(response.status_code, 200)
        names = {f["properties"]["name"] for f in response.data["features"]}
        self.assertEqual(len(names), 4)
        self.assertIn(HERE, names)

    def test_incidents_of_one_district(self):
        here, there = self.incident(HERE), self.incident(THERE)
        self.assertEqual(self.ids(district=HERE), {str(here.id)})
        self.assertEqual(self.ids(district=THERE), {str(there.id)})

    def test_hidden_categories_stay_hidden(self):
        self.incident(HERE, category=Incident.Category.SOS, visibility=Incident.Visibility.AGENCY_ONLY)
        self.incident(HERE, category=Incident.Category.CRIME_VIOLENT)
        self.assertEqual(self.ids(district=HERE), set())

    def test_citizen_is_filtered_by_the_shifted_point(self):
        # Точная точка в этом районе, а показанная гражданину — в соседнем
        incident = self.incident(HERE)
        shifted = inside(THERE)
        with patch("incidents.views.display_point", return_value=(shifted.x, shifted.y)):
            self.assertNotIn(str(incident.id), self.ids(district=HERE))

    def test_alerts_of_one_district(self):
        self.alert("На весь город")
        for name in (HERE, THERE):
            area = district(name)
            area = area if area.geom_type == "Polygon" else max(area, key=lambda p: p.area)
            self.alert(name, area)
        response = self.client.get("/api/v1/alerts/", {"district": HERE})
        self.assertEqual(response.status_code, 200)
        # зона соседнего района не попадает, хотя границы соприкасаются
        self.assertEqual({a["headline"] for a in response.data}, {"На весь город", HERE})

    def test_unknown_district_is_rejected(self):
        for url in ("/api/v1/incidents/", "/api/v1/alerts/"):
            self.assertEqual(self.client.get(url, {"district": "Марс"}).status_code, 400, url)
