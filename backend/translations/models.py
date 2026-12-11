from django.db import models


class Translation(models.Model):
    """Готовый перевод: один и тот же текст в переводчик уходит один раз."""

    source_hash = models.CharField(max_length=64)
    target = models.CharField(max_length=2)
    text = models.TextField()
    source_lang = models.CharField(max_length=16)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["source_hash", "target"], name="translation_once")]
