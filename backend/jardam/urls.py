"""
URL configuration for jardam project.
"""

from django.contrib import admin
from django.urls import include, path
from django.utils.csp import CSP
from django.views.decorators.csp import csp_override
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from .ratelimit import admin_login

# Swagger UI берёт скрипт и стили с CDN и запускает его встроенным скриптом.
CDN = "https://cdn.jsdelivr.net"
DOCS_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.UNSAFE_INLINE, CDN],
    "style-src": [CSP.SELF, CSP.UNSAFE_INLINE, CDN],
    "img-src": [CSP.SELF, "data:", CDN],
    "frame-ancestors": [CSP.NONE],
}

urlpatterns = [
    path("admin/login/", admin_login),
    path("admin/", admin.site.urls),
    path("api/v1/", include("jardam.api_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        csp_override(DOCS_CSP)(SpectacularSwaggerView.as_view(url_name="schema")),
        name="docs",
    ),
]
