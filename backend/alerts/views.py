import math

from django.contrib.gis.geos import Point
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAgencyOrAdmin
from audit.models import AuditLog
from incidents.districts import district_from, overlaps

from .models import Alert, Subscription
from .serializers import (
    AgencyAlertSerializer,
    AlertCreateSerializer,
    AlertSerializer,
    can_end,
    SubscriptionCreateSerializer,
    SubscriptionSerializer,
)


class AlertListView(APIView):
    """Официальные предупреждения (публично)."""

    @extend_schema(
        parameters=[
            OpenApiParameter("lat", OpenApiTypes.NUMBER, description="Только предупреждения, чья зона накрывает точку"),
            OpenApiParameter("lon", OpenApiTypes.NUMBER),
            OpenApiParameter("district", OpenApiTypes.STR, description="Общие и те, чья зона заходит в этот район"),
        ],
        responses=AlertSerializer(many=True),
    )
    def get(self, request):
        now = timezone.now()
        qs = Alert.objects.filter(starts_at__lte=now).exclude(
            ends_at__lt=now
        )
        try:
            lon = float(request.query_params["lon"])
            lat = float(request.query_params["lat"])
        except (KeyError, ValueError):
            lon = lat = math.nan
        # nan не проходит сравнения, поэтому отдельной проверки не нужно
        point = Point(lon, lat, srid=4326) if -180 <= lon <= 180 and -90 <= lat <= 90 else None
        if point is not None:
            qs = qs.filter(Q(area__isnull=True) | Q(area__intersects=point))
        district = district_from(request.query_params)
        if district is not None:
            qs = [a for a in qs if a.area is None or overlaps(district, a.area)]
        return Response(AlertSerializer(qs[:100], many=True).data)


def audit_alert(user, action: str, alert: Alert) -> None:
    AuditLog.objects.create(
        actor=user,
        action=action,
        entity="alert",
        entity_id=alert.id,
        meta={"category": alert.category, "district": alert.district},
    )


class AgencyAlertListView(APIView):
    """Объявления на пульте: действующие и запланированные."""

    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(operation_id="agency_alerts_list", responses=AgencyAlertSerializer(many=True))
    def get(self, request):
        qs = Alert.objects.exclude(ends_at__lt=timezone.now())[:100]
        return Response(AgencyAlertSerializer(qs, many=True, context={"request": request}).data)

    @extend_schema(
        operation_id="agency_alerts_create",
        request=AlertCreateSerializer,
        responses={201: AgencyAlertSerializer},
    )
    def post(self, request):
        user = request.user
        # Объявление подписывается службой: без привязки подписать нечем
        if not (user.is_superuser or user.role == "admin" or user.agency_id):
            raise PermissionDenied("Учётная запись не привязана к службе")
        serializer = AlertCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        alert = serializer.save()
        audit_alert(user, "alert.create", alert)
        return Response(AgencyAlertSerializer(alert, context={"request": request}).data, status=201)


class AgencyAlertEndView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(operation_id="agency_alerts_end", request=None, responses={200: AgencyAlertSerializer})
    def post(self, request, pk):
        alert = get_object_or_404(Alert, pk=pk)
        if not can_end(request.user, alert):
            raise PermissionDenied("Объявление другой службы")
        now = timezone.now()
        if alert.ends_at is None or alert.ends_at > now:
            alert.ends_at = now
            alert.save(update_fields=["ends_at"])
            audit_alert(request.user, "alert.end", alert)
        return Response(AgencyAlertSerializer(alert, context={"request": request}).data)


class SubscriptionListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=SubscriptionSerializer(many=True))
    def get(self, request):
        qs = Subscription.objects.filter(user=request.user)
        return Response(SubscriptionSerializer(qs, many=True).data)

    @extend_schema(request=SubscriptionCreateSerializer, responses={201: SubscriptionSerializer})
    def post(self, request):
        serializer = SubscriptionCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        subscription = serializer.save()
        return Response(
            SubscriptionSerializer(subscription).data, status=201
        )
