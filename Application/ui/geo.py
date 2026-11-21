"""Georgia's outline, time zone and the size of the map box."""

from __future__ import annotations

import json
import math
from datetime import timedelta, timezone

from ui.theme import APP_DIR, PAGE_PADDING, WINDOW_WIDTH


GEORGIA_TZ = timezone(timedelta(hours=4))  # Georgia is UTC+4 all year


def _data(name: str, default=None):
    path = APP_DIR / "data" / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


GEORGIA = _data("georgia_outline.json")  # land border + real coastline, [lon, lat]
# Map box size: Georgia's proportions at the card's width (the satellite map is a little taller)
MAP_BG = "#EEF1F4"
MAP_WIDTH = WINDOW_WIDTH - 2 * PAGE_PADDING - 26
MAP_PAD_X = 14
MAP_PAD_Y = 26
_LONS = [lon for lon, _ in GEORGIA["outline"]]
_LATS = [lat for _, lat in GEORGIA["outline"]]
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = min(_LONS), max(_LONS), min(_LATS), max(_LATS)
LON_SQUEEZE = math.cos(math.radians((LAT_MIN + LAT_MAX) / 2))
MAP_SCALE = (MAP_WIDTH - 2 * MAP_PAD_X) / ((LON_MAX - LON_MIN) * LON_SQUEEZE)
MAP_HEIGHT = round((LAT_MAX - LAT_MIN) * MAP_SCALE + 2 * MAP_PAD_Y)


def fit_map(width: float):
    """Size the map box to the screen, so narrow phones get a smaller map instead of a cropped one."""
    global MAP_WIDTH, MAP_SCALE, MAP_HEIGHT
    width = round(width)
    if width == MAP_WIDTH:
        return
    MAP_WIDTH = width
    MAP_SCALE = (MAP_WIDTH - 2 * MAP_PAD_X) / ((LON_MAX - LON_MIN) * LON_SQUEEZE)
    MAP_HEIGHT = round((LAT_MAX - LAT_MIN) * MAP_SCALE + 2 * MAP_PAD_Y)


def in_georgia(lat: float, lon: float) -> bool:
    """Point-in-polygon test against Georgia's outline."""
    ring = GEORGIA["outline"]
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside
