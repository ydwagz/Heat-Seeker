"""Temperature change alerts: warn when it gets much warmer or colder than the day before.

The comparison is with the same hour of the previous day, so the normal warming of every
morning and cooling of every evening never counts; only a real change in the weather does,
such as a cold front or a heat wave arriving.
"""

from datetime import datetime, time, timedelta

SHIFT_C = 6.0  # this much warmer or colder than at the same hour yesterday
AWAKE_FROM, AWAKE_UNTIL = 9, 21  # the daytime hours compared (night changes are ignored)
DAYS_AHEAD = 3  # how far ahead alerts are written (days after today)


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


def daily_shifts(series: dict[datetime, float], now: datetime, days_ahead: int = DAYS_AHEAD) -> list[dict]:
    """Days from today to `days_ahead` on which some daytime hour (AWAKE_FROM..AWAKE_UNTIL) will be
    SHIFT_C or more warmer or colder than the same hour the day before. For each such day, the
    hour with the biggest change. The warning itself goes out at the time the user picked.

    Returns a list of {"date": date, "peak": datetime, "temp": deg C, "change": deg C (+ = warmer)}.
    """
    found = []
    for offset in range(days_ahead + 1):
        day = now.date() + timedelta(days=offset)
        best = None
        for hour in range(AWAKE_FROM, AWAKE_UNTIL + 1):
            when = datetime.combine(day, time(hour))
            yesterday = series.get(when - timedelta(days=1))
            if when not in series or yesterday is None:
                continue
            change = series[when] - yesterday
            if best is None or abs(change) > abs(best["change"]):
                best = {"date": day, "peak": when, "temp": series[when], "change": change}
        if best and abs(best["change"]) >= SHIFT_C:
            found.append(best)
    return found
