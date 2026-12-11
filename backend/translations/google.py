"""Бесплатный адрес Google Translate без ключа. Неофициальный: может отказать в любой момент."""

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

URL = "https://translate.googleapis.com/translate_a/single"
TIMEOUT_S = 4


def parse(payload) -> tuple[str, str]:
    """Ответ Google: [[[перевод, оригинал, …], …], …, язык оригинала]."""
    return "".join(part[0] for part in payload[0] if part[0]), payload[2]


def translate(text: str, target: str) -> tuple[str, str]:
    """(перевод, язык оригинала). Ошибки сети и формата уходят вызывающему."""
    query = urlencode({"client": "gtx", "sl": "auto", "tl": target, "dt": "t"})
    # Текст — в теле запроса, чтобы не попадал в адрес и чужие журналы
    request = Request(f"{URL}?{query}", data=urlencode({"q": text}).encode(), headers={"User-Agent": "jardam"})
    with urlopen(request, timeout=TIMEOUT_S) as response:  # noqa: S310 — адрес постоянный
        return parse(json.load(response))
