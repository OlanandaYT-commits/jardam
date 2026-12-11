"""Районы из data/districts.geojson.

Житель определяет свой район на устройстве и присылает только название:
его координаты на сервер для новостей не уходят.
"""

import json
from functools import cache
from pathlib import Path

from django.conf import settings
from django.contrib.gis.geos import GEOSGeometry
from rest_framework.exceptions import ValidationError

# Общая граница соседей — не пересечение: зона должна заметно заходить в район
MIN_OVERLAP = 0.01


@cache
def district_collection() -> dict:
    path = Path(settings.BASE_DIR, "data", "districts.geojson")
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def _geometries() -> dict[str, GEOSGeometry]:
    return {
        f["properties"]["name"]: GEOSGeometry(json.dumps(f["geometry"]), srid=4326)
        for f in district_collection()["features"]
    }


def district_from(params) -> GEOSGeometry | None:
    """Параметр district -> геометрия; None, если не задан; 400, если такого нет."""
    name = params.get("district")
    if not name:
        return None
    try:
        return _geometries()[name]
    except KeyError:
        raise ValidationError({"district": "Такого района нет"}) from None


def overlaps(district: GEOSGeometry, area: GEOSGeometry) -> bool:
    smaller = min(district.area, area.area)
    return district.intersection(area).area > smaller * MIN_OVERLAP
