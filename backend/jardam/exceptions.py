from rest_framework.exceptions import Throttled
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    """Стандартный обработчик DRF + понятный русский текст для 429."""
    if isinstance(exc, Throttled):
        text = "Слишком много запросов."
        if exc.wait is not None:
            text += f" Попробуйте через {int(exc.wait) or 1} с."
        exc.detail = text
    return drf_exception_handler(exc, context)
