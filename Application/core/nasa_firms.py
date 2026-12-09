import csv
import json
import math
import os
import sys
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
import truststore
from dotenv import load_dotenv

from core.shared import RequestGate, TimedCache

# Windows certificate store for HTTPS behind antivirus scanning; not on Android (see heat.py)
if sys.platform == "win32":
    truststore.inject_into_ssl()
load_dotenv(Path(__file__).parent.parent / ".env")  # Application/.env, wherever the app is started from

FIRMS_KEY = os.getenv("FIRMS_KEY")
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
SOURCE = "VIIRS_NOAA21_NRT"
DAYS = 5
GEORGIA_BBOX = "39.9,41.0,46.8,43.6"
COUNTRY_CODE = "ge"

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "HeatSeeker-student-project"


# The web version runs every visitor in one process: they share FIRMS answers for 10 minutes
# (FIRMS itself updates every few hours) and space their OpenStreetMap requests a second apart.
FIRMS_CACHE = TimedCache(600)
NOMINATIM_GATE = RequestGate(1.0)


def fetch_fires(bbox: str = GEORGIA_BBOX, days: int = DAYS, start: date | None = None) -> list[dict]:
    """Detections in `bbox`: the last `days` days, or `days` days from `start` (FIRMS allows 1-5).
    Each caller gets its own copies, so one visitor's changes never reach another's."""
    rows = FIRMS_CACHE.get((bbox, days, start), lambda: download_fires(bbox, days, start))
    return [dict(row) for row in rows]


def download_fires(bbox: str, days: int, start: date | None) -> list[dict]:
    url = f"{FIRMS_URL}/{FIRMS_KEY}/{SOURCE}/{bbox}/{days}"
    if start:
        url += f"/{start:%Y-%m-%d}"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    if not response.text.startswith("latitude"):
        # FIRMS answers errors (bad key, bad area) with plain text and status 200
        raise RuntimeError(f"FIRMS refused the request: {response.text.strip()[:200]}")
    return list(csv.DictReader(response.text.splitlines()))


