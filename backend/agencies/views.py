from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status as http_status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAgencyOrAdmin
from audit.models import AuditLog
from incidents.models import Incident, ReportPhoto
from incidents.serializers import feature_for
from incidents.views import role_of

from .models import Dispatch
from .serializers import DispatchSerializer, PhotoSerializer


def agency_queryset(user):
    qs = Incident.objects.all()
    if user.is_superuser or user.role == "admin":
        return qs
    if user.agency_id:
        return qs.filter(dispatches__agency_id=user.agency_id).distinct()
    # Ведомство без привязки видит только agency_only/restricted (демо)
    return qs.exclude(visibility=Incident.Visibility.PUBLIC)


class AgencyIncidentListView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        qs = agency_queryset(request.user)

        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status__in=[s.strip() for s in status_filter.split(",")])

        since = request.query_params.get("since")
        if since:
            from incidents.views import parse_dt

            parsed = parse_dt(since)
            if parsed:
                qs = qs.filter(updated_at__gte=parsed)

        role = role_of(request.user)
        return Response(
            {
                "type": "FeatureCollection",
                "features": [feature_for(i, role) for i in qs[:500]],
            }
        )


class AgencyAckView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, pk):
        incident = get_object_or_404(agency_queryset(request.user), pk=pk)
        # Подтверждаем сигнал СВОЕЙ службы, а не первый попавшийся
        if request.user.agency_id:
            dispatch, _ = Dispatch.objects.get_or_create(
                incident=incident, agency_id=request.user.agency_id
            )
        else:
            dispatch = (
                incident.dispatches.filter(ack_at__isnull=True)
                .order_by("created_at")
                .first()
            )

        if dispatch is not None and dispatch.ack_at is None:
            dispatch.status = Dispatch.Status.ACK
            dispatch.ack_at = timezone.now()
            dispatch.save(update_fields=["status", "ack_at"])

        if incident.status == Incident.Status.NEW:
            incident.status = Incident.Status.VERIFIED
            incident.save(update_fields=["status", "updated_at"])

        AuditLog.objects.create(
            actor=request.user,
            action="incident.ack",
            entity="incident",
            entity_id=incident.id,
            meta={"dispatch": str(dispatch.id) if dispatch else None},
        )
        return Response(feature_for(incident, role_of(request.user)))


class AgencyStatusView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    ALLOWED = {
        Incident.Status.VERIFIED,
        Incident.Status.IN_PROGRESS,
        Incident.Status.RESOLVED,
        Incident.Status.FALSE_ALARM,
    }

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT})
    def post(self, request, pk):
        incident = get_object_or_404(agency_queryset(request.user), pk=pk)
        new_status = request.data.get("status")
        if new_status not in self.ALLOWED:
            return Response(
                {"detail": f"status must be one of {sorted(self.ALLOWED)}"},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        incident.status = new_status
        incident.save(update_fields=["status", "updated_at"])

        if new_status in {Incident.Status.RESOLVED, Incident.Status.FALSE_ALARM}:
            incident.dispatches.filter(closed_at__isnull=True).update(
                status=Dispatch.Status.CLOSED, closed_at=timezone.now()
            )

        AuditLog.objects.create(
            actor=request.user,
            action="incident.status",
            entity="incident",
            entity_id=incident.id,
            meta={"status": new_status},
        )
        return Response(feature_for(incident, role_of(request.user)))


def incident_photos(user, pk):
    """Фото инцидента из очереди этой службы; чужой инцидент — 404."""
    incident = get_object_or_404(agency_queryset(user), pk=pk)
    return ReportPhoto.objects.filter(report__incident=incident)


class AgencyPhotoListView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(operation_id="agency_incident_photos_list", responses=PhotoSerializer(many=True))
    def get(self, request, pk):
        photos = incident_photos(request.user, pk).defer("image")
        return Response(PhotoSerializer(photos, many=True).data)


class AgencyPhotoView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(
        operation_id="agency_incident_photo",
        responses={(200, "image/jpeg"): OpenApiTypes.BINARY},
    )
    def get(self, request, pk, photo_id):
        photo = get_object_or_404(incident_photos(request.user, pk), pk=photo_id)
        response = HttpResponse(bytes(photo.image), content_type="image/jpeg")
        response["Cache-Control"] = "private, no-store"
        return response


class AgencyStatsView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        qs = agency_queryset(request.user)
        now = timezone.now()
        dispatches = Dispatch.objects.all()
        if not (request.user.is_superuser or request.user.role == "admin"):
            if request.user.agency_id:
                dispatches = dispatches.filter(agency_id=request.user.agency_id)
            else:
                dispatches = dispatches.none()

        overdue = dispatches.filter(
            ack_at__isnull=True,
            sla_deadline__lt=now,
            status=Dispatch.Status.SENT,
        ).count()

        return Response(
            {
                "new": qs.filter(status=Incident.Status.NEW).count(),
                "in_progress": qs.filter(status=Incident.Status.IN_PROGRESS).count(),
                "resolved": qs.filter(status=Incident.Status.RESOLVED).count(),
                "total": qs.count(),
                "overdue": overdue,
            }
        )


class DispatchListView(APIView):
    permission_classes = [IsAgencyOrAdmin]

    @extend_schema(responses=DispatchSerializer(many=True))
    def get(self, request):
        qs = Dispatch.objects.select_related("agency", "incident")
        if not (request.user.is_superuser or request.user.role == "admin"):
            if request.user.agency_id:
                qs = qs.filter(agency_id=request.user.agency_id)
            else:
                qs = qs.none()
        return Response(DispatchSerializer(qs[:200], many=True).data)
