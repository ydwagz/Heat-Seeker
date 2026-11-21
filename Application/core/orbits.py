"""Where the fire-spotting satellites are right now, from their published orbits (TLEs).

The orbits come from CelesTrak (celestrak.org), with a saved copy in data/satellites_tle.txt for
when there is no internet. Positions use Kepler's laws plus the main effect of Earth's flattening
(J2), which is accurate to a few tens of kilometres for a day-old orbit: plenty for drawing the
satellites around a globe.
"""

import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php"
SAVED_TLE = Path(__file__).parent.parent / "data" / "satellites_tle.txt"

# NORAD number -> short name. The first three carry VIIRS (the app's fire data comes from NOAA-21),
# the last two MODIS.
SATELLITES = {54234: "NOAA-21", 43013: "NOAA-20", 37849: "Suomi NPP", 27424: "Aqua", 25994: "Terra"}

MU = 398600.4418  # km^3/s^2, Earth's gravity
EARTH_RADIUS = 6378.137  # km, equator
MEAN_RADIUS = 6371.0  # km, for altitude
J2 = 1.08262668e-3


def parse_tle(line1: str, line2: str) -> dict:
    """Orbital elements from the two lines of a TLE."""
    year = int(line1[18:20])
    year += 2000 if year < 57 else 1900
    day = float(line1[20:32])
    epoch = datetime(year, 1, 1, tzinfo=timezone.utc) + timedelta(days=day - 1)
    return {
        "number": int(line2[2:7]),
        "epoch": epoch,
        "inc": math.radians(float(line2[8:16])),
        "raan": math.radians(float(line2[17:25])),
        "ecc": float("0." + line2[26:33].strip()),
        "argp": math.radians(float(line2[34:42])),
        "mean_anomaly": math.radians(float(line2[43:51])),
        "mean_motion": float(line2[52:63]),  # revolutions per day
    }


def parse_tle_text(text: str) -> list[dict]:
    """Every satellite in a 3-line TLE text (name, line 1, line 2), with its short name."""
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    satellites = []
    for i in range(len(lines) - 1):
        if lines[i].startswith("1 ") and lines[i + 1].startswith("2 "):
            elements = parse_tle(lines[i], lines[i + 1])
            elements["name"] = SATELLITES.get(elements["number"], lines[i - 1].strip() if i else "?")
            satellites.append(elements)
    return satellites


def fetch_tles(timeout: int = 20) -> list[dict]:
    """Current orbits from CelesTrak; the saved copy if that fails."""
    try:
        parts = []
        for number in SATELLITES:
            response = requests.get(CELESTRAK_URL, params={"CATNR": number, "FORMAT": "TLE"}, timeout=timeout)
            response.raise_for_status()
            parts.append(response.text)
        satellites = parse_tle_text("\n".join(parts))
        if len(satellites) == len(SATELLITES):
            return satellites
    except Exception:
        pass
    return saved_tles()


def saved_tles() -> list[dict]:
    return parse_tle_text(SAVED_TLE.read_text(encoding="utf-8"))


def _gmst(when: datetime) -> float:
    """Greenwich sidereal angle (radians): how far Earth has turned."""
    jd = when.timestamp() / 86400.0 + 2440587.5
    return math.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360.0)


def position(sat: dict, when: datetime) -> tuple[float, float, float]:
    """(latitude, longitude, altitude km) of the point under the satellite at `when` (UTC)."""
    n = sat["mean_motion"] * 2 * math.pi / 86400.0  # rad/s
    a = (MU / n**2) ** (1 / 3)
    e, inc = sat["ecc"], sat["inc"]
    p = a * (1 - e * e)
    dt = (when - sat["epoch"]).total_seconds()
    # Earth's flattening slowly turns the orbit plane (sun-synchronous) and the perigee
    k = 1.5 * n * J2 * (EARTH_RADIUS / p) ** 2
    raan = sat["raan"] - k * math.cos(inc) * dt
    argp = sat["argp"] + 0.5 * k * (5 * math.cos(inc) ** 2 - 1) * dt
    mean = (sat["mean_anomaly"] + n * dt) % (2 * math.pi)
    big_e = mean
    for _ in range(8):  # Kepler's equation
        big_e -= (big_e - e * math.sin(big_e) - mean) / (1 - e * math.cos(big_e))
    nu = 2 * math.atan2(math.sqrt(1 + e) * math.sin(big_e / 2), math.sqrt(1 - e) * math.cos(big_e / 2))
    r = a * (1 - e * math.cos(big_e))
    u = argp + nu  # angle from the ascending node
    # Earth-centred inertial position
    x = r * (math.cos(raan) * math.cos(u) - math.sin(raan) * math.sin(u) * math.cos(inc))
    y = r * (math.sin(raan) * math.cos(u) + math.cos(raan) * math.sin(u) * math.cos(inc))
    z = r * math.sin(u) * math.sin(inc)
    lon = math.atan2(y, x) - _gmst(when)
    lat = math.atan2(z, math.hypot(x, y))
    lon = (math.degrees(lon) + 540) % 360 - 180
    return math.degrees(lat), lon, r - MEAN_RADIUS


def track(sat: dict, when: datetime, minutes: float = 100, step: float = 2) -> list[tuple[float, float, float]]:
    """Positions over one orbit (about 100 minutes), starting at `when`."""
    count = int(minutes / step) + 1
    return [position(sat, when + timedelta(minutes=i * step)) for i in range(count)]
