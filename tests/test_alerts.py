"""Temperature change alerts."""

from datetime import date, datetime, timedelta

import pytest

from core.alerts import SHIFT_C, daily_shifts, hourly_series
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
    assert daily_shifts(series_from(days), now=START) == []


def test_cold_front_gives_one_warning_for_that_day():
    days = [normal_day(), normal_day(), normal_day(base=11.0), normal_day(base=11.0)]
    shifts = daily_shifts(series_from(days), now=START + timedelta(days=1))
    assert len(shifts) == 1  # day 3 is 9 degC colder all day; day 4 is like day 3 again
    (shift,) = shifts
    assert shift["date"] == date(2026, 7, 3)
    assert shift["change"] == pytest.approx(-9.0)
    assert shift["temp"] == days[2][shift["peak"].hour]


def test_the_biggest_change_of_the_day_is_kept():
    day2 = normal_day()
    day2[16] += 10  # a hot afternoon spike
    shifts = daily_shifts(series_from([normal_day(), day2]), now=START)
    assert shifts[0]["peak"].hour == 16
    assert shifts[0]["change"] == pytest.approx(10.0)


def test_heat_wave_alerts():
    days = [normal_day(), normal_day(base=28.0)]
    (shift,) = daily_shifts(series_from(days), now=START)
    assert shift["change"] == pytest.approx(8.0)


def test_small_change_is_ignored():
    days = [normal_day(), normal_day(base=20.0 + SHIFT_C - 0.5)]
    assert daily_shifts(series_from(days), now=START) == []


def test_night_changes_are_ignored():
    day1 = [20.0] * 24
    day2 = [20.0] * 24
    for h in (0, 1, 2, 3, 22, 23):
        day2[h] = 5.0  # a big change, but only at night
    assert daily_shifts(series_from([day1, day2]), now=START) == []


def test_only_today_to_days_ahead():
    days = [normal_day()] + [normal_day(base=30.0 if d % 2 else 20.0) for d in range(1, 8)]
    now = START + timedelta(days=1, hours=12)  # 2 July, midday
    shifts = daily_shifts(series_from(days), now=now, days_ahead=3)
    assert [s["date"].day for s in shifts] == [2, 3, 4, 5]  # today and the 3 days after


def test_hourly_series_reads_days():
    days = [{"date": "2026-07-01", "hours": [float(h) for h in range(24)]}, {"date": "2026-07-02"}]
    series = hourly_series(days)
    assert len(series) == 24
    assert series[datetime(2026, 7, 1, 13)] == 13.0


def test_texts_exist():
    for lang in ("en", "ka"):
        for key in ("alert.body_up", "alert.body_down"):
            assert "{temp}" in STRINGS[lang][key] and "{time}" in STRINGS[lang][key]
