from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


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
        if User.objects.filter(username=value).exists() or User.objects.filter(
            phone=value
        ).exists():
            raise serializers.ValidationError("Пользователь с таким телефоном уже есть")
        return value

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

        user = (
            User.objects.filter(username=identifier).first()
            or User.objects.filter(phone=identifier).first()
        )
        if user is None or not user.check_password(code):
            return Response(
                {"detail": "Неверный телефон или пароль"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"detail": "Пользователь отключён"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({"user": UserSerializer(user).data, **tokens_for(user)})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)
