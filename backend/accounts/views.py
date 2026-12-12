import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils.crypto import constant_time_compare
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer as BaseRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView

from jardam.ratelimit import TOO_MANY, FailureLimit, client_ip

User = get_user_model()

# Строгий счётчик — на пару «аккаунт + адрес», чтобы чужой не мог запереть владельца.
# Общий на аккаунт — потолок для перебора с многих адресов.
LOGIN_FAILS = FailureLimit("login", 10)
ACCOUNT_FAILS = FailureLimit("account", 100)

PHONE_RE = re.compile(r"\+[0-9]{10,15}")


def normalize_phone(value: str) -> str:
    """«0700 12-34-56» и «+996 (700) 123456» — один и тот же номер."""
    phone = re.sub(r"[\s\-()]", "", value)
    if re.fullmatch(r"0[0-9]{9}", phone):
        return "+996" + phone[1:]
    if re.fullmatch(r"996[0-9]{9}", phone):
        return "+" + phone
    return phone


def find_user(identifier: str):
    """Сначала как ввели (демо-логины и старые аккаунты), потом как номер."""
    for value in dict.fromkeys((identifier, normalize_phone(identifier))):
        user = (
            User.objects.filter(username=value).first()
            or User.objects.filter(phone=value).first()
        )
        if user:
            return user
    return None


def tokens_for(user) -> dict:
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class UserSerializer(serializers.ModelSerializer):
    agency_name = serializers.CharField(source="agency.name", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "phone",
            "first_name",
            "last_name",
            "role",
            "agency",
            "agency_name",
            "trust_score",
            "is_verified",
        )


class RegisterSerializer(serializers.Serializer):
    """Регистрация только для жителей. Аккаунты служб заводит администратор в /admin/."""

    phone = serializers.CharField(max_length=32)
    password = serializers.CharField(
        max_length=128,
        write_only=True,
        trim_whitespace=False,
        help_text="Личный пароль: не короче 8 символов и не только цифры",
    )
    display_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if not PHONE_RE.fullmatch(phone):
            raise serializers.ValidationError("Введите номер телефона, например +996 700 123 456")
        taken = {value, phone}
        if User.objects.filter(Q(username__in=taken) | Q(phone__in=taken)).exists():
            raise serializers.ValidationError("Пользователь с таким телефоном уже есть")
        return phone

    def validate(self, attrs):
        candidate = User(
            username=attrs["phone"],
            phone=attrs["phone"],
            first_name=attrs.get("display_name", ""),
        )
        try:
            validate_password(attrs["password"], candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages})
        return attrs


class RegisterView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @extend_schema(request=RegisterSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            username=data["phone"],
            phone=data["phone"],
            password=data["password"],
            first_name=data.get("display_name", ""),
            role=User.Role.CITIZEN,
        )
        return Response(
            {"user": UserSerializer(user).data, **tokens_for(user)},
            status=status.HTTP_201_CREATED,
        )


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=150)
    code = serializers.CharField(
        max_length=128,
        trim_whitespace=False,
        help_text="Пароль. У демо-пользователей это DEMO_LOGIN_CODE",
    )


class LoginView(APIView):
    """Вход: телефон/username + пароль (поле code)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @extend_schema(request=LoginSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["phone"]
        code = serializer.validated_data["code"]

        user = find_user(identifier)
        account = str(user.pk) if user else normalize_phone(identifier)
        ip = client_ip(request)
        if LOGIN_FAILS.blocked(account, ip) or ACCOUNT_FAILS.blocked(account):
            return Response({"detail": TOO_MANY}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        if user is None:
            # Тратим столько же времени, сколько на неверный пароль: не выдаём, есть ли аккаунт.
            User().set_password(code)
        if user is None or not user.check_password(code):
            LOGIN_FAILS.fail(account, ip)
            ACCOUNT_FAILS.fail(account)
            return Response(
                {"detail": "Неверный телефон или пароль"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Пользователь отключён"},
                status=status.HTTP_403_FORBIDDEN,
            )
        LOGIN_FAILS.reset(account, ip)
        return Response({"user": UserSerializer(user).data, **tokens_for(user)})


class SmsLoginSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=150)
    code = serializers.CharField(max_length=16, allow_blank=True, trim_whitespace=True)


class SmsLoginView(APIView):
    """Вход жителя по коду из СМС. Пока СМС не отправляются: подходит демо-код SMS_DEMO_CODE.

    Только для жителей: аккаунты служб и админа этим входом не открываются.
    """

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @extend_schema(request=SmsLoginSerializer, responses={200: OpenApiTypes.OBJECT})
    def post(self, request):
        serializer = SmsLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = normalize_phone(serializer.validated_data["phone"])
        code = serializer.validated_data["code"]
        if not PHONE_RE.fullmatch(phone):
            return Response(
                {"phone": ["Введите номер телефона, например +996 700 123 456"]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ip = client_ip(request)
        if LOGIN_FAILS.blocked(phone, ip) or ACCOUNT_FAILS.blocked(phone):
            return Response({"detail": TOO_MANY}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        expected = settings.SMS_DEMO_CODE
        if not expected or not constant_time_compare(code, expected):
            LOGIN_FAILS.fail(phone, ip)
            ACCOUNT_FAILS.fail(phone)
            return Response({"detail": "Неверный код"}, status=status.HTTP_401_UNAUTHORIZED)

        user = find_user(phone)
        if user is None:
            user = User.objects.create_user(
                username=phone, phone=phone, password=None, role=User.Role.CITIZEN
            )
        elif user.role != User.Role.CITIZEN:
            return Response(
                {"detail": "Для этого аккаунта вход по коду недоступен"},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not user.is_active:
            return Response({"detail": "Пользователь отключён"}, status=status.HTTP_403_FORBIDDEN)
        LOGIN_FAILS.reset(phone, ip)
        return Response({"user": UserSerializer(user).data, **tokens_for(user)})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class TokenRefreshSerializer(BaseRefreshSerializer):
    refresh = serializers.CharField(write_only=True)

    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except User.DoesNotExist:  # иначе SimpleJWT отвечает 500
            raise InvalidToken("Пользователь удалён")


class RefreshView(TokenRefreshView):
    serializer_class = TokenRefreshSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresh"


class LogoutView(TokenBlacklistView):
    """Выход: refresh-токен перестаёт действовать."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "refresh"
