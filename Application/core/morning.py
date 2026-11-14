"""The 8:00 morning message: what the day's weather means for going outside.

Each forecast day becomes one piece of advice. The rules are checked from the most serious
to the most pleasant, so a stormy or dangerously hot day never gets "good for the beach".
"""

from core.heat import heat_risk_checker

MORNING_HOUR = 8  # local time the message arrives
STORM_CODES = {95, 96, 99}  # WMO weather codes for thunderstorms
SNOW_CODES = {71, 73, 75, 77, 85, 86}
STRONG_WIND_KMH = 50  # gusty enough to break branches: stay in
OUTING_WIND_KMH = 30  # above this a day at the beach or in a tent is unpleasant
DRY_MM = 1.0  # less rain than this over the day counts as dry
RAINY_MM = 5.0  # enough rain to need an umbrella
BEACH_FROM_C = 27
CAMPING_FROM_C = 15
WARM_MORNING_C = 10  # nights colder than a 10 degC morning are too cold for a tent
WALK_FROM_C = 12
COLD_BELOW_C = 5
HIGH_FIRE_DANGER = {"High", "Very high", "Extreme"}

ADVICE_KEYS = ("storm", "heat", "snow", "rain", "fire", "beach", "camping", "walk", "cold", "ok")


def morning_advice(day: dict) -> str:
    """Advice for one day, as one of ADVICE_KEYS.

    `day` needs: tmax (deg C), rh (noon humidity, %), wind_max (km/h, falls back to the noon
    wind), rain_day (mm over the day), code (WMO weather code), danger (EFFIS class) and
    morning_temp (deg C at 8:00, for whether the night is warm enough to camp).
    """
    tmax = day.get("tmax")
    if tmax is None:
        tmax = day.get("temp", 15.0)
    rh = day.get("rh", 50.0)
    wind = day.get("wind_max")
    if wind is None:
        wind = day.get("wind", 0.0)
    rain = day.get("rain_day") or 0.0
    code = day.get("code") or 0
    danger = day.get("danger")
    morning = day.get("morning_temp")
    if morning is None:
        morning = tmax - 8  # a typical gap between the morning and the afternoon

    if code in STORM_CODES or wind >= STRONG_WIND_KMH:
        return "storm"
    if heat_risk_checker(tmax, rh)["level"] in ("Danger", "Extreme Danger"):
        return "heat"
    if code in SNOW_CODES and rain >= DRY_MM:
        return "snow"
    if rain >= RAINY_MM:
        return "rain"
    if danger in HIGH_FIRE_DANGER:
        return "fire"
    dry_and_calm = rain < DRY_MM and wind < OUTING_WIND_KMH
    if dry_and_calm and tmax >= BEACH_FROM_C:
        return "beach"
    if dry_and_calm and tmax >= CAMPING_FROM_C and morning >= WARM_MORNING_C:
        return "camping"
    if dry_and_calm and tmax >= WALK_FROM_C:
        return "walk"
    if tmax < COLD_BELOW_C:
        return "cold"
    return "ok"
