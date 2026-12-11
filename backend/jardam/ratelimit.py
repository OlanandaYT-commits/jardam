"""Блокировка перебора пароля: счётчики неудачных попыток в кэше Django."""

import hashlib

from django.contrib import admin
from django.core.cache import cache
from django.http import HttpResponse
from rest_framework.throttling import BaseThrottle

WINDOW_S = 15 * 60
TOO_MANY = "Слишком много неудачных попыток. Попробуйте через 15 минут."


def client_ip(request) -> str:
    """Адрес клиента с учётом NUM_PROXIES — тот же, что у лимитов DRF."""
    return BaseThrottle().get_ident(request)


class FailureLimit:
    def __init__(self, scope: str, limit: int):
        self.scope = scope
        self.limit = limit

    def _key(self, parts) -> str:
        digest = hashlib.sha256("\0".join(parts).encode()).hexdigest()
        return f"fail:{self.scope}:{digest}"

    def blocked(self, *parts: str) -> bool:
        return cache.get(self._key(parts), 0) >= self.limit

    def fail(self, *parts: str) -> None:
        key = self._key(parts)
        cache.add(key, 0, WINDOW_S)
        cache.incr(key)

    def reset(self, *parts: str) -> None:
        cache.delete(self._key(parts))


ADMIN_FAILS = FailureLimit("admin", 10)


def admin_login(request, extra_context=None):
    """Форма входа /admin/ с ограничением перебора (лимиты DRF сюда не достают)."""
    if request.method != "POST":
        return admin.site.login(request, extra_context)
    ip = client_ip(request)
    if ADMIN_FAILS.blocked(ip):
        return HttpResponse(TOO_MANY, status=429, content_type="text/plain; charset=utf-8")
    response = admin.site.login(request, extra_context)
    if response.status_code == 302:
        ADMIN_FAILS.reset(ip)
    else:
        ADMIN_FAILS.fail(ip)
    return response
