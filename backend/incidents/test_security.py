"""Кто что может получить: чужие данные не должны утекать."""

from django.contrib.gis.geos import Point
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from agencies.models import Agency, Dispatch
from incidents.models import Incident

POINT = Point(74.612204, 42.874621, srid=4326)


class AccessTests(TestCase):
    def setUp(self):
        self.sos = Incident.objects.create(
            category=Incident.Category.SOS, location=POINT, visibility=Incident.Visibility.AGENCY_ONLY
        )
        self.police = Agency.objects.create(name="Милиция", type=Agency.Type.POLICE, center=POINT)
        self.fire = Agency.objects.create(name="Пожарные", type=Agency.Type.FIRE, center=POINT)
        Dispatch.objects.create(incident=self.sos, agency=self.police)

    def client_for(self, role=None, agency=None):
        client = APIClient()
        if role:
            user = User.objects.create_user(username=f"{role}-{agency}", password="x", role=role, agency=agency)
            client.force_authenticate(user)
        return client

    def service_requests(self, client):
        base = f"/api/v1/agency/incidents/{self.sos.id}"
        yield "list", client.get("/api/v1/agency/incidents/")
        yield "dispatches", client.get("/api/v1/agency/dispatches/")
        yield "stats", client.get("/api/v1/agency/stats/")
        yield "photos", client.get(f"{base}/photos/")
        yield "ack", client.post(f"{base}/ack/")
        yield "status", client.post(f"{base}/status/", {"status": "resolved"}, format="json")
        yield "admin patch", client.patch(f"/api/v1/admin/incidents/{self.sos.id}/", {"status": "resolved"}, format="json")
        yield "audit", client.get("/api/v1/admin/audit/")

    def test_guest_and_citizen_cannot_use_service_endpoints(self):
        for role, expected in ((None, 401), ("citizen", 403)):
            for name, response in self.service_requests(self.client_for(role)):
                self.assertEqual(response.status_code, expected, f"{role} {name}")

    def test_other_agency_cannot_touch_a_foreign_signal(self):
        client = self.client_for("agency", self.fire)
        base = f"/api/v1/agency/incidents/{self.sos.id}"
        self.assertEqual(client.get("/api/v1/agency/incidents/").data["features"], [])
        self.assertEqual(client.get(f"{base}/photos/").status_code, 404)
        self.assertEqual(client.post(f"{base}/ack/").status_code, 404)

    def test_service_account_without_agency_sees_nothing(self):
        # Недонастроенный в админке аккаунт не должен получать точки SOS
        client = self.client_for("agency")
        self.assertEqual(client.get("/api/v1/agency/incidents/").data["features"], [])
        self.assertEqual(client.post(f"/api/v1/agency/incidents/{self.sos.id}/ack/").status_code, 404)

    def test_registration_cannot_grant_a_role(self):
        response = APIClient().post(
            "/api/v1/auth/register/",
            {
                "phone": "+996700123456",
                "password": "dlinnyj-parol-71",
                "role": "admin",
                "is_superuser": True,
                "is_staff": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(phone="+996700123456")
        self.assertEqual((user.role, user.is_superuser, user.is_staff), ("citizen", False, False))
