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

    def test_register_then_me(self):
        response = self.client.post(
            "/api/v1/auth/register/", {"phone": "+996700112233"}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], "citizen")


class HealthTests(TestCase):
    def test_health(self):
        response = APIClient().get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"status": "ok", "db": True})
