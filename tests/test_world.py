"""Worldwide fires, the globe drawing and satellite orbits."""

import math
from datetime import datetime, timedelta, timezone

import pytest

from core.orbits import parse_tle, position, saved_tles, track
from core.world_fires import big_world_fires, group_world, likely_industrial, near

NOW = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)


def detection(lat, lon, frp, day="2026-11-21", hhmm="1000"):
    return {"latitude": str(lat), "longitude": str(lon), "frp": str(frp), "acq_date": day, "acq_time": hhmm}


# --- world fires ------------------------------------------------------------------------------

def test_nearby_detections_are_one_group():
    groups = group_world([detection(10.001, 20.001, 5), detection(10.004, 20.003, 50, hhmm="1100")])
    (group,) = groups
    assert group["count"] == 2 and group["frp_max"] == 50
    assert group["fire"]["acq_time"] == "1100"  # the newest


def test_small_fires_abroad_are_left_out():
    small = [detection(5.0, 20.0, 3)]
    big = [detection(6.0, 21.0, 80)]
    spreading = [detection(7.0, 22.0 + i * 0.001, 5) for i in range(6)]
    kept = big_world_fires(small + big + spreading, now=NOW)
    assert {round(g["lat"]) for g in kept} == {6, 7}
    assert all(g["level"] == "large" and not g["industrial"] for g in kept)


def test_fixed_hot_spot_seen_on_two_days_is_industrial():
    flare = [detection(28.9, 9.9, 60, day="2026-11-20"), detection(28.9, 9.9, 55, day="2026-11-21")]
    (group,) = big_world_fires(flare, now=NOW)
    assert group["industrial"]


def test_a_big_spreading_fire_is_not_industrial():
    fire = [detection(8.0, 25.0 + i * 0.0005, 30, day=d) for d in ("2026-11-20", "2026-11-21") for i in range(12)]
    (group,) = group_world(fire)
    assert not likely_industrial(group)


def test_near():
    assert near(42.0, 44.0, [(42.01, 44.01)], km=3)
    assert not near(42.0, 44.0, [(42.5, 44.5)], km=3)


# --- orbits -----------------------------------------------------------------------------------

LINE1 = "1 54234U 22150A   26325.21487710  .00000051  00000+0  44933-4 0  9998"
LINE2 = "2 54234  98.7216 261.4478 0002792  97.7463 262.4031 14.19560304208822"


def test_parse_tle():
    sat = parse_tle(LINE1, LINE2)
    assert sat["number"] == 54234
    assert sat["epoch"].date() == datetime(2026, 11, 21).date()
    assert math.degrees(sat["inc"]) == pytest.approx(98.7216)
    assert sat["mean_motion"] == pytest.approx(14.19560304)


def test_polar_orbit_altitude_and_reach():
    sat = parse_tle(LINE1, LINE2)
    points = track(sat, sat["epoch"], minutes=102, step=1)
    assert all(800 < alt < 870 for _, _, alt in points)
    assert max(lat for lat, _, _ in points) == pytest.approx(180 - 98.72, abs=0.5)  # sun-synchronous


def test_one_orbit_takes_about_101_minutes():
    sat = parse_tle(LINE1, LINE2)
    a = position(sat, sat["epoch"])
    b = position(sat, sat["epoch"] + timedelta(minutes=1440 / 14.1956))
    assert a[0] == pytest.approx(b[0], abs=0.6)  # same latitude after one revolution


def test_saved_orbits_cover_the_five_satellites():
    names = {s["name"] for s in saved_tles()}
    assert names == {"NOAA-21", "NOAA-20", "Suomi NPP", "Aqua", "Terra"}
