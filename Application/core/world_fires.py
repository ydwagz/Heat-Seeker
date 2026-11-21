"""Fires around the world, with the same rules as in Georgia.

- Detections in the same ~1 km cell are one fire, as in Georgia.
- Its dot follows core/fire_marks.py: size and colour from the strongest heat, the number of
  detections and the age.
- Small and medium fires outside Georgia are left out: only "large" (red) ones are kept.
- Likely industrial heat: in Georgia the app knows the factories; for the rest of the world it
  uses what such places look like from space: a small, fixed hot spot (at most 8 detections a day
  in the same 1 km cell) that is there again on another day, like a gas flare or a steel plant. A real wildfire big
  enough to show here spreads over many detections and moves.
"""

import math
from collections import defaultdict
from datetime import datetime, timezone

from core.fire_marks import fire_level

WORLD_DAYS = 2  # the last 48 hours, about 5 MB from NASA FIRMS
WORLD_CELL = 0.01  # degrees (~1 km), the same cell as for Georgia
POINT_SOURCE_MAX = 8  # detections per day at a fixed industrial spot (2 passes x a few pixels)


def detected_utc(fire: dict) -> datetime:
    hhmm = fire["acq_time"].zfill(4)
    return datetime.strptime(f"{fire['acq_date']} {hhmm}", "%Y-%m-%d %H%M").replace(tzinfo=timezone.utc)


def group_world(detections: list[dict], cell: float = WORLD_CELL) -> list[dict]:
    """Detections in the same cell become one group: newest detection, count, strongest heat,
    and how many were seen on each day."""
    groups: dict[tuple[int, int], dict] = {}
    for fire in detections:
        lat, lon = float(fire["latitude"]), float(fire["longitude"])
        key = (math.floor(lat / cell), math.floor(lon / cell))
        frp = float(fire["frp"] or 0)
        group = groups.get(key)
        if group is None:
            groups[key] = group = {"fire": fire, "count": 0, "frp_max": 0.0, "per_day": defaultdict(int),
                                   "lat_sum": 0.0, "lon_sum": 0.0}
        group["count"] += 1
        group["frp_max"] = max(group["frp_max"], frp)
        group["per_day"][fire["acq_date"]] += 1
        group["lat_sum"] += lat
        group["lon_sum"] += lon
        if detected_utc(fire) > detected_utc(group["fire"]):
            group["fire"] = fire
    result = []
    for group in groups.values():
        n = group.pop("count")
        group["count"] = n
        group["lat"] = group.pop("lat_sum") / n
        group["lon"] = group.pop("lon_sum") / n
        group["per_day"] = dict(group["per_day"])
        result.append(group)
    return result


def likely_industrial(group: dict) -> bool:
    """A small fixed hot spot seen again on another day (gas flare, plant), not a spreading fire."""
    per_day = group["per_day"]
    return len(per_day) >= 2 and max(per_day.values()) <= POINT_SOURCE_MAX


def big_world_fires(detections: list[dict], now: datetime | None = None) -> list[dict]:
    """The groups worth showing abroad: large fires, plus likely industrial heat that is as hot.
    Each gets "industrial" (bool) and "level"."""
    now = now or datetime.now(timezone.utc)
    kept = []
    for group in group_world(detections):
        hours = (now - detected_utc(group["fire"])).total_seconds() / 3600
        level = fire_level(group["frp_max"], group["count"], hours)
        industrial = likely_industrial(group)
        if level != "large" and not (industrial and group["frp_max"] >= 40):
            continue  # small and medium fires in other countries are left out
        group["level"] = level
        group["industrial"] = industrial
        kept.append(group)
    return kept


def near(lat: float, lon: float, points: list[tuple[float, float]], km: float) -> bool:
    """Whether (lat, lon) is within `km` of any of `points` (rough, fine at these distances)."""
    for plat, plon in points:
        dy = (lat - plat) * 111.0
        dx = (lon - plon) * 111.0 * math.cos(math.radians(lat))
        if dx * dx + dy * dy <= km * km:
            return True
    return False
