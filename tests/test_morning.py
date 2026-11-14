"""Advice in the 8:00 morning message."""

import pytest

from core.morning import ADVICE_KEYS, morning_advice
from translations import STRINGS


def day(**overrides):
    base = {"tmax": 20.0, "rh": 50.0, "wind_max": 10.0, "rain_day": 0.0, "code": 1, "danger": "Low",
            "morning_temp": 12.0}
    base.update(overrides)
    return base


@pytest.mark.parametrize(
    "overrides, advice",
    [
        ({}, "camping"),  # 20 degC, dry and calm, mild morning
        ({"morning_temp": 3.0}, "walk"),  # warm afternoon, but too cold a night for a tent
        ({"tmax": 13.0, "morning_temp": 5.0}, "walk"),
        ({"tmax": 30.0, "rh": 30.0}, "beach"),
        ({"tmax": 30.0, "rh": 30.0, "wind_max": 35.0}, "ok"),  # too windy for the beach
        ({"tmax": 30.0, "rh": 30.0, "rain_day": 2.0}, "ok"),  # showers
        ({"code": 95}, "storm"),  # thunderstorm
        ({"wind_max": 55.0}, "storm"),
        ({"tmax": 40.0, "rh": 40.0}, "heat"),  # heat index well into Danger
        ({"tmax": 40.0, "rh": 40.0, "code": 95}, "storm"),  # a storm is the bigger danger
        ({"code": 73, "rain_day": 3.0, "tmax": -2.0}, "snow"),
        ({"code": 73, "rain_day": 0.2, "tmax": -2.0}, "cold"),  # a few flakes
        ({"rain_day": 8.0}, "rain"),
        ({"danger": "High"}, "fire"),
        ({"danger": "Extreme", "tmax": 30.0, "rh": 20.0}, "fire"),  # never "good for the beach" then
        ({"tmax": 2.0}, "cold"),
        ({"tmax": 10.0}, "ok"),
    ],
)
def test_advice(overrides, advice):
    assert morning_advice(day(**overrides)) == advice


def test_missing_values_fall_back():
    # No daily max wind or top temperature: use the noon values instead of failing
    assert morning_advice({"temp": 20.0, "wind": 5.0, "rh": 50.0}) == "camping"  # morning guessed at 12 degC
    assert morning_advice({"temp": 16.0, "wind": 5.0, "rh": 50.0}) == "walk"  # morning guessed at 8 degC


@pytest.mark.parametrize("lang", ["en", "ka"])
def test_every_advice_has_text(lang):
    for key in ADVICE_KEYS:
        assert STRINGS[lang][f"morning.advice.{key}"]
