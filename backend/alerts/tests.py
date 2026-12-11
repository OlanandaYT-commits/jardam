from datetime import timedelta

from django.contrib.gis.geos import Point, Polygon
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from agencies.models import Agency
from alerts.models import Alert, Subscription
from audit.models import AuditLog


class AlertFilterTests(TestCase):
    def setUp(self):
        now = timezone.now()
        area = Polygon.from_bbox((74.55, 42.84, 74.67, 42.90))
        area.srid = 4326
        self.local = Alert.objects.create(
            category="wind", headline="Ветер в центре", area=area, starts_at=now - timedelta(hours=1)
        )
        self.citywide = Alert.objects.create(
            category="flood", headline="На весь город", starts_at=now - timedelta(hours=1)
        )
        self.expired = Alert.objects.create(
            category="frost",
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
        self.assertEqual(self.headlines(), {"Ветер в центре", "На весь город"})

    def test_point_inside_area(self):
        self.assertEqual(self.headlines(lat=42.8746, lon=74.6122), {"Ветер в центре", "На весь город"})

    def test_point_outside_area(self):
        self.assertEqual(self.headlines(lat=42.50, lon=74.10), {"На весь город"})

    def test_area_is_geojson(self):
        response = self.client.get("/api/v1/alerts/")
        by_headline = {a["headline"]: a for a in response.data}
        self.assertEqual(by_headline["Ветер в центре"]["area"]["type"], "Polygon")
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


class AgencyAlertTests(TestCase):
    URL = "/api/v1/agency/alerts/"

    def setUp(self):
        center = Point(74.6122, 42.8746, srid=4326)
        self.rescue = Agency.objects.create(name="МЧС", type=Agency.Type.RESCUE, center=center)
        self.police = Agency.objects.create(name="Милиция", type=Agency.Type.POLICE, center=center)
        self.citizen = User.objects.create_user(username="c", password="x")
        self.rescue_op = self.operator("rescue", self.rescue)
        self.police_op = self.operator("police", self.police)
        self.admin = User.objects.create_user(username="a", password="x", role=User.Role.ADMIN)
        self.client = APIClient()

    def operator(self, name, agency):
        return User.objects.create_user(username=name, password="x", role=User.Role.AGENCY, agency=agency)

    def create(self, user, **fields):
        self.client.force_authenticate(user)
        body = {
            "category": "earthquake",
            "severity": 3,
            "headline": "Подземные толчки",
            "ends_at": (timezone.now() + timedelta(hours=3)).isoformat(),
            **fields,
        }
        return self.client.post(self.URL, body, format="json")

    def end(self, user, alert_id):
        self.client.force_authenticate(user)
        return self.client.post(f"{self.URL}{alert_id}/end/")

    def public(self):
        self.client.force_authenticate(None)
        return self.client.get("/api/v1/alerts/").data

    def test_only_services_and_admin_may_create(self):
        self.assertEqual(self.create(None).status_code, 401)
        self.assertEqual(self.create(self.citizen).status_code, 403)
        unbound = self.operator("unbound", None)
        self.assertEqual(self.create(unbound).status_code, 403)
        self.assertEqual(Alert.objects.count(), 0)
        self.assertEqual(self.create(self.rescue_op).status_code, 201)
        self.assertEqual(self.create(self.admin).status_code, 201)

    def test_created_alert_is_signed_audited_and_public(self):
        response = self.create(self.rescue_op, description="Выйдите на улицу")
        self.assertEqual(response.status_code, 201, response.data)
        [shown] = self.public()
        self.assertEqual(shown["id"], response.data["id"])
        self.assertEqual(shown["source"], "МЧС")
        self.assertEqual(shown["category_label"], "Подземные толчки")
        self.assertIsNone(shown["area"])
        self.assertNotIn("created_by", shown)
        entry = AuditLog.objects.get(action="alert.create")
        self.assertEqual(entry.actor, self.rescue_op)
        self.assertEqual(str(entry.entity_id), shown["id"])

    def test_district_alert_keeps_the_district_border(self):
        name = "Первомайский район"  # в данных это MultiPolygon из двух частей
        response = self.create(self.rescue_op, district=name)
        self.assertEqual(response.status_code, 201, response.data)
        [shown] = self.public()
        self.assertEqual(shown["district"], name)
        self.assertEqual(shown["area"]["type"], "MultiPolygon")
        self.assertEqual(len(shown["area"]["coordinates"]), 2)

    def test_bad_input_is_rejected(self):
        now = timezone.now()
        bad = [
            {"district": "Марс"},
            {"category": "storm"},
            {"severity": 4},
            {"headline": ""},
            {"ends_at": None},
            {"ends_at": (now - timedelta(minutes=1)).isoformat()},
            {"ends_at": (now + timedelta(days=8)).isoformat()},
        ]
        for fields in bad:
            self.assertEqual(self.create(self.rescue_op, **fields).status_code, 400, fields)
        self.assertEqual(Alert.objects.count(), 0)

    def test_author_service_can_end(self):
        alert_id = self.create(self.rescue_op).data["id"]
        self.assertEqual(self.end(self.rescue_op, alert_id).status_code, 200)
        self.assertEqual(self.public(), [])
        self.assertEqual(AuditLog.objects.filter(action="alert.end").count(), 1)

    def test_other_service_cannot_end_but_admin_can(self):
        alert_id = self.create(self.rescue_op).data["id"]
        for user in (self.police_op, self.operator("unbound", None), self.citizen):
            self.assertEqual(self.end(user, alert_id).status_code, 403, user.username)
        self.assertEqual(len(self.public()), 1)
        self.assertEqual(self.end(self.admin, alert_id).status_code, 200)
        self.assertEqual(self.public(), [])

    def test_list_for_console_says_who_may_end(self):
        self.create(self.rescue_op)
        for user, expected in ((self.rescue_op, True), (self.police_op, False), (self.admin, True)):
            self.client.force_authenticate(user)
            [item] = self.client.get(self.URL).data
            self.assertIs(item["can_end"], expected, user.username)
        self.client.force_authenticate(self.citizen)
        self.assertEqual(self.client.get(self.URL).status_code, 403)

    def test_subscription_cannot_ask_for_removed_category(self):
        self.client.force_authenticate(self.citizen)
        body = {"lat": 42.8746, "lon": 74.6122, "categories": ["storm"]}
        self.assertEqual(self.client.post("/api/v1/subscriptions/", body, format="json").status_code, 400)
        self.assertEqual(Subscription.objects.count(), 0)
