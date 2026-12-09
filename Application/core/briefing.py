"""The plain-language facts behind Today and Forecast: what to do at each danger level, how long
it has been dry, the worst day of the week, how far the nearest fire is, and how bad a simulated
fire would be. No interface code here, so it can be tested on its own."""

from __future__ import annotations

import math

DRY_MM = 1.0  # less rain than this in a day still leaves the forest floor dry
EARTH_KM = 6371.0

# What anyone can do at each danger level, most important first: (icon name, translation key).
# The icon names are mapped to pictures by the interface (ui/today.py).
ACTION_ICONS = {"check", "flame", "noflame", "cig", "drop", "bottle", "car", "bag"}
ACTIONS: dict[str, list[tuple[str, str]]] = {
    "Very low": [("check", "act.Very low.1"), ("flame", "act.Very low.2"), ("cig", "act.Very low.3")],
    "Low": [("check", "act.Low.1"), ("flame", "act.Low.2"), ("cig", "act.Low.3")],
    "Moderate": [("flame", "act.Moderate.1"), ("drop", "act.Moderate.2"), ("cig", "act.Moderate.3"),
                 ("bottle", "act.bottle")],
    "High": [("noflame", "act.High.1"), ("cig", "act.High.2"), ("bottle", "act.bottle")],
    "Very high": [("noflame", "act.Very high.1"), ("cig", "act.Very high.2"), ("car", "act.car"),
                  ("bottle", "act.bottle")],
    "Extreme": [("noflame", "act.Extreme.1"), ("car", "act.car"), ("bottle", "act.bottle"),
                ("bag", "act.Extreme.4")],
}


def dry_days(days: list[dict]) -> int:
    """Days in a row without rain, counting back from today (the first forecast day)."""
    today = next((i for i, d in enumerate(days) if d.get("forecast")), len(days) - 1)
    count = 0
    for d in reversed(days[: today + 1]):
        if (d.get("rain") or 0.0) >= DRY_MM:
            break
        count += 1
    return count


def worst_day(week: list[dict]) -> int:
    """Index of the most dangerous day (highest Fire Weather Index), the earliest on a tie."""
    return max(range(len(week)), key=lambda i: (week[i]["fwi"].fwi, -i))


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance over the Earth's surface."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(a))


def nearest_km(lat: float, lon: float, groups: list[dict]) -> float | None:
    """Distance to the closest fire group, or None when there are none."""
    distances = [
        distance_km(lat, lon, float(g["fire"]["latitude"]), float(g["fire"]["longitude"])) for g in groups
    ]
    return min(distances) if distances else None


def sim_level(avg_percent: float) -> str:
    """How bad a simulated fire is, on the same six steps as the fire danger, from the share of
    the forest that burns on average."""
    for limit, level in ((1, "Very low"), (5, "Low"), (20, "Moderate"), (35, "High"), (50, "Very high")):
        if avg_percent < limit:
            return level
    return "Extreme"
