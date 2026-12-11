from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from agencies.models import Agency, Dispatch
from agencies.routing import CATEGORY_AGENCIES, SLA_MINUTES
from audit.models import AuditLog
from incidents.models import Incident

CENTER = (42.874621, 74.612204)  # lat, lon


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

    def test_sla_depends_on_category(self):
        incident = self.report_fire()
        deadline = incident.dispatches.first().sla_deadline
        minutes = (deadline - timezone.now()).total_seconds() / 60
        self.assertAlmostEqual(minutes, 5, delta=0.5)

    def test_sos_sla_is_five_minutes(self):
        self.client.force_authenticate(self.citizen)
        response = self.client.post(
            "/api/v1/sos/", {"lat": CENTER[0], "lon": CENTER[1], "silent": True}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        incident = Incident.objects.get(pk=response.data["incident_id"])
        for dispatch in incident.dispatches.all():
            minutes = (dispatch.sla_deadline - timezone.now()).total_seconds() / 60
            self.assertAlmostEqual(minutes, 5, delta=0.5)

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

    def test_author_sees_only_status_of_own_sos(self):
        self.client.force_authenticate(self.citizen)
        self.assertIsNone(self.client.get("/api/v1/sos/mine/").data["signal"])

        created = self.client.post("/api/v1/sos/", {"lat": CENTER[0], "lon": CENTER[1]}, format="json")
        incident = Incident.objects.get(pk=created.data["incident_id"])
        signal = self.client.get("/api/v1/sos/mine/").data["signal"]
        self.assertEqual(signal["state"], "sent")
        self.assertIsNone(signal["accepted_by"])
        # Ни координат, ни описания: скрытая категория остаётся скрытой
        self.assertEqual(
            set(signal), {"incident_id", "created_at", "state", "accepted_by", "accepted_at"}
        )

        dispatch = incident.dispatches.select_related("agency").first()
        operator = User.objects.create_user(
            username="sos-op", password="x", role=User.Role.AGENCY, agency=dispatch.agency
        )
        self.client.force_authenticate(operator)
        self.client.post(f"/api/v1/agency/incidents/{incident.id}/ack/")
        self.client.force_authenticate(self.citizen)
        signal = self.client.get("/api/v1/sos/mine/").data["signal"]
        self.assertEqual(signal["state"], "accepted")
        self.assertEqual(signal["accepted_by"], dispatch.agency.name)

        self.client.force_authenticate(operator)
        self.client.post(
            f"/api/v1/agency/incidents/{incident.id}/status/", {"status": "resolved"}, format="json"
        )
        self.client.force_authenticate(self.citizen)
        self.assertEqual(self.client.get("/api/v1/sos/mine/").data["signal"]["state"], "closed")

    def test_operator_sees_location_accuracy(self):
        self.client.force_authenticate(self.citizen)
        body = {"lat": CENTER[0], "lon": CENTER[1], "device_info": {"accuracy_m": 42.4}}
        created = self.client.post("/api/v1/sos/", body, format="json")
        incident = Incident.objects.get(pk=created.data["incident_id"])
        self.assertEqual(incident.description, "Точность места: около 42 м")

    def test_other_users_sos_is_not_visible(self):
        self.client.force_authenticate(self.citizen)
        self.client.post("/api/v1/sos/", {"lat": CENTER[0], "lon": CENTER[1]}, format="json")
        stranger = User.objects.create_user(username="stranger", password="x")
        self.client.force_authenticate(stranger)
        self.assertIsNone(self.client.get("/api/v1/sos/mine/").data["signal"])
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/v1/sos/mine/").status_code, 401)

    def test_citizen_cannot_use_agency_endpoints(self):
        self.client.force_authenticate(self.citizen)
        self.assertEqual(self.client.get("/api/v1/agency/incidents/").status_code, 403)


class CategoryRoutingTests(TestCase):
    def test_no_hurricanes_in_the_mountains(self):
        self.assertNotIn("storm", Incident.Category.values)
        for code in ("quake", "mudflow", "gas_leak"):
            self.assertIn(code, Incident.Category.values)

    def test_every_category_has_sla_and_service(self):
        for category in Incident.Category.values:
            self.assertIn(category, SLA_MINUTES)
            if category != Incident.Category.SOS:  # SOS рассылает свой обработчик
                self.assertTrue(CATEGORY_AGENCIES.get(category), category)
