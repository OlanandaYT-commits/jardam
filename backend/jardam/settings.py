"""
Django settings for jardam project.

Карта ЧС + панель служб.
"""

import sys
from datetime import timedelta
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured
from django.utils.csp import CSP

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, True),
    ALLOWED_HOSTS=(list, ["127.0.0.1", "localhost"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    DEMO_LOGIN_CODE=(str, "0000"),
    SMS_DEMO_CODE=(str, "0000"),
)

# .env не обязателен: без него работают дефолты из .env.example
environ.Env.read_env(BASE_DIR / ".env")

DEV_SECRET_KEY = "django-insecure-dev-only-change-me"
SECRET_KEY = env("SECRET_KEY", default=DEV_SECRET_KEY)

# На Render (он задаёт RENDER=true) отладка выключена, что бы ни было в переменных.
DEBUG = env("DEBUG") and not env.bool("RENDER", default=False)

ALLOWED_HOSTS = env("ALLOWED_HOSTS")
# Render сам сообщает адрес сервиса.
if env("RENDER_EXTERNAL_HOSTNAME", default=""):
    ALLOWED_HOSTS.append(env("RENDER_EXTERNAL_HOSTNAME"))

if DEBUG:
    # Разработка: эмулятор Android ходит на 10.0.2.2, телефон — на IP компьютера
    # в Wi-Fi. В проде DEBUG=False и работает только ALLOWED_HOSTS из .env.
    ALLOWED_HOSTS = ["*"]


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",        # геоданные
    "django.contrib.postgres",   # ArrayField для подписок
    "rest_framework",            # API
    "rest_framework_simplejwt.token_blacklist",  # отзыв токенов при выходе
    "drf_spectacular",           # Swagger на /api/docs
    "corsheaders",
    "accounts",
    "incidents",
    "agencies",
    "alerts",
    "audit",
    "translations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "jardam.urls"

# По умолчанию Django ставит same-origin: браузер не шлёт Referer серверам карт,
# и OpenStreetMap блокирует плитки (403). Наружу уходит только адрес сайта.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

if not DEBUG:
    # Без nginx статику (админка) отдаёт само приложение.
    # CSP стоит перед WhiteNoise, чтобы заголовок получал и собранный сайт.
    MIDDLEWARE.insert(1, "django.middleware.csp.ContentSecurityPolicyMiddleware")
    MIDDLEWARE.insert(2, "whitenoise.middleware.WhiteNoiseMiddleware")
    # HTTPS заканчивается на прокси хостинга.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # Только HTTPS. Проверка здоровья Render идёт по http изнутри — её не перенаправляем.
    SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
    SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$"]
    SECURE_HSTS_SECONDS = 31_536_000
    # Скрипты и запросы — только свои; картинки ещё и плитки карты.
    SECURE_CSP = {
        "default-src": [CSP.SELF],
        "img-src": [CSP.SELF, "data:", "blob:", "https://*.tile.openstreetmap.org"],
        "style-src": [CSP.SELF, CSP.UNSAFE_INLINE],  # Leaflet ставит стили в атрибуты
        "object-src": [CSP.NONE],
        "base-uri": [CSP.SELF],
        "frame-ancestors": [CSP.NONE],
    }
    # Собранный сайт (web/dist) отдаётся с того же адреса, что и API.
    if env("WEB_DIST", default=""):
        WHITENOISE_ROOT = env("WEB_DIST")
        WHITENOISE_INDEX_FILE = True

AUTH_USER_MODEL = "accounts.User"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "jardam.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

# DB_* из .env; PG* — их сама задаёт интеграция облачной базы (Neon).
DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": env("DB_NAME", default=env("PGDATABASE", default="rescue")),
        "USER": env("DB_USER", default=env("PGUSER", default="rescue")),
        "PASSWORD": env("DB_PASSWORD", default=env("PGPASSWORD", default="rescue")),
        "HOST": env("DB_HOST", default=env("PGHOST", default="127.0.0.1")),
        "PORT": env("DB_PORT", default=env("PGPORT", default="5432")),
        # Облачной базе нужен require.
        "OPTIONS": {"sslmode": env("DB_SSLMODE", default="prefer")},
    }
}


