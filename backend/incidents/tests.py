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
