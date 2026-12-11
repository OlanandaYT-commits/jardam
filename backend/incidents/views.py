import math
from datetime import datetime, timedelta

from django.contrib.gis.geos import Point, Polygon
from django.contrib.gis.measure import D
from django.db.models import Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsAgencyOrAdmin
from audit.models import AuditLog

from .districts import district_collection, district_from
from .models import Incident
from .policy import (
    display_point,
    distance_m,
    fuzz_margin_m,
    is_privileged,
    own_sos,
    visible_categories,
)
from .serializers import (
    IncidentCreateSerializer,
    ReportCreateSerializer,
    SOSMineSerializer,
    SOSSerializer,
    feature_for,
    sos_description,
    sos_status_for,
)

NEAR_RADIUS_DEFAULT_M = 3000
NEAR_RADIUS_MAX_M = 50_000
SOS_STATUS_WINDOW = timedelta(hours=24)


def role_of(user) -> str:
    if not user or not user.is_authenticated:
        return "citizen"
    if user.is_superuser or getattr(user, "role", "") == "admin":
        return "admin"
    return getattr(user, "role", "citizen")


def parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_bbox(value):
    """'minLon,minLat,maxLon,maxLat' -> (minx, miny, maxx, maxy) или None."""
    if not value:
        return None
    try:
        minx, miny, maxx, maxy = [float(part) for part in value.split(",")]
    except ValueError:
        return None
    if not all(math.isfinite(v) for v in (minx, miny, maxx, maxy)):
        return None
    minx, maxx = (max(-180.0, min(v, 180.0)) for v in (minx, maxx))
    miny, maxy = (max(-90.0, min(v, 90.0)) for v in (miny, maxy))
    if minx > maxx or miny > maxy:
        return None
    return minx, miny, maxx, maxy


def bbox_polygon(bbox) -> Polygon:
    polygon = Polygon.from_bbox(bbox)
    polygon.srid = 4326
    return polygon