# Одна строка подключения вместо DB_* (так её отдаёт Render).
if env("DATABASE_URL", default="") and not env("DB_HOST", default=""):
    url = env.db_url("DATABASE_URL")
    DATABASES["default"].update({k: url[k] for k in ("NAME", "USER", "PASSWORD", "HOST", "PORT")})


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "ru-ru"

TIME_ZONE = "Asia/Bishkek"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Email
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}


# CORS (для фронта на другом порту)
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_ALL_ORIGINS = DEBUG and not CORS_ALLOWED_ORIGINS


# DRF + JWT
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.AllowAny",
    ),
    # Общий потолок на все запросы; у входа, сообщений и SOS свои лимиты построже.
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": None,
    "EXCEPTION_HANDLER": "jardam.exceptions.exception_handler",
    # auth/reports/sos/refresh — ScopedRateThrottle в нужных view, anon/user — общие.
    # Считаются по пользователю, а для анонимов (вход/регистрация) — по IP.
    # Счётчики лежат в кэше Django (по умолчанию в памяти процесса).
    "DEFAULT_THROTTLE_RATES": {
        "auth": env("THROTTLE_AUTH", default="20/min"),
        "reports": env("THROTTLE_REPORTS", default="10/min"),
        "sos": env("THROTTLE_SOS", default="5/min"),
        "refresh": env("THROTTLE_REFRESH", default="60/min"),
        "translate": env("THROTTLE_TRANSLATE", default="60/min"),
        # С запасом: у мобильных операторов за одним IP много людей.
        "anon": env("THROTTLE_ANON", default="300/min"),
        "user": env("THROTTLE_USER", default="300/min"),
    },
    # Сколько прокси (nginx и т. п.) перед Django: нужно, чтобы взять IP клиента из X-Forwarded-For.
    "NUM_PROXIES": env.int("NUM_PROXIES", default=None),
}

if not DEBUG:
    # Без веб-страницы DRF в проде: только JSON.
    REST_FRAMEWORK["DEFAULT_RENDERER_CLASSES"] = ("rest_framework.renderers.JSONRenderer",)
    # Иначе трассировки ошибок 500 не попадают никуда.
    LOGGING = {
        "version": 1,
        "disable_existing_loggers": False,
        "handlers": {"console": {"class": "logging.StreamHandler"}},
        "loggers": {"django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False}},
    }

# В тестах лимиты выключены: все запросы идут с одного IP и упирались бы в лимит.
# Сам троттлинг проверяется отдельным тестом с подменёнными лимитами.
if sys.argv[1:2] == ["test"]:
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        scope: None for scope in REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
    }


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=60)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_DAYS", default=7)),
}


SPECTACULAR_SETTINGS = {
    "TITLE": "jardam API — карта ЧС и панель служб",
    "DESCRIPTION": "Система оповещения и диспетчеризации: инциденты, SOS, ведомства, аудит.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # У событий и объявлений разные наборы с одним именем category
    "ENUM_NAME_OVERRIDES": {
        "CategoryEnum": "incidents.models.Incident.Category",
        "AlertKindEnum": "alerts.models.Alert.Kind",
    },
}


# Демо-вход по телефону
DEMO_LOGIN_CODE = env("DEMO_LOGIN_CODE")

# Код «из СМС» для входа жителей, пока настоящие СМС не подключены (`POST /auth/sms/`).
# Подходит любому жителю; службы и админ им не входят. Пустая строка выключает вход.
SMS_DEMO_CODE = env("SMS_DEMO_CODE")

# На публичном сервере с дефолтами из репозитория не стартуем: этот код —
# пароль всех демо-пользователей, включая admin.
if not DEBUG:
    if SECRET_KEY == DEV_SECRET_KEY:
        raise ImproperlyConfigured("DEBUG=False: задайте SECRET_KEY")
    if DEMO_LOGIN_CODE == "0000" or len(DEMO_LOGIN_CODE) < 6:
        raise ImproperlyConfigured("DEBUG=False: задайте DEMO_LOGIN_CODE не короче 6 символов")
