from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Alert, Subscription
from .serializers import (
    AlertSerializer,
    SubscriptionCreateSerializer,
    SubscriptionSerializer,
)


class AlertListView(APIView):
    """Официальные предупреждения (публично)."""

    @extend_schema(responses=AlertSerializer(many=True))
    def get(self, request):
        now = timezone.now()
        qs = Alert.objects.filter(starts_at__lte=now).exclude(
            ends_at__lt=now
        )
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