def parse_near(params):
    """lat, lon, radius_m -> (Point, radius) или None."""
    try:
        lat = float(params["lat"])
        lon = float(params["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    try:
        radius = int(params.get("radius_m", NEAR_RADIUS_DEFAULT_M))
    except (TypeError, ValueError):
        radius = NEAR_RADIUS_DEFAULT_M
    radius = max(100, min(radius, NEAR_RADIUS_MAX_M))
    return Point(lon, lat, srid=4326), radius


class IncidentFeatureCollectionView(APIView):
    """GET /api/v1/incidents — GeoJSON FeatureCollection с фильтрами."""

    @extend_schema(
        operation_id="incidents_list",
        parameters=[
            OpenApiParameter("bbox", OpenApiTypes.STR, description="minLon,minLat,maxLon,maxLat"),
            OpenApiParameter("lat", OpenApiTypes.NUMBER, description="«Рядом»: широта центра (вместе с lon)"),
            OpenApiParameter("lon", OpenApiTypes.NUMBER, description="«Рядом»: долгота центра (вместе с lat)"),
            OpenApiParameter("radius_m", OpenApiTypes.INT, description="«Рядом»: радиус, м (100–50000, по умолчанию 3000)"),
            OpenApiParameter("from", OpenApiTypes.DATETIME, description="occurred_at >= from"),
            OpenApiParameter("to", OpenApiTypes.DATETIME, description="occurred_at <= to"),
            OpenApiParameter("since", OpenApiTypes.DATETIME, description="updated_at >= since (polling)"),
            OpenApiParameter("categories", OpenApiTypes.STR, description="fire,flood,accident"),
            OpenApiParameter("status", OpenApiTypes.STR, description="new,verified,in_progress"),
            OpenApiParameter("district", OpenApiTypes.STR, description="Только события этого района (название из /districts/)"),
            OpenApiParameter("limit", OpenApiTypes.INT),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        role = role_of(request.user)
        privileged = is_privileged(role)
        qs = Incident.objects.visible_to(role)

        # Гео-фильтры. Гражданину фильтруем по той же сдвинутой точке, что он
        # видит, иначе маленьким bbox/радиусом можно нащупать точные координаты.
        # В БД берём с запасом на сдвиг, точную проверку делаем ниже в Python.
        margin_m = 0
        if not privileged:
            margin_m = fuzz_margin_m(qs.aggregate(m=Max("public_radius_m"))["m"] or 0)
        checks = []

        bbox = parse_bbox(request.query_params.get("bbox"))
        if bbox is not None:
            minx, miny, maxx, maxy = bbox
            # Рамку на полмира geography не принимает (рёбра в 180°) — тогда только Python.
            if maxx - minx < 90 and maxy - miny < 45:
                qs = qs.filter(location__dwithin=(bbox_polygon(bbox), D(m=margin_m)))
            checks.append(lambda lon, lat: minx <= lon <= maxx and miny <= lat <= maxy)

        near = parse_near(request.query_params)
        if near is not None:
            center, radius = near
            qs = qs.filter(location__dwithin=(center, D(m=radius + margin_m)))
            if not privileged:
                cx, cy = center.x, center.y
                checks.append(lambda lon, lat: distance_m(lon, lat, cx, cy) <= radius)

        district = district_from(request.query_params)
        if district is not None:
            qs = qs.filter(location__dwithin=(district, D(m=margin_m)))
            area = district.prepared
            checks.append(lambda lon, lat: area.covers(Point(lon, lat, srid=4326)))

        date_from = parse_dt(request.query_params.get("from"))
        if date_from:
            qs = qs.filter(occurred_at__gte=date_from)

        date_to = parse_dt(request.query_params.get("to"))
        if date_to:
            qs = qs.filter(occurred_at__lte=date_to)

        since = parse_dt(request.query_params.get("since"))
        if since:
            qs = qs.filter(updated_at__gte=since)

        categories = request.query_params.get("categories") or request.query_params.get("category")
        if categories:
            wanted = [c.strip() for c in categories.split(",") if c.strip()]
            allowed = set(visible_categories(role))
            qs = qs.filter(category__in=[c for c in wanted if c in allowed])

        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status__in=[s.strip() for s in status_filter.split(",")])

        try:
            limit = max(1, min(int(request.query_params.get("limit", 300)), 1000))
        except ValueError:
            limit = 300

        if not checks:
            features = [feature_for(incident, role) for incident in qs[:limit]]
            return Response({"type": "FeatureCollection", "features": features})

        features = []
        for incident in qs.iterator(chunk_size=500):
            lon, lat = display_point(incident, role)
            if all(check(lon, lat) for check in checks):
                features.append(feature_for(incident, role))
                if len(features) >= limit:
                    break
        return Response({"type": "FeatureCollection", "features": features})


class DistrictListView(APIView):
    """Границы районов: клиент сам находит свой, не присылая координаты."""

    @extend_schema(operation_id="districts_list", responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(district_collection())


class IncidentDetailView(APIView):
    @extend_schema(operation_id="incidents_detail", responses={200: OpenApiTypes.OBJECT})
    def get(self, request, pk):
        role = role_of(request.user)
        incident = get_object_or_404(Incident.objects.visible_to(role), pk=pk)
        return Response(feature_for(incident, role))


class IncidentCreateView(APIView):
    """Прямое создание инцидента, минуя склейку, — только службам. Жители шлют /reports/."""

    permission_classes = [IsAgencyOrAdmin]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reports"

    @extend_schema(request=IncidentCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = IncidentCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        incident = serializer.save()
        return Response(
            feature_for(incident, role_of(request.user)),
            status=status.HTTP_201_CREATED,
        )


class ReportCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reports"

    @extend_schema(request=ReportCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = ReportCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        incident = serializer.save()
        return Response(
            feature_for(incident, role_of(request.user)),
            status=status.HTTP_201_CREATED,
        )


class SOSView(APIView):
    """SOS -> скрытый инцидент + dispatch ближайшим ведомствам. Без авто-наряда."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "sos"

    @extend_schema(request=SOSSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        from agencies.models import Agency, Dispatch

        serializer = SOSSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        point = Point(data["lon"], data["lat"], srid=4326)
        incident = Incident.objects.create(
            category=Incident.Category.SOS,
            title="SOS" + (" (тихий режим)" if data["silent"] else ""),
            description=sos_description(data.get("device_info") or {}),
            status=Incident.Status.NEW,
            visibility=Incident.Visibility.AGENCY_ONLY,
            severity=5,
            location=point,
            occurred_at=timezone.now(),
            created_by=request.user,
        )

        from django.contrib.gis.db.models.functions import Distance

        nearest = (
            Agency.objects.annotate(distance=Distance("center", point))
            .order_by("distance")[:3]
        )
        from agencies.routing import sla_deadline_for

        dispatches = [
            Dispatch.objects.create(
                incident=incident,
                agency=agency,
                sla_deadline=sla_deadline_for(incident.category),
            )
            for agency in nearest
        ]

        AuditLog.objects.create(
            actor=request.user,
            action="sos.created",
            entity="incident",
            entity_id=incident.id,
            meta={"dispatches": [str(d.id) for d in dispatches]},
        )

        return Response(
            {
                "incident_id": str(incident.id),
                "dispatches": [
                    {
                        "id": str(d.id),
                        "agency": str(d.agency_id),
                        "status": d.status,
                        "sla_deadline": d.sla_deadline.isoformat(),
                    }
                    for d in dispatches
                ],
            },
            status=status.HTTP_201_CREATED,
        )


class SOSMineView(APIView):
    """GET /api/v1/sos/mine/ — статус своего последнего SOS за сутки."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses=SOSMineSerializer)
    def get(self, request):
        incident = (
            own_sos(request.user)
            .filter(created_at__gte=timezone.now() - SOS_STATUS_WINDOW)
            .order_by("-created_at")
            .first()
        )
        signal = sos_status_for(incident) if incident else None
        return Response(SOSMineSerializer({"signal": signal}).data)
