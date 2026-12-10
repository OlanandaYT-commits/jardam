from datetime import datetime

from django.contrib.gis.geos import Point, Polygon
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog

from .models import Incident
from .policy import visible_categories
from .serializers import (
    IncidentCreateSerializer,
    ReportCreateSerializer,
    SOSSerializer,
    feature_for,
)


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
    if not value:
        return None
    try:
        minx, miny, maxx, maxy = [float(part) for part in value.split(",")]
    except ValueError:
        return None
    polygon = Polygon.from_bbox((minx, miny, maxx, maxy))
    polygon.srid = 4326
    return polygon


class IncidentFeatureCollectionView(APIView):
    """GET /api/v1/incidents — GeoJSON FeatureCollection с фильтрами."""

    @extend_schema(
        operation_id="incidents_list",
        parameters=[
            OpenApiParameter("bbox", OpenApiTypes.STR, description="minLon,minLat,maxLon,maxLat"),
            OpenApiParameter("from", OpenApiTypes.DATETIME, description="occurred_at >= from"),
            OpenApiParameter("to", OpenApiTypes.DATETIME, description="occurred_at <= to"),
            OpenApiParameter("since", OpenApiTypes.DATETIME, description="updated_at >= since (polling)"),
            OpenApiParameter("categories", OpenApiTypes.STR, description="fire,flood,accident"),
            OpenApiParameter("status", OpenApiTypes.STR, description="new,verified,in_progress"),
            OpenApiParameter("limit", OpenApiTypes.INT),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request):
        role = role_of(request.user)
        qs = Incident.objects.visible_to(role)

        bbox = parse_bbox(request.query_params.get("bbox"))
        if bbox is not None:
            qs = qs.filter(location__within=bbox)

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

        if role == "citizen":
            qs = qs.exclude(status=Incident.Status.FALSE_ALARM)

        try:
            limit = min(int(request.query_params.get("limit", 300)), 1000)
        except ValueError:
            limit = 300

        features = [feature_for(incident, role) for incident in qs[:limit]]
        return Response({"type": "FeatureCollection", "features": features})


class IncidentDetailView(APIView):
    @extend_schema(operation_id="incidents_detail", responses={200: OpenApiTypes.OBJECT})
    def get(self, request, pk):
        role = role_of(request.user)
        incident = get_object_or_404(Incident.objects.visible_to(role), pk=pk)
        return Response(feature_for(incident, role))


class IncidentCreateView(APIView):
    permission_classes = [IsAuthenticated]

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
            description=f"device_info={data.get('device_info') or {}}",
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
        dispatches = [
            Dispatch.objects.create(incident=incident, agency=agency)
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
