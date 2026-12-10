"""Демо-данные: ведомства, пользователи, инциденты, предупреждение."""

from datetime import timedelta

from django.conf import settings
from django.contrib.gis.geos import Point, Polygon
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from agencies.models import Agency
from alerts.models import Alert, Subscription
from incidents.models import Incident, Report

ALMATY = (43.238949, 76.889709)  # lat, lon


def pt(lat_offset=0.0, lon_offset=0.0, base=ALMATY):
    return Point(
        base[1] + lon_offset,
        base[0] + lat_offset,
        srid=4326,
    )


class Command(BaseCommand):
    help = "Создаёт демо-данные для показа (идемпотентно)"

    def handle(self, *args, **options):
        code = settings.DEMO_LOGIN_CODE

        agencies = {}
        agency_specs = [
            ("Полиция Алматы", Agency.Type.POLICE, 0.01, 0.01, "102"),
            ("Пожарная служба Алматы", Agency.Type.FIRE, -0.02, 0.015, "101"),
            ("Скорая помощь Алматы", Agency.Type.AMBULANCE, 0.02, -0.01, "103"),
            ("Служба спасения", Agency.Type.RESCUE, -0.01, -0.02, "112"),
            ("Коммунальные службы", Agency.Type.UTILITY, 0.005, 0.03, "109"),
        ]
        for name, agency_type, dlat, dlon, phone in agency_specs:
            agency, _ = Agency.objects.get_or_create(
                name=name,
                defaults={
                    "type": agency_type,
                    "center": pt(dlat, dlon),
                    "phone": phone,
                },
            )
            agencies[agency_type] = agency

        def ensure_user(username, role, agency=None, verified=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "phone": username,
                    "role": role,
                    "agency": agency,
                    "is_verified": verified,
                    "is_staff": role == User.Role.ADMIN,
                    "is_superuser": role == User.Role.ADMIN,
                },
            )
            if created:
                user.set_password(code)
                user.save(update_fields=["password"])
            return user

        citizen = ensure_user("citizen", User.Role.CITIZEN)
        ensure_user("police", User.Role.AGENCY, agencies[Agency.Type.POLICE], True)
        ensure_user("fire", User.Role.AGENCY, agencies[Agency.Type.FIRE], True)
        ensure_user("ambulance", User.Role.AGENCY, agencies[Agency.Type.AMBULANCE], True)
        ensure_user("admin", User.Role.ADMIN)

        if Incident.objects.exists():
            self.stdout.write(self.style.WARNING("Инциденты уже есть — сид пропущен"))
        else:
            now = timezone.now()
            demo = [
                dict(
                    category=Incident.Category.FIRE,
                    title="Возгорание в жилом доме",
                    description="Дым из окна на 4 этаже",
                    severity=4,
                    location=pt(0.004, 0.006),
                    occurred_at=now - timedelta(minutes=25),
                ),
                dict(
                    category=Incident.Category.ACCIDENT,
                    title="ДТП на перекрёстке",
                    description="Два автомобиля, есть пострадавший",
                    severity=3,
                    location=pt(-0.003, 0.004),
                    occurred_at=now - timedelta(minutes=50),
                ),
                dict(
                    category=Incident.Category.FLOOD,
                    title="Подтопление улицы",
                    description="Ливневка не справляется",
                    severity=2,
                    location=pt(0.008, -0.005),
                    occurred_at=now - timedelta(hours=2),
                ),
                dict(
                    category=Incident.Category.CRIME_VIOLENT,
                    title="Скрытое: нападение",
                    description="Служебная категория, гражданам не видна",
                    severity=5,
                    location=pt(-0.006, -0.004),
                    visibility=Incident.Visibility.RESTRICTED,
                    occurred_at=now - timedelta(minutes=10),
                ),
            ]
            for item in demo:
                incident = Incident.objects.create(created_by=citizen, **item)
                Report.objects.create(
                    incident=incident,
                    user=citizen,
                    category=incident.category,
                    description=incident.description,
                    location=incident.location,
                )

        # Сигналы в очереди служб (идемпотентно, наряд не отправляется)
        from agencies.routing import ensure_dispatches

        for incident in Incident.objects.exclude(category=Incident.Category.SOS):
            ensure_dispatches(incident)

        if not Alert.objects.exists():
            alert = Alert.objects.create(
                source="МЧС демо",
                external_id="demo-alert-1",
                category=Incident.Category.STORM,
                severity=3,
                headline="Штормовое предупреждение до вечера",
                description="Ожидается усиление ветра до 25 м/с.",
                area=Polygon.from_bbox((76.7, 43.1, 77.1, 43.4)),
                starts_at=timezone.now() - timedelta(hours=1),
                ends_at=timezone.now() + timedelta(hours=8),
            )
            alert.area.srid = 4326
            alert.save(update_fields=["area"])

        Subscription.objects.get_or_create(
            user=citizen,
            radius_m=3000,
            defaults={"center": pt(), "categories": []},
        )

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы"))
        self.stdout.write(
            f"Вход: citizen / police / fire / ambulance / admin, код {code}"
        )
