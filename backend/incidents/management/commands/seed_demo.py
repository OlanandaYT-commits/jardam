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

BISHKEK = (42.874621, 74.612204)  # lat, lon: площадь Ала-Тоо


def pt(lat_offset=0.0, lon_offset=0.0, base=BISHKEK):
    return Point(
        base[1] + lon_offset,
        base[0] + lat_offset,
        srid=4326,
    )


class Command(BaseCommand):
    help = "Создаёт демо-данные для показа (идемпотентно)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Сначала удалить инциденты, сигналы, службы, предупреждения и подписки "
            "(пользователи остаются). Для чистого прогона демо.",
        )

    def handle(self, *args, **options):
        if options["reset"]:
            Incident.objects.all().delete()  # каскадом: reports, dispatches
            Alert.objects.all().delete()
            Subscription.objects.all().delete()
            User.objects.filter(agency__isnull=False).update(agency=None)
            Agency.objects.all().delete()
            self.stdout.write(self.style.WARNING("Старые демо-данные удалены"))

        code = settings.DEMO_LOGIN_CODE

        agencies = {}
        agency_specs = [
            ("УВД Бишкека", Agency.Type.POLICE, 0.01, 0.01, "102"),
            ("Пожарная служба Бишкека", Agency.Type.FIRE, -0.02, 0.015, "101"),
            ("Скорая помощь Бишкека", Agency.Type.AMBULANCE, 0.02, -0.01, "103"),
            ("Служба спасения МЧС КР", Agency.Type.RESCUE, -0.01, -0.02, "112"),
            ("Коммунальные службы Бишкека", Agency.Type.UTILITY, 0.005, 0.03, ""),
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
            elif agency is not None and user.agency_id != agency.id:
                user.agency = agency  # после --reset службы пересозданы
                user.save(update_fields=["agency"])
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
                source="МЧС КР (демо)",
                external_id="demo-alert-1",
                category=Incident.Category.STORM,
                severity=3,
                headline="Штормовое предупреждение до вечера",
                description="Ожидается усиление ветра до 25 м/с.",
                area=Polygon.from_bbox((74.45, 42.78, 74.75, 42.95)),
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