def look_up_address(lat: str, lon: str, lang: str = "en") -> dict:
    NOMINATIM_GATE.wait()  # Nominatim allows at most 1 request per second, from all visitors together
    response = requests.get(
        NOMINATIM_URL,
        params={"lat": lat, "lon": lon, "format": "json", "accept-language": lang},
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("address", {})


# --- Which fires are in Georgia, and their place names ---------------------------
# FIRMS answers for a rectangle around Georgia, so it also returns fires in Armenia,
# Azerbaijan, Turkey and Russia. The outline settles most of them without the internet;
# OpenStreetMap (one request per second) is asked only for the names and the border zone.

BORDER_MARGIN_KM = 8.0  # the outline is simplified: nearer the border than this, OpenStreetMap decides
ADDRESS_FIELDS = ("village", "town", "city", "hamlet", "municipality", "county", "state", "region",
                  "country", "country_code")  # what place_name and the fire details use
MAX_SAVED_PLACES = 600  # oldest names are forgotten first


def cell_of(fire: dict) -> tuple[float, float]:
    """The ~1 km cell a detection falls in: detections of one fire share it, and so does its name."""
    return round(float(fire["latitude"]), 2), round(float(fire["longitude"]), 2)


def inside_ring(lat: float, lon: float, ring: list) -> bool:
    """Point-in-polygon test against a ring of [lon, lat] points."""
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def km_to_ring(lat: float, lon: float, ring: list) -> float:
    """Distance in km from a point to the nearest edge of a ring of [lon, lat] points."""
    kx, ky = 111.32 * math.cos(math.radians(lat)), 110.57  # km per degree here
    px, py = lon * kx, lat * ky
    best = math.inf
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        ax, ay, bx, by = x1 * kx, y1 * ky, x2 * kx, y2 * ky
        dx, dy = bx - ax, by - ay
        length = dx * dx + dy * dy
        t = 0.0 if length == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
        best = min(best, math.hypot(px - (ax + t * dx), py - (ay + t * dy)))
    return best


def where_is(lat: float, lon: float, ring: list, margin_km: float = BORDER_MARGIN_KM) -> str:
    """"inside" or "outside" Georgia when the outline is sure, "border" when OpenStreetMap must say."""
    if km_to_ring(lat, lon, ring) < margin_km:
        return "border"
    return "inside" if inside_ring(lat, lon, ring) else "outside"


class PlaceBook:
    """Addresses already looked up, saved between launches as one JSON string, so a fire that was
    named yesterday is named at once today."""

    def __init__(self, saved: str | None = None):
        try:
            places = json.loads(saved) if saved else {}
        except ValueError:
            places = {}
        self.places: dict[str, dict] = places if isinstance(places, dict) else {}
        self.changed = False

    @staticmethod
    def key(cell: tuple[float, float], lang: str) -> str:
        return f"{lang}|{cell[0]:.2f}|{cell[1]:.2f}"

    def get(self, cell: tuple[float, float], lang: str) -> dict | None:
        return self.places.get(self.key(cell, lang))

    def put(self, cell: tuple[float, float], lang: str, address: dict):
        key = self.key(cell, lang)
        self.places.pop(key, None)  # re-added at the end: the newest names are kept longest
        self.places[key] = {field: address[field] for field in ADDRESS_FIELDS if field in address}
        while len(self.places) > MAX_SAVED_PLACES:
            del self.places[next(iter(self.places))]
        self.changed = True

    def dumps(self) -> str:
        return json.dumps(self.places, ensure_ascii=False, separators=(",", ":"))


SHARED_PLACES = PlaceBook()  # every visitor's answers, while the server runs
SHARED_LOCK = threading.Lock()


def look_up_cells(spots: list[tuple[tuple[float, float], str, str]], lang: str, book: PlaceBook):
    """Yield (cell, address) for each (cell, lat, lon), saving every answer in `book`.
    A place another visitor of the web version already asked about is answered without a request;
    real requests are spaced a second apart by `look_up_address`."""
    for cell, lat, lon in spots:
        with SHARED_LOCK:
            address = SHARED_PLACES.get(cell, lang)
        if address is None:
            address = look_up_address(lat, lon, lang)
            with SHARED_LOCK:
                SHARED_PLACES.put(cell, lang, address)
        book.put(cell, lang, address)
        yield cell, book.get(cell, lang)


# --- Industrial heat ----------------------------------------------------------
# Satellites can't tell a smelter or a gas flare from a fire. A hot spot close to a
# known heat-producing site that keeps showing up on different days is labelled
# "likely industrial heat" instead of being counted as a fire.

INDUSTRIAL_SITES = json.loads(
    (Path(__file__).parent.parent / "data" / "industrial_sites.json").read_text(encoding="utf-8")
)["sites"]
SITE_RADIUS_KM = 2.0  # how close to a factory a hot spot must be
SAME_SPOT_KM = 1.0  # detections this close together count as the same spot
HISTORY_DAYS = 15  # how far back to look for earlier detections
MIN_DAYS_SEEN = 2  # seen on at least this many different days -> likely industrial


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance; accurate enough over a few kilometres."""
    x = (lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(x, lat2 - lat1) * 111.2


def nearby_site(lat: float, lon: float) -> dict | None:
    """The closest known industrial site within SITE_RADIUS_KM, if any."""
    site = min(INDUSTRIAL_SITES, key=lambda s: distance_km(lat, lon, s["lat"], s["lon"]))
    return site if distance_km(lat, lon, site["lat"], site["lon"]) <= SITE_RADIUS_KM else None


def fetch_history(lat: float, lon: float, days: int = HISTORY_DAYS) -> list[dict]:
    """Every detection in a ~10 km box around a point over the last `days` days (in 5-day requests)."""
    bbox = f"{lon - 0.06:.3f},{lat - 0.05:.3f},{lon + 0.06:.3f},{lat + 0.05:.3f}"
    today = datetime.now(timezone.utc).date()
    rows = []
    for offset in range(days - 1, -1, -DAYS):
        start = today - timedelta(days=offset)
        rows += fetch_fires(bbox, min(DAYS, offset + 1), start)
    return rows


def days_seen(lat: float, lon: float, detections: list[dict]) -> int:
    """On how many different days a hot spot was detected at (about) this spot."""
    return len(
        {
            d["acq_date"]
            for d in detections
            if distance_km(lat, lon, float(d["latitude"]), float(d["longitude"])) <= SAME_SPOT_KM
        }
    )


def place_name(address: dict) -> str:
    settlement = next(
        (address[k] for k in ("village", "town", "city", "hamlet", "municipality", "county") if k in address),
        None,
    )
    region = address.get("state")
    return ", ".join(part for part in (settlement, region) if part) or "Georgia"
