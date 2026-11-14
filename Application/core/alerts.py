"""Temperature change alerts: warn when it gets much warmer or colder than the day before.

The comparison is with the same hour of the previous day, so the normal warming of every
morning and cooling of every evening never counts; only a real change in the weather does,
such as a cold front or a heat wave arriving.
"""

from datetime import datetime, timedelta

SHIFT_C = 6.0  # this much warmer or colder than at the same hour yesterday
AWAKE_FROM, AWAKE_UNTIL = 9, 21  # alerts only between 9:00 and 21:00, never at night
DAYS_AHEAD = 3  # how far ahead alerts are written


def hourly_series(days: list[dict]) -> dict[datetime, float]:
    """Temperature per local hour from forecast days that carry an `hours` list (24 values)."""
    series = {}
    for day in days:
        hours = day.get("hours")
        if not hours:
            continue
        midnight = datetime.strptime(day["date"], "%Y-%m-%d")
        for h, temp in enumerate(hours):
            if temp is not None:
                series[midnight + timedelta(hours=h)] = temp
    return series


def temperature_shifts(series: dict[datetime, float], now: datetime, days_ahead: int = DAYS_AHEAD) -> list[dict]:
    """Alerts for the coming days: at most one per day, at the first daytime hour after `now`
    whose temperature differs from the same hour the day before by SHIFT_C or more.

    Returns a list of {"when": datetime, "temp": deg C, "change": deg C (positive = warmer)}.
    """
    alerts = []
    alerted_days = set()
    end = now + timedelta(days=days_ahead)
    for when in sorted(series):
        if when <= now or when > end or when.date() in alerted_days:
            continue
        if not AWAKE_FROM <= when.hour <= AWAKE_UNTIL:
            continue
        yesterday = series.get(when - timedelta(days=1))
        if yesterday is None:
            continue
        change = series[when] - yesterday
        if abs(change) >= SHIFT_C:
            alerts.append({"when": when, "temp": series[when], "change": change})
            alerted_days.add(when.date())
    return alerts
