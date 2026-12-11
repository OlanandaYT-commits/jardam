"""Фото к сообщению: проверка и очистка перед сохранением.

Присланный файл не храним: картинку перерисовываем в новый JPEG, поэтому
EXIF (GPS, модель телефона, время) и прочие метаданные наружу не уходят.
Байты лежат в БД: диск на бесплатном Render стирается при каждой выкладке.
"""

from datetime import timedelta
from io import BytesIO

from PIL import Image, ImageOps
from rest_framework import serializers

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_SIDE = 1600
# Столько пикселей ещё помещается в память маленького сервера.
MAX_PIXELS = 24_000_000
FORMATS = ("JPEG", "PNG", "WEBP")

# Один аккаунт не должен забить базу картинками.
PHOTOS_PER_DAY = 20
PHOTOS_WINDOW = timedelta(hours=24)


def prepare_photo(upload) -> dict:
    """Загруженный файл -> поля ReportPhoto или ValidationError."""
    if upload.size > MAX_UPLOAD_BYTES:
        raise serializers.ValidationError("Фото больше 10 МБ")
    try:
        with Image.open(upload, formats=FORMATS) as source:
            # Большой JPEG декодируется сразу уменьшенным (для других форматов ничего не делает).
            source.draft("RGB", (MAX_SIDE, MAX_SIDE))
            if source.width * source.height > MAX_PIXELS:
                raise serializers.ValidationError("Слишком большое разрешение фото")
            picture = ImageOps.exif_transpose(source)  # поворот из EXIF, пока он ещё есть
            picture.thumbnail((MAX_SIDE, MAX_SIDE))
            # Чистый холст: из исходного файла переносятся только пиксели.
            clean = Image.new("RGB", picture.size, "white")
            rgba = picture.convert("RGBA")
            clean.paste(rgba, mask=rgba)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise serializers.ValidationError("Нужна картинка JPEG, PNG или WebP") from error
    output = BytesIO()
    clean.save(output, "JPEG", quality=80)
    return {"image": output.getvalue(), "width": clean.width, "height": clean.height}
