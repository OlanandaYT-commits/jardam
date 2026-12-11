from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib.gis.geos import Point
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from agencies.models import Agency
from accounts.models import User
from incidents.models import Incident, Report, ReportPhoto
from incidents.policy import GRID_M, METERS_PER_DEGREE, display_point, distance_m


class VisibilityPolicyTests(TestCase):
    def setUp(self):
        self.citizen = User.objects.create_user(username="c1", password="x", role=User.Role.CITIZEN)
        self.point = Point(74.612204, 42.874621, srid=4326)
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


@override_settings(SECRET_KEY="fuzz-test-key-0123456789-abcdefghijklmnop")
class ReportAndGeoFilterTests(TestCase):
    def setUp(self):
        self.citizen = User.objects.create_user(username="c2", password="x")
        self.client = APIClient()
        self.client.force_authenticate(self.citizen)
        self.exact = (42.874621, 74.612204)  # lat, lon
        self.incident = Incident.objects.create(
            # фиксированные id и SECRET_KEY: сдвиг в тесте всегда один и тот же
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


class ThrottleTests(TestCase):
    """Лимиты на запись: сверх лимита — 429, у каждого пользователя свой счётчик."""

    RATES = {"auth": "2/min", "reports": "2/min", "sos": "1/min"}

    def setUp(self):
        from unittest import mock

        from django.core.cache import cache
        from rest_framework.throttling import ScopedRateThrottle

        cache.clear()
        self.addCleanup(cache.clear)
        patcher = mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", self.RATES)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.alice = User.objects.create_user(username="t1", password="x")
        self.bob = User.objects.create_user(username="t2", password="x")
        self.client = APIClient()

    def report(self, user):
        self.client.force_authenticate(user)
        return self.client.post(
            "/api/v1/reports/",
            {"category": "fire", "lat": 42.874621, "lon": 74.612204},
            format="json",
        )

    def test_reports_limited_per_user(self):
        self.assertEqual(self.report(self.alice).status_code, 201)
        self.assertEqual(self.report(self.alice).status_code, 201)
        self.assertEqual(self.report(self.alice).status_code, 429)
        # у другого пользователя свой счётчик
        self.assertEqual(self.report(self.bob).status_code, 201)

    def test_sos_limited(self):
        self.client.force_authenticate(self.alice)
        body = {"lat": 42.874621, "lon": 74.612204}
        self.assertEqual(self.client.post("/api/v1/sos/", body, format="json").status_code, 201)
        response = self.client.post("/api/v1/sos/", body, format="json")
        self.assertEqual(response.status_code, 429)
        self.assertIn("Retry-After", response.headers)
        self.assertIn("Слишком много запросов", response.data["detail"])
        self.assertEqual(Incident.objects.filter(category=Incident.Category.SOS).count(), 1)

    def test_login_limited_by_ip(self):
        body = {"phone": "+996700000000", "code": "wrong"}
        for _ in range(2):
            self.assertNotEqual(self.client.post("/api/v1/auth/login/", body, format="json").status_code, 429)
        self.assertEqual(self.client.post("/api/v1/auth/login/", body, format="json").status_code, 429)


class ReferrerPolicyTests(TestCase):
    def test_map_tile_servers_get_site_origin(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")


class FuzzingTests(TestCase):
    """Публичная точка не выдаёт точную."""

    EXACT = (74.612204, 42.874621)  # lon, lat

    def incident(self, **extra):
        return Incident(location=Point(*self.EXACT, srid=4326), public_radius_m=300, **extra)

    def test_stays_inside_public_circle_and_is_stable(self):
        for _ in range(200):
            incident = self.incident()
            lon, lat = display_point(incident, "citizen")
            self.assertLessEqual(distance_m(lon, lat, *self.EXACT), 300)
            self.assertEqual((lon, lat), display_point(incident, "citizen"))

    def test_point_is_snapped_to_grid(self):
        _, lat = display_point(self.incident(), "citizen")
        steps = lat / (GRID_M / METERS_PER_DEGREE)
        self.assertAlmostEqual(steps, round(steps), places=6)

    def test_shift_depends_on_secret_key(self):
        """По id и радиусу из ответа сдвиг не вычислить."""
        incidents = [self.incident() for _ in range(20)]
        with override_settings(SECRET_KEY="first-key-0123456789-abcdefghijklmnopqrstu"):
            first = [display_point(i, "citizen") for i in incidents]
        with override_settings(SECRET_KEY="second-key-0123456789-abcdefghijklmnopqrst"):
            second = [display_point(i, "citizen") for i in incidents]
        self.assertNotEqual(first, second)


class ReportSecurityTests(TestCase):
    LAT, LON = 42.874621, 74.612204

    def setUp(self):
        self.citizen = User.objects.create_user(username="s1", password="x")
        self.other = User.objects.create_user(username="s2", password="x")
        self.client = APIClient()
        self.client.force_authenticate(self.citizen)

    def incident(self, category=Incident.Category.FIRE, **extra):
        return Incident.objects.create(
            category=category, location=Point(self.LON, self.LAT, srid=4326), **extra
        )

    def report(self, **extra):
        body = {"category": "fire", "lat": self.LAT, "lon": self.LON, **extra}
        return self.client.post("/api/v1/reports/", body, format="json")

    def test_citizen_cannot_report_hidden_category(self):
        self.incident(Incident.Category.CRIME_VIOLENT, title="Скрытое")
        response = self.report(category="crime_violent")
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("Скрытое", str(response.data))

    def test_report_is_not_merged_into_restricted_incident(self):
        secret = self.incident(
            title="Только службам", visibility=Incident.Visibility.AGENCY_ONLY
        )
        response = self.report()
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.data["id"], str(secret.id))
        self.assertEqual(response.data["properties"]["title"], "")

    def test_one_person_counts_once(self):
        incident = self.incident()
        for _ in range(3):
            self.assertEqual(self.report(incident_id=str(incident.id)).status_code, 201)
        self.assertEqual(self.report().status_code, 201)  # и склейкой по месту тоже
        incident.refresh_from_db()
        self.assertEqual(incident.report_count, 2)

        self.client.force_authenticate(self.other)
        self.report(incident_id=str(incident.id))
        incident.refresh_from_db()
        self.assertEqual(incident.report_count, 3)

    def test_description_is_limited(self):
        self.assertEqual(self.report(description="х" * 2001).status_code, 400)

    def test_only_services_create_incidents_directly(self):
        body = {"category": "fire", "lat": self.LAT, "lon": self.LON, "severity": 5}
        response = self.client.post("/api/v1/incidents/create/", body, format="json")
        self.assertEqual(response.status_code, 403)
        police = User.objects.create_user(username="s3", password="x", role=User.Role.AGENCY)
        self.client.force_authenticate(police)
        response = self.client.post("/api/v1/incidents/create/", body, format="json")
        self.assertEqual(response.status_code, 201)

    def test_closed_incidents_are_hidden_from_citizen_only(self):
        closed = [
            self.incident(status=status)
            for status in (Incident.Status.RESOLVED, Incident.Status.FALSE_ALARM)
        ]
        for params in ({}, {"status": "resolved,false_alarm"}):
            response = self.client.get("/api/v1/incidents/", params)
            self.assertEqual(response.data["features"], [], params)
        for incident in closed:
            response = self.client.get(f"/api/v1/incidents/{incident.id}/")
            self.assertEqual(response.status_code, 404)

        police = User.objects.create_user(username="s5", password="x", role=User.Role.AGENCY)
        self.client.force_authenticate(police)
        response = self.client.get("/api/v1/incidents/")
        self.assertEqual({f["id"] for f in response.data["features"]}, {str(i.id) for i in closed})

    def test_bad_query_params_do_not_crash(self):
        self.incident()
        for params in (
            {"limit": "-1"},
            {"bbox": "nan,nan,nan,nan"},
            {"bbox": "-500,-500,500,500"},
            {"lat": "nan", "lon": "inf"},
        ):
            self.assertEqual(self.client.get("/api/v1/incidents/", params).status_code, 200, params)
            self.assertEqual(self.client.get("/api/v1/alerts/", params).status_code, 200, params)

    def test_service_can_filter_by_bbox(self):
        near = self.incident()
        police = User.objects.create_user(username="s4", password="x", role=User.Role.AGENCY)
        self.client.force_authenticate(police)
        for bbox, expected in (
            ("74.5,42.8,74.7,42.9", [str(near.id)]),
            ("10,10,11,11", []),
            ("-180,-90,180,90", [str(near.id)]),
        ):
            response = self.client.get("/api/v1/incidents/", {"bbox": bbox})
            self.assertEqual([f["id"] for f in response.data["features"]], expected, bbox)

    def test_sos_never_rejected_for_device_info(self):
        body = {"lat": self.LAT, "lon": self.LON, "device_info": {"accuracy_m": "?", "x": "<b>"}}
        response = self.client.post("/api/v1/sos/", body, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Incident.objects.get(pk=response.data["incident_id"]).description, "")


def picture(size=(3000, 2000), fmt="JPEG", **save):
    output = BytesIO()
    Image.new("RGB", size, "red").save(output, fmt, **save)
    return SimpleUploadedFile(f"photo.{fmt.lower()}", output.getvalue())


class ReportPhotoTests(TestCase):
    def setUp(self):
        self.point = Point(74.612204, 42.874621, srid=4326)
        self.citizen = User.objects.create_user(username="ph1", password="x")
        self.fire = Agency.objects.create(name="Пожарные", type=Agency.Type.FIRE, center=self.point)
        self.operator = User.objects.create_user(
            username="phop", password="x", role=User.Role.AGENCY, agency=self.fire
        )
        self.client = APIClient()
        self.client.force_authenticate(self.citizen)

    def send(self, photo):
        data = {"category": "fire", "lat": 42.874621, "lon": 74.612204, "photo": photo}
        return self.client.post("/api/v1/reports/", data, format="multipart")

    def photos_url(self, incident_id):
        return f"/api/v1/agency/incidents/{incident_id}/photos/"

    def test_photo_is_resized_and_loses_metadata(self):
        exif = Image.Exif()
        exif[0x010F] = "SecretPhone"
        exif.get_ifd(0x8825)[1] = "N"  # блок GPS
        response = self.send(picture(exif=exif, comment=b"SecretComment"))
        self.assertEqual(response.status_code, 201, response.data)
        stored = bytes(ReportPhoto.objects.get().image)
        self.assertNotIn(b"SecretPhone", stored)
        self.assertNotIn(b"SecretComment", stored)
        with Image.open(BytesIO(stored)) as image:
            self.assertEqual(len(image.getexif()), 0)
            self.assertEqual(image.size, (1600, 1067))

    def test_not_a_picture_is_rejected_without_report(self):
        response = self.send(SimpleUploadedFile("x.jpg", b"<script>alert(1)</script>"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("photo", response.data)
        self.assertFalse(Report.objects.exists())

    def test_too_big_file_is_rejected(self):
        with patch("incidents.photos.MAX_UPLOAD_BYTES", 100):
            response = self.send(picture())
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Report.objects.exists())

    def test_daily_limit(self):
        with patch("incidents.serializers.PHOTOS_PER_DAY", 1):
            self.assertEqual(self.send(picture((10, 10), "PNG")).status_code, 201)
            self.assertEqual(self.send(picture((10, 10))).status_code, 400)
            ReportPhoto.objects.update(created_at=timezone.now() - timedelta(days=2))
            self.assertEqual(self.send(picture((10, 10))).status_code, 201)

    def test_only_agency_from_the_queue_gets_photos(self):
        incident_id = self.send(picture((10, 10))).data["id"]
        url = self.photos_url(incident_id)
        photo_url = f"{url}{ReportPhoto.objects.get().id}/"

        # житель, даже автор, и аноним не получают ни списка, ни файла
        for path in (url, photo_url):
            self.assertEqual(self.client.get(path).status_code, 403)
            self.assertEqual(APIClient().get(path).status_code, 401)

        self.client.force_authenticate(self.operator)
        listing = self.client.get(url)
        self.assertEqual([p["id"] for p in listing.data], [str(ReportPhoto.objects.get().id)])
        image = self.client.get(photo_url)
        self.assertEqual(image["Content-Type"], "image/jpeg")
        self.assertIn("no-store", image["Cache-Control"])

        police = Agency.objects.create(name="Милиция", type=Agency.Type.POLICE, center=self.point)
        stranger = User.objects.create_user(
            username="phst", password="x", role=User.Role.AGENCY, agency=police
        )
        Incident.objects.get(pk=incident_id).dispatches.filter(agency=police).delete()
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(photo_url).status_code, 404)

    def test_public_answer_has_no_photo(self):
        response = self.send(picture((10, 10)))
        self.assertNotIn("photo", str(response.data))
