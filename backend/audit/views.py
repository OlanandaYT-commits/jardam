from drf_spectacular.utils import extend_schema
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AuditLog
from .serializers import AuditLogSerializer


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or user.role == "admin")
        )


class AuditListView(APIView):
    permission_classes = [IsAdminRole]

    @extend_schema(responses=AuditLogSerializer(many=True))
    def get(self, request):
        qs = AuditLog.objects.select_related("actor")[:200]
        return Response(AuditLogSerializer(qs, many=True).data)
