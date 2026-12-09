"""Shared day helpers: the weather picture for now or for a forecast day, day names, and one
row of the 7-day list."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

import flet as ft

from translations import MONTHS, WEEKDAYS
from ui.theme import BAND, DANGER_COLORS, FAINT, MINT, MUTED
from core.briefing import worst_day
from ui.widgets import display, image, rich, text, to_unit

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


# WMO weather codes reported by Open-Meteo
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
FOG_CODES = {45, 48}
WINDY_KMH = 30
RAIN_MIN_MM = 1.0  # less rain than this over a day still reads as a dry, cloudy day


def weather_icon_name(w: dict) -> str:
    """Which of the weathers.png icons fits the current weather, most noticeable condition first."""
    code = w.get("weather_code", 0)
    if code in SNOW_CODES:
        return "weather_snow.png"
    if code in RAIN_CODES:
        return "weather_rain.png"
    if w["wind_speed_10m"] >= WINDY_KMH:
        return "weather_wind.png"
    if not w["is_day"]:
        return "weather_night.png"
    if code in FOG_CODES or w["cloud_cover"] >= 60:
        return "weather_cloud.png"
    return "weather_sun.png"


def day_icon_name(day: dict) -> str:
    """Picture for a forecast day: snow or rain first, then strong wind, then cloud or sun.
    Days are always shown as daytime, so there is no night picture here."""
    code = day.get("code") or 0
    amount = day.get("rain_day")
    wet = amount is None or amount >= RAIN_MIN_MM  # the weather type alone counts a single drop as rain
    if code in SNOW_CODES and wet:
        return "weather_snow.png"
    if code in RAIN_CODES and wet:
        return "weather_rain.png"
    if day.get("wind", 0) >= WINDY_KMH:
        return "weather_wind.png"
    if code in FOG_CODES or code == 3 or code in RAIN_CODES or code in SNOW_CODES:  # fog, overcast, a few drops
        return "weather_cloud.png"
    return "weather_sun.png"  # clear, mainly clear or partly cloudy


def day_name(app: App, date: str, index: int, long: bool = False) -> str:
    """'Today' for the first forecast day, otherwise the weekday (short or long)."""
    if index == 0:
        return app.t("when.today")
    weekday = datetime.strptime(date, "%Y-%m-%d").weekday()
    return WEEKDAYS[app.lang]["long" if long else "short"][weekday]


def week_row(app: App, index: int, day: dict) -> ft.Control:
    """One day of the 7-day list, in date order. The danger is written as a word on its
    traffic-light colour; the Fire Weather Index behind it is in the tooltip."""
    t = app.t
    result = day["fwi"]
    color, tint = DANGER_COLORS[result.danger]
    date = datetime.strptime(day["date"], "%Y-%m-%d")
    is_today = index == 0
    # Today's row says "Today" instead of its weekday; its frame and soft green mark it too
    name = t("when.today") if is_today else WEEKDAYS[app.lang]["short"][date.weekday()]
    top_line = [text(name, size=17, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT)]
    when = ft.Column(
        [
            ft.Row(top_line, spacing=6, tight=True),
            text(f"{date.day} {MONTHS[app.lang][date.month - 1]}", size=13.5, color=MUTED, text_align=ft.TextAlign.LEFT),
        ],
        spacing=0, tight=True, width=94,
    )
    top = day.get("tmax")
    temperature = ft.Column(
        [
            display(f"{to_unit(top, app.unit):.0f}°" if top is not None else "–", size=24, weight=ft.FontWeight.W_600),
            text(t("week.max"), size=11.5, color=FAINT),
        ],
        spacing=0, tight=True, width=40, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    danger = ft.Container(
        ft.Row(
            [
                ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                ft.Container(
                    text(t(f"danger.{result.danger}"), size=14.5 if app.lang == "en" else 13, color=color,
                         weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
                    expand=True,
                ),
            ],
            spacing=6,
        ),
        bgcolor=tint, border_radius=10, expand=True,
        padding=ft.Padding.symmetric(horizontal=8, vertical=9),
    )
    return ft.Container(
        ft.Row(
            [when, image("weather/" + day_icon_name(day), 32), temperature, danger],
            spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=MINT if is_today else None,
        border=ft.Border.all(2, BAND) if is_today else None,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=6, vertical=7),
        tooltip=f"{t(f'danger.{result.danger}')} · FWI {result.fwi:.1f}",
    )


CALM_LEVELS = ("Very low", "Low")


def week_summary(app: App, week: list[dict]) -> list[ft.TextSpan]:
    """The week in one line: its worst day, or that it stays calm all week."""
    t = app.t
    worst = worst_day(week)
    level = week[worst]["fwi"].danger
    if level in CALM_LEVELS:
        return rich(t("door.week_calm"), bold_color=DANGER_COLORS["Very low"][0])
    line = t("door.week_text", day=day_name(app, week[worst]["date"], worst, long=True), level=t(f"danger.{level}"))
    return rich(line, bold_color=DANGER_COLORS[level][0])
