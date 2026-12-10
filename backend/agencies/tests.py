from django.contrib.gis.geos import Point
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from agencies.models import Agency, Dispatch
from audit.models import AuditLog
from incidents.models import Incident

CENTER = (43.238949, 76.889709)  # lat, lon


def pt(dlat=0.0, dlon=0.0):
    return Point(CENTER[1] + dlon, CENTER[0] + dlat, srid=4326)


class DispatchFlowTests(TestCase):
    def setUp(self):
        self.fire = Agency.objects.create(name="Пожарная", type=Agency.Type.FIRE, center=pt(0.01))
        self.far_fire = Agency.objects.create(name="Пожарная далеко", type=Agency.Type.FIRE, center=pt(1.0))
        self.ambulance = Agency.objects.create(name="Скорая", type=Agency.Type.AMBULANCE, center=pt(-0.01))
        self.police = Agency.objects.create(name="Полиция", type=Agency.Type.POLICE, center=pt(0.02))

        self.citizen = User.objects.create_user(username="c", password="x")
        self.fire_op = User.objects.create_user(
            username="fire", password="x", role=User.Role.AGENCY, agency=self.fire
        )
        self.police_op = User.objects.create_user(
            username="police", password="x", role=User.Role.AGENCY, agency=self.police
        )
        self.client = APIClient()

    def report_fire(self):
        self.client.force_authenticate(self.citizen)
        response = self.client.post(
            "/api/v1/reports/",
            {"category": "fire", "lat": CENTER[0], "lon": CENTER[1]},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        return Incident.objects.get(pk=response.data["id"])

    def test_report_routes_to_nearest_matching_agencies(self):
        incident = self.report_fire()
        agencies = set(incident.dispatches.values_list("agency_id", flat=True))
        self.assertEqual(agencies, {self.fire.id, self.ambulance.id})

    def test_duplicate_report_does_not_duplicate_dispatches(self):
        first = self.report_fire()
        second = self.report_fire()
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(first.dispatches.count(), 2)

    def test_operator_queue_contains_only_own_signals(self):
        incident = self.report_fire()

        self.client.force_authenticate(self.fire_op)
        ids = {f["id"] for f in self.client.get("/api/v1/agency/incidents/").data["features"]}
        self.assertIn(str(incident.id), ids)

        self.client.force_authenticate(self.police_op)
        ids = {f["id"] for f in self.client.get("/api/v1/agency/incidents/").data["features"]}
        self.assertNotIn(str(incident.id), ids)

    def test_ack_marks_own_agency_dispatch(self):
        incident = self.report_fire()
        self.client.force_authenticate(self.fire_op)
        response = self.client.post(f"/api/v1/agency/incidents/{incident.id}/ack/")
        self.assertEqual(response.status_code, 200)

        own = Dispatch.objects.get(incident=incident, agency=self.fire)
        other = Dispatch.objects.get(incident=incident, agency=self.ambulance)
        self.assertEqual(own.status, Dispatch.Status.ACK)
        self.assertIsNotNone(own.ack_at)
        self.assertEqual(other.status, Dispatch.Status.SENT)
        incident.refresh_from_db()
        self.assertEqual(incident.status, Incident.Status.VERIFIED)
        self.assertTrue(AuditLog.objects.filter(action="incident.ack", entity_id=incident.id).exists())

    def test_false_alarm_closes_dispatches(self):
        incident = self.report_fire()
        self.client.force_authenticate(self.fire_op)
        response = self.client.post(
            f"/api/v1/agency/incidents/{incident.id}/status/",
            {"status": "false_alarm"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(incident.dispatches.filter(closed_at__isnull=True).exists())

    def test_sos_goes_to_agencies_and_stays_hidden(self):
        self.client.force_authenticate(self.citizen)
        response = self.client.post(
            "/api/v1/sos/", {"lat": CENTER[0], "lon": CENTER[1], "silent": True}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["dispatches"]), 3)

        ids = {f["id"] for f in self.client.get("/api/v1/incidents/").data["features"]}
        self.assertNotIn(response.data["incident_id"], ids)

    def test_citizen_cannot_use_agency_endpoints(self):
        self.client.force_authenticate(self.citizen)
        self.assertEqual(self.client.get("/api/v1/agency/incidents/").status_code, 403)
