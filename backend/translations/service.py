import hashlib
import http.client
import logging
import time

from . import google
from .models import Translation

log = logging.getLogger(__name__)

# Чтобы один запрос не занимал сервер надолго: остальное клиент спросит ещё раз
BUDGET_S = 8


class Translator:
    def __init__(self, target: str):
        self.target = target
        self.deadline = time.monotonic() + BUDGET_S
        self.broken = False

    def __call__(self, text: str) -> dict:
        key = {"source_hash": hashlib.sha256(text.encode()).hexdigest(), "target": self.target}
        row = Translation.objects.filter(**key).first()
        if row is None:
            if self.broken or time.monotonic() > self.deadline:
                return self._pending(text)
            try:
                translated, source = google.translate(text, self.target)
            except (OSError, http.client.HTTPException, ValueError, LookupError, TypeError) as error:
                log.warning("Переводчик не ответил: %s", type(error).__name__)
                self.broken = True
                return self._pending(text)
            row, _ = Translation.objects.get_or_create(
                **key, defaults={"text": translated, "source_lang": source[:16]}
            )
        translated = row.source_lang != self.target and row.text != text
        return {
            "text": row.text if translated else text,
            "source_lang": row.source_lang,
            "translated": translated,
            "pending": False,
        }

    @staticmethod
    def _pending(text: str) -> dict:
        return {"text": text, "source_lang": "", "translated": False, "pending": True}
