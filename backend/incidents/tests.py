from django.contrib.gis.geos import Point
from django.test import TestCase
from rest_framework.test import APIClient

from agencies.models import Agency
from accounts.models import User
from incidents.models import Incident
from incidents.policy import display_point


class VisibilityPolicyTests(TestCase):
    def setUp(self):
        self.citizen = User.objects.create_user(username="c1", password="x", role=User.Role.CITIZEN)
        self.point = Point(76.889709, 43.238949, srid=4326)
        self.public = Incident.objects.create(
            category=Incident.Category.FIRE,
            location=self.point,
            report_count=1,
        )
        self.hidden = Incident.objects.create(
            category=Incident.Category.CRIME_VIOLENT,
            location=self.point,
            visibility=Incident.Visibility.RESTRICTED,
        )
        self.sos = Incident.objects.create(
            category=Incident.Category.SOS,
            location=self.point,
            visibility=Incident.Visibility.AGENCY_ONLY,
        )
        self.client = APIClient()

    def test_citizen_sees_only_public_incidents(self):
        self.client.force_authenticate(self.citizen)
        response = self.client.get("/api/v1/incidents/")
        self.assertEqual(response.status_code, 200)
        ids = {f["id"] for f in response.data["features"]}
        self.assertIn(str(self.public.id), ids)
        self.assertNotIn(str(self.hidden.id), ids)
        self.assertNotIn(str(self.sos.id), ids)

    def test_citizen_point_is_fuzzed(self):
        lon, lat = display_point(self.public, "citizen")
        exact_lon, exact_lat = self.public.location.x, self.public.location.y
        self.assertNotEqual((lon, lat), (exact_lon, exact_lat))

    def test_agency_sees_hidden(self):
        agency = Agency.objects.create(
            name="Test Police",
            type=Agency.Type.POLICE,
            center=self.point,
        )
        operator = User.objects.create_user(
            username="op", password="x", role=User.Role.AGENCY, agency=agency
        )
        self.client.force_authenticate(operator)
        response = self.client.get("/api/v1/incidents/")
        ids = {f["id"] for f in response.data["features"]}
        self.assertIn(str(self.hidden.id), ids)
        self.assertIn(str(self.sos.id), ids)

    def test_anonymous_cannot_see_hidden(self):
        response = self.client.get("/api/v1/incidents/")
        ids = {f["id"] for f in response.data["features"]}
        self.assertNotIn(str(self.hidden.id), ids)
        self.assertNotIn(str(self.sos.id), ids)


class ReportAndGeoFilterTests(TestCase):
    def setUp(self):
        self.citizen = User.objects.create_user(username="c2", password="x")
        self.client = APIClient()
        self.client.force_authenticate(self.citizen)
        self.exact = (43.238949, 76.889709)  # lat, lon
        self.incident = Incident.objects.create(
            # фиксированный id: сдвиг детерминирован и заведомо > 200 м
            id="00000000-0000-0000-0000-000000000002",
            category=Incident.Category.FIRE,
            location=Point(self.exact[1], self.exact[0], srid=4326),
            public_radius_m=300,
        )

    def ids(self, **params):
        response = self.client.get("/api/v1/incidents/", params)
        self.assertEqual(response.status_code, 200)
        return {f["id"] for f in response.data["features"]}

    def test_report_cannot_be_sos(self):
        response = self.client.post(
            "/api/v1/reports/",
            {"category": "sos", "lat": self.exact[0], "lon": self.exact[1]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_confirm_existing_incident(self):
        response = self.client.post(
            "/api/v1/reports/",
            {
                "category": "fire",
                "lat": self.exact[0] + 0.05,  # далеко: по месту бы не склеилось
                "lon": self.exact[1],
                "incident_id": str(self.incident.id),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["id"], str(self.incident.id))
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.report_count, 2)

    def test_cannot_confirm_hidden_incident(self):
        sos = Incident.objects.create(
            category=Incident.Category.SOS,
            location=self.incident.location,
            visibility=Incident.Visibility.AGENCY_ONLY,
        )
        response = self.client.post(
            "/api/v1/reports/",
            {"category": "fire", "lat": self.exact[0], "lon": self.exact[1], "incident_id": str(sos.id)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_near_filter(self):
        lat, lon = self.exact
        self.assertIn(str(self.incident.id), self.ids(lat=lat, lon=lon, radius_m=2000))
        self.assertNotIn(str(self.incident.id), self.ids(lat=lat + 0.2, lon=lon, radius_m=2000))

    def test_citizen_geo_filters_use_fuzzed_point(self):
        """Маленький bbox вокруг ТОЧНОЙ точки не должен выдавать инцидент."""
        lon, lat = display_point(self.incident, "citizen")
        exact_lat, exact_lon = self.exact
        self.assertGreater(
            abs(lon - exact_lon) + abs(lat - exact_lat), 0.00005, "фаззинг слишком мал для теста"
        )

        d = 0.00001
        tiny_exact = f"{exact_lon - d},{exact_lat - d},{exact_lon + d},{exact_lat + d}"
        tiny_fuzzed = f"{lon - d},{lat - d},{lon + d},{lat + d}"
        self.assertNotIn(str(self.incident.id), self.ids(bbox=tiny_exact))
        self.assertIn(str(self.incident.id), self.ids(bbox=tiny_fuzzed))

        self.assertIn(str(self.incident.id), self.ids(lat=lat, lon=lon, radius_m=100))

    def test_bad_bbox_is_ignored(self):
        self.assertIn(str(self.incident.id), self.ids(bbox="nonsense"))
