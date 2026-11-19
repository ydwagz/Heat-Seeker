"""How a satellite fire is drawn on the map: a dot whose colour and size follow the fire.

Three things decide it:
- size: the strongest heat the satellite measured there (fire radiative power, MW);
- spread: how many detections fell in the same ~1 km cell (more = a wider burning area);
- time: hours since the newest detection (an older fire is drawn one step calmer and paler).
"""

import math

LEVELS = ("small", "medium", "large")
COLORS = {"small": "#F2C230", "medium": "#EE7B30", "large": "#D63A2F"}  # yellow, orange, red

MEDIUM_MW = 10.0  # a typical field or grass fire measures a few MW
LARGE_MW = 40.0
MEDIUM_SPREAD = 3  # detections in the same cell
LARGE_SPREAD = 6
OLD_HOURS = 24

MIN_DOT = 10.0
MAX_DOT = 26.0


def fire_level(power_mw: float, detections: int, hours_ago: float) -> str:
    if power_mw >= LARGE_MW or detections >= LARGE_SPREAD:
        step = 2
    elif power_mw >= MEDIUM_MW or detections >= MEDIUM_SPREAD:
        step = 1
    else:
        step = 0
    if hours_ago > OLD_HOURS:
        step = max(0, step - 1)
    return LEVELS[step]


def dot_size(power_mw: float, detections: int) -> float:
    """Diameter in pixels: grows with the heat and the spread, slowly (log), within MIN..MAX."""
    grow = 2.6 * math.log2(1 + max(0.0, power_mw)) + 2.5 * math.log2(max(1, detections))
    return round(min(MAX_DOT, MIN_DOT + grow), 1)


def fire_mark(power_mw: float, detections: int, hours_ago: float) -> dict:
    """Colour, diameter and opacity of one fire's dot."""
    level = fire_level(power_mw, detections, hours_ago)
    return {
        "level": level,
        "color": COLORS[level],
        "size": dot_size(power_mw, detections),
        "opacity": 1.0 if hours_ago <= OLD_HOURS else 0.6,
    }
