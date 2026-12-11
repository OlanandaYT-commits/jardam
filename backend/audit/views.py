from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditListView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=AuditLogSerializer(many=True))
    def get(self, request):
        qs = AuditLog.objects.select_related("actor")[:200]
        return Response(AuditLogSerializer(qs, many=True).data)
