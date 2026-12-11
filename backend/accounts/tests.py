from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.models import User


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
