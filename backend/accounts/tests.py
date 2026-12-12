import os
from importlib import import_module
from unittest.mock import patch

from django.apps import apps
from django.contrib.gis.geos import Point
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from alerts.models import Alert, Subscription
from audit.models import AuditLog
from incidents.models import Incident, Report, ReportPhoto
from translations.models import Translation


@override_settings(DEMO_LOGIN_CODE="0000")
class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User.objects.create_user(username="police", password="0000", role=User.Role.AGENCY)

    def test_login_requires_code(self):
        response = self.client.post("/api/v1/auth/login/", {"phone": "police"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_login_wrong_code(self):
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": "police", "code": "1111"}, format="json"
        )
        self.assertEqual(response.status_code, 401)

    def test_login_and_refresh(self):
        response = self.client.post(
            "/api/v1/auth/login/", {"phone": "police", "code": "0000"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["role"], "agency")

        refreshed = self.client.post(
            "/api/v1/auth/refresh/", {"refresh": response.data["refresh"]}, format="json"
        )
        self.assertEqual(refreshed.status_code, 200)
        self.assertIn("access", refreshed.data)

    def register(self, **extra):
        return self.client.post(
            "/api/v1/auth/register/", {"phone": "+996700112233", **extra}, format="json"
        )

    def login(self, phone, code):
        return self.client.post(
            "/api/v1/auth/login/", {"phone": phone, "code": code}, format="json"
        )

    def test_register_requires_strong_password(self):
        for extra in ({}, {"password": "abc"}, {"password": "48151623420"}):
            response = self.register(**extra)
            self.assertEqual(response.status_code, 400, extra)
            self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(username="+996700112233").exists())

    def test_citizen_has_own_password_not_demo_code(self):
        self.assertEqual(self.register(password="gorod-bishkek-77").status_code, 201)
        self.assertEqual(self.login("+996700112233", "gorod-bishkek-77").status_code, 200)
        self.assertEqual(self.login("+996700112233", "0000").status_code, 401)

    def test_register_cannot_choose_role(self):
        response = self.register(
            password="gorod-bishkek-77", role="admin", is_staff=True, is_superuser=True
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="+996700112233")
        self.assertEqual(user.role, User.Role.CITIZEN)
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_admin_creates_agency_account(self):
        admin = User.objects.create_superuser(username="boss", password="boss-pass-123")
        self.client.force_login(admin)
        response = self.client.post(
            "/admin/accounts/user/add/",
            {
                "username": "police2",
                "usable_password": "true",
                "password1": "otdel-no-2-pass",
                "password2": "otdel-no-2-pass",
                "role": "agency",
                "trust_score": "0",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.client.logout()
        self.assertEqual(
            self.login("police2", "otdel-no-2-pass").data["user"]["role"], "agency"
        )

    def test_register_then_me(self):
        response = self.register(password="gorod-bishkek-77")
        self.assertEqual(response.status_code, 201)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], "citizen")


@override_settings(SMS_DEMO_CODE="0000")
class SmsDemoLoginTests(TestCase):
    """Вход по коду из СМС: пока демо-код 0000 подходит любому жителю."""

    url = "/api/v1/auth/sms/"

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_new_number_becomes_citizen(self):
        r = self.client.post(self.url, {"phone": "0700 123 456", "code": "0000"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("access", r.data)
        user = User.objects.get(phone="+996700123456")
        self.assertEqual(user.role, User.Role.CITIZEN)
        self.assertFalse(user.has_usable_password())

    def test_existing_citizen_logs_in_without_duplicate(self):
        User.objects.create_user(username="+996700123456", phone="+996700123456", password="x-Strong-pass-1")
        r = self.client.post(self.url, {"phone": "+996 700 123 456", "code": "0000"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(phone="+996700123456").count(), 1)

    def test_wrong_code_rejected(self):
        r = self.client.post(self.url, {"phone": "+996700123456", "code": "1234"}, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertFalse(User.objects.filter(phone="+996700123456").exists())

    def test_bad_phone_rejected(self):
        r = self.client.post(self.url, {"phone": "abc", "code": "0000"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_agency_and_admin_never_get_token(self):
        for role in (User.Role.AGENCY, User.Role.ADMIN):
            User.objects.create_user(username=f"u-{role}", phone=f"+99655500000{len(role)}", password="x", role=role)
            r = self.client.post(self.url, {"phone": f"+99655500000{len(role)}", "code": "0000"}, format="json")
            self.assertEqual(r.status_code, 403, role)
            self.assertNotIn("access", r.data)
        r = self.client.post(self.url, {"phone": "admin", "code": "0000"}, format="json")
        self.assertNotEqual(r.status_code, 200)

    @override_settings(SMS_DEMO_CODE="")
    def test_disabled_when_code_empty(self):
        r = self.client.post(self.url, {"phone": "+996700123456", "code": ""}, format="json")
        self.assertEqual(r.status_code, 401)


class AuthSecurityTests(TestCase):
    PHONE = "+996700112233"
    PASSWORD = "gorod-bishkek-77"

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient()

    def post(self, path, body, **headers):
        return self.client.post(f"/api/v1/auth/{path}/", body, format="json", **headers)

    def register(self, phone=PHONE):
        return self.post("register", {"phone": phone, "password": self.PASSWORD})

    def login(self, phone=PHONE, code=PASSWORD, **headers):
        return self.post("login", {"phone": phone, "code": code}, **headers)

    def test_phone_is_normalized(self):
        self.assertEqual(self.register("0700 11-22-33").status_code, 201)
        self.assertEqual(User.objects.get().username, self.PHONE)
        self.assertEqual(self.login("+996 (700) 112233").status_code, 200)
        self.assertEqual(self.login("0700112233").status_code, 200)
        self.assertEqual(self.register("996700112233").status_code, 400)  # уже есть

    def test_register_requires_phone_number(self):
        for phone in ("police2", "123", "+996abc"):
            self.assertEqual(self.register(phone).status_code, 400, phone)

    def test_logout_revokes_refresh(self):
        refresh = self.register().data["refresh"]
        self.assertEqual(self.post("logout", {"refresh": refresh}).status_code, 200)
        self.assertEqual(self.post("refresh", {"refresh": refresh}).status_code, 401)

    def test_refresh_of_deleted_user(self):
        refresh = self.register().data["refresh"]
        User.objects.all().delete()
        self.assertEqual(self.post("refresh", {"refresh": refresh}).status_code, 401)

    def test_password_guessing_is_blocked(self):
        self.register()
        for _ in range(10):
            self.assertEqual(self.login(code="wrong").status_code, 401)
        self.assertEqual(self.login().status_code, 429)  # даже верный пароль
        # другой адрес владельца не заперт
        self.assertEqual(self.login(REMOTE_ADDR="10.0.0.2").status_code, 200)

    def test_success_resets_counter(self):
        self.register()
        for _ in range(9):
            self.login(code="wrong")
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.login(code="wrong").status_code, 401)

    def test_admin_login_guessing_is_blocked(self):
        body = {"username": "boss", "password": "wrong"}
        for _ in range(10):
            self.assertEqual(self.client.post("/admin/login/", body).status_code, 200)
        self.assertEqual(self.client.post("/admin/login/", body).status_code, 429)
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)


class HealthTests(TestCase):
    def test_health(self):
        response = APIClient().get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"status": "ok", "db": True})


@override_settings(DEMO_LOGIN_CODE="demo-code-1")
class WipeUserDataMigrationTests(TestCase):
    """Одноразовая чистка живой базы: пользовательское уходит, демо-входы и аудит остаются."""

    def setUp(self):
        self.demo = User.objects.create_user(username="police", password="old", role=User.Role.AGENCY)
        self.person = User.objects.create_user(username="+996700000000", password="x")
        point = Point(74.6, 42.87, srid=4326)
        incident = Incident.objects.create(category="fire", location=point, created_by=self.person)
        report = Report.objects.create(incident=incident, user=self.person, category="fire", location=point)
        ReportPhoto.objects.create(report=report, image=b"x", width=1, height=1)
        Alert.objects.create(category="frost", headline="h", starts_at=timezone.now())
        Subscription.objects.create(user=self.person, center=point)
        Translation.objects.create(source_hash="a", target="en", text="t", source_lang="ru")
        RefreshToken.for_user(self.person)
        AuditLog.objects.create(actor=self.person, action="ack", entity="incident")

    def wipe(self, on_render):
        migration = import_module("accounts.migrations.0003_wipe_user_data")
        with patch.dict(os.environ, {"RENDER": "true"} if on_render else {}, clear=False):
            if not on_render:
                os.environ.pop("RENDER", None)
            migration.wipe(apps, None)

    def test_removes_user_data_on_render(self):
        self.wipe(on_render=True)
        for model in (Incident, Report, ReportPhoto, Alert, Subscription, Translation, OutstandingToken):
            self.assertEqual(model.objects.count(), 0, model.__name__)
        self.assertEqual(list(User.objects.values_list("username", flat=True)), ["police"])

    def test_demo_login_gets_code_from_settings(self):
        self.wipe(on_render=True)
        self.demo.refresh_from_db()
        self.assertTrue(self.demo.check_password("demo-code-1"))

    def test_audit_log_stays(self):
        self.wipe(on_render=True)
        self.assertEqual(AuditLog.objects.count(), 1)

    def test_local_database_untouched(self):
        self.wipe(on_render=False)
        self.assertTrue(User.objects.filter(pk=self.person.pk).exists())
        self.assertEqual(Incident.objects.count(), 1)
