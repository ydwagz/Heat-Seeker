"""Temperature change alerts."""

from datetime import datetime, timedelta

import pytest

from core.alerts import SHIFT_C, hourly_series, temperature_shifts
from translations import STRINGS

START = datetime(2026, 7, 1)


def series_from(days: list[list[float]]) -> dict:
    """Hourly temperatures from a list of 24-hour days starting at START."""
    return {START + timedelta(days=d, hours=h): t for d, day in enumerate(days) for h, t in enumerate(day)}


def normal_day(base: float = 20.0) -> list[float]:
    # Cool morning, warm afternoon: a 12 degC swing within the day, the same every day
    return [base - 6 + 12 * max(0.0, 1 - abs(h - 15) / 9) for h in range(24)]


def test_normal_daily_swing_never_alerts():
    days = [normal_day() for _ in range(5)]
    assert temperature_shifts(series_from(days), now=START) == []


def test_cold_front_alerts_once_that_day():
    days = [normal_day(), normal_day(), normal_day(base=11.0), normal_day(base=11.0)]
    alerts = temperature_shifts(series_from(days), now=START + timedelta(days=1))
    assert len(alerts) == 1  # day 3 is 9 degC colder all day; day 4 is like day 3 again
    alert = alerts[0]
    assert alert["when"] == START + timedelta(days=2, hours=9)  # the first daytime hour
    assert alert["change"] == pytest.approx(-9.0)
    assert alert["temp"] == days[2][9]


def test_heat_wave_alerts():
    days = [normal_day(), normal_day(base=28.0)]
    (alert,) = temperature_shifts(series_from(days), now=START)
    assert alert["change"] == pytest.approx(8.0)


def test_small_change_is_ignored():
    days = [normal_day(), normal_day(base=20.0 + SHIFT_C - 0.5)]
    assert temperature_shifts(series_from(days), now=START) == []


def test_no_alerts_at_night():
    day1 = [20.0] * 24
    day2 = [20.0] * 24
    for h in (0, 1, 2, 3, 22, 23):
        day2[h] = 5.0  # a big change, but only at night
    assert temperature_shifts(series_from([day1, day2]), now=START) == []


def test_only_after_now_and_within_days_ahead():
    days = [normal_day()] + [normal_day(base=30.0 if d % 2 else 20.0) for d in range(1, 8)]
    series = series_from(days)
    now = START + timedelta(days=1, hours=12)  # 2 July, after 12:00: that day's 9:00 has passed
    alerts = temperature_shifts(series, now=now, days_ahead=3)
    assert all(now < a["when"] <= now + timedelta(days=3) for a in alerts)
    assert [a["when"].day for a in alerts] == [2, 3, 4, 5]  # 2 July still alerts, at 13:00; the window ends 5 July 12:00
    assert alerts[0]["when"].hour == 13


def test_hourly_series_reads_days():
    days = [{"date": "2026-07-01", "hours": [float(h) for h in range(24)]}, {"date": "2026-07-02"}]
    series = hourly_series(days)
    assert len(series) == 24
    assert series[datetime(2026, 7, 1, 13)] == 13.0


def test_texts_exist():
    for lang in ("en", "ka"):
        for key in ("alert.title_up", "alert.title_down", "alert.body_up", "alert.body_down"):
            assert "{temp}" in STRINGS[lang][key] or "title" in key
