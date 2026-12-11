import math

from django.contrib.gis.geos import Point
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from incidents.districts import district_from, overlaps

from .models import Alert, Subscription
from .serializers import (
    AlertSerializer,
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
