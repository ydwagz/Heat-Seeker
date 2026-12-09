"""The plain-language facts behind Today and Forecast."""

from types import SimpleNamespace

import pytest

from core import briefing
from translations import STRINGS

LEVELS = ["Very low", "Low", "Moderate", "High", "Very high", "Extreme"]


def day(rain=0.0, forecast=False, fwi=0.0):
    return {"rain": rain, "forecast": forecast, "fwi": SimpleNamespace(fwi=fwi)}


def test_dry_days_counts_back_from_today_to_the_last_rain():
    days = [day(rain=6.0)] + [day() for _ in range(11)] + [day(forecast=True), day(rain=9, forecast=True)]
    assert briefing.dry_days(days) == 12


def test_dry_days_is_zero_when_it_rained_today():
    assert briefing.dry_days([day(), day(rain=3.0, forecast=True)]) == 0


def test_a_little_drizzle_still_counts_as_dry():
    assert briefing.dry_days([day(rain=5), day(rain=0.4), day(forecast=True)]) == 2


def test_worst_day_is_the_highest_index_and_the_first_on_ties():
    week = [day(fwi=3), day(fwi=40), day(fwi=12), day(fwi=40)]
    assert briefing.worst_day(week) == 1


def test_distance_from_tbilisi_to_sagarejo():
    assert briefing.distance_km(41.7151, 44.8271, 41.73, 45.33) == pytest.approx(42, abs=3)


def test_nearest_fire():
    groups = [{"fire": {"latitude": "42.27", "longitude": "42.62"}},
              {"fire": {"latitude": "41.73", "longitude": "45.33"}}]
    assert briefing.nearest_km(41.7151, 44.8271, groups) == pytest.approx(42, abs=3)
    assert briefing.nearest_km(41.7151, 44.8271, []) is None


@pytest.mark.parametrize("percent, level", [
    (0, "Very low"), (0.9, "Very low"), (1, "Low"), (4.9, "Low"), (5, "Moderate"),
    (20, "High"), (35, "Very high"), (50, "Extreme"), (100, "Extreme"),
])
def test_simulation_level(percent, level):
    assert briefing.sim_level(percent) == level


@pytest.mark.parametrize("level", LEVELS)
def test_every_level_has_a_few_actions_in_both_languages(level):
    actions = briefing.ACTIONS[level]
    assert 3 <= len(actions) <= 4
    for icon, key in actions:
        assert icon in briefing.ACTION_ICONS
        assert key in STRINGS["en"] and key in STRINGS["ka"]
