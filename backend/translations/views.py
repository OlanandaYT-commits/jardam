from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from alerts.models import Alert
from incidents.models import Incident
from incidents.policy import HIDDEN_FROM_PUBLIC, is_privileged
from incidents.views import role_of

from .service import Translator

MAX_ITEMS = 50
FIELDS = {"incident": ("title", "description"), "alert": ("headline", "description")}


class TranslateItemSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=list(FIELDS))
    id = serializers.UUIDField()


class TranslateRequestSerializer(serializers.Serializer):
    target = serializers.ChoiceField(choices=["ky", "ru", "en"])
    items = TranslateItemSerializer(many=True, max_length=MAX_ITEMS)


class TranslationSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=list(FIELDS))
    id = serializers.UUIDField()
    field = serializers.CharField()
    text = serializers.CharField()
    source_lang = serializers.CharField(allow_blank=True)
    translated = serializers.BooleanField()
    pending = serializers.BooleanField(help_text="Переводчик не ответил: спросить позже")


def visible_objects(role: str, kind: str, ids: list):
    """Только то, что роль и так видит. Скрытые категории в переводчик не уходят вовсе."""
    if kind == "incident":
        return Incident.objects.visible_to(role).exclude(category__in=HIDDEN_FROM_PUBLIC).filter(pk__in=ids)
    now = timezone.now()
    qs = Alert.objects.exclude(ends_at__lt=now).filter(pk__in=ids)
    # Запланированные объявления видят только службы — как на пульте
    return qs if is_privileged(role) else qs.filter(starts_at__lte=now)


class TranslateView(APIView):
    """Перевод названий и описаний. Принимает не текст, а номера объектов: чужое не перевести."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "translate"

    @extend_schema(
        operation_id="translate",
        request=TranslateRequestSerializer,
        responses=TranslationSerializer(many=True),
    )
    def post(self, request):
        serializer = TranslateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        role = role_of(request.user)
        translate = Translator(data["target"])
        result = []
        for kind, fields in FIELDS.items():
            ids = [item["id"] for item in data["items"] if item["kind"] == kind]
            for obj in visible_objects(role, kind, ids) if ids else ():
                for field in fields:
                    text = getattr(obj, field).strip()
                    if text:
                        result.append({"kind": kind, "id": obj.id, "field": field, **translate(text)})
        return Response(TranslationSerializer(result, many=True).data)
