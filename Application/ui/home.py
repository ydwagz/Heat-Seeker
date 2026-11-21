"""Home screen: weather, fire danger gauge, fire cases, next 7 days, shortcuts."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

import flet as ft

from core.heat import heat_risk_checker
from translations import MONTHS, WEEKDAYS
from ui.dial import DangerDial
from ui.fires import real_fires
from ui.forest import case_level
from ui.theme import (
    BAND,
    CARD,
    CASE_ICONS,
    CASE_TINTS,
    DANGER_COLORS,
    FAINT,
    FIRES_HAPPENING,
    FIRE_SPREAD,
    FLAME,
    FLAME_TINT,
    FOREST,
    HEAT_TINTS,
    LINE,
    MINT,
    MUTED,
    PANEL,
    RISK_COLORS,
    SIDE_COLUMN,
)
from ui.widgets import card, display, icon_badge, image, pill, text, to_unit

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App



def metric_label(value: str) -> ft.Text:
    return text(value, size=12, color=MUTED, weight=ft.FontWeight.W_500)


def metric(icon: ft.IconData, label: ft.Text | None, value: ft.Text, color: str = MUTED, name: str = "") -> ft.Control:
    """One column of the Humidity / Wind / Clouds strip: a clear icon and the number. Only the wind
    has a small line under it (its direction); the name is in the tooltip."""
    parts = [ft.Icon(icon, color=color, size=24), ft.Container(height=2), value]
    if label is not None:
        parts.append(label)
    return ft.Container(
        ft.Column(parts, spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        expand=True,
        tooltip=name or None,
    )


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


class WeatherPanel:
    """Home: temperature, weather picture, heat risk, feels-like and conditions."""

    def __init__(self, app: App, sign: "DangerSign"):
        self.app = app
        t = app.t
        self.degrees = display("–", size=72, text_align=ft.TextAlign.LEFT, style=ft.TextStyle(height=1.0))
        self.picture = ft.Container(width=64, height=64, alignment=ft.Alignment.CENTER)
        self.feels = text("", size=13, color=MUTED, text_align=ft.TextAlign.LEFT)
        self.heat_label = text("", size=16, weight=ft.FontWeight.W_600)
        self.heat_pill = pill(self.heat_label, FOREST, MINT, ft.CupertinoIcons.THERMOMETER)
        self.heat_pill.visible = False
        self.humidity, self.wind, self.clouds = (
            # Georgian units are longer ("კმ/სთ"), so the numbers step down to stay on one line
            display("–", size=26 if app.lang == "en" else 20, weight=ft.FontWeight.W_600) for _ in range(3)
        )
        self.wind_label = metric_label("")  # only the direction the wind comes from, e.g. "NW"
        self.updated = text("", size=12.5, color=FAINT)
        stats = ft.Container(
            ft.Row(
                [
                    metric(ft.CupertinoIcons.DROP, None, self.humidity, "#2563EB", t("weather.humidity")),
                    metric(ft.CupertinoIcons.WIND, self.wind_label, self.wind, "#0D9488", t("weather.wind")),
                    metric(ft.CupertinoIcons.CLOUD, None, self.clouds, "#475569", t("weather.clouds")),
                ],
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            bgcolor=PANEL,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=4, vertical=10),
        )
        # The time of the reading sits under the picture, so it costs no extra line
        picture = ft.Column(
            [self.picture, self.updated],
            spacing=2, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        # Three columns: temperature with feels-like under it; the gauge; the weather picture with the
        # time of the reading under it. The heat pill is centred on its own line below, so a long
        # label ("Extreme caution") is never cut off.
        top = ft.Row(
            [
                ft.Column([self.degrees, self.feels], spacing=2, tight=True, width=SIDE_COLUMN),
                ft.Container(sign.control, expand=True, alignment=ft.Alignment.CENTER),
                ft.Container(picture, width=SIDE_COLUMN, alignment=ft.Alignment.TOP_CENTER),
            ],
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=4,
        )
        # Placed in the Home card by Views, above the fire cases
        self.content = ft.Column(
            [
                top,
                ft.Row([self.heat_pill], alignment=ft.MainAxisAlignment.CENTER),
                stats,
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def render(self):
        app, t, w = self.app, self.app.t, self.app.weather
        self.feels.spans = []
        if app.weather_status == "error":
            self.feels.value = t("weather.error")
            self.updated.value = ""
            return
        if w is None:
            self.feels.value = t("weather.loading")
            return
        risk = heat_risk_checker(w["temperature_2m"], w["relative_humidity_2m"])
        self.degrees.value = f"{to_unit(w['temperature_2m'], app.unit):.0f}°"
        # Fits the side column: "9°" big, "38°" a little smaller, "104°" or "-12°" smaller again
        self.degrees.size = {2: 72, 3: 68}.get(len(self.degrees.value), 52)
        self.feels.value = t("weather.feels_only", temp=f"{to_unit(risk['hi_c'], app.unit):.0f}")
        self.heat_label.value = t(f"risk.{risk['level']}")
        self.heat_label.color = RISK_COLORS[risk["level"]]
        self.heat_pill.content.controls[0].color = RISK_COLORS[risk["level"]]
        self.heat_pill.bgcolor = HEAT_TINTS[risk["level"]]
        self.heat_pill.visible = True
        self.picture.content = image("weather/" + weather_icon_name(w), 64)
        self.humidity.value = f"{w['relative_humidity_2m']}%"
        self.wind.value = t("weather.wind_value", speed=f"{w['wind_speed_10m']:.0f}")
        self.wind_label.value = app.compass(w["wind_direction_10m"])
        self.clouds.value = f"{w['cloud_cover']}%"
        if app.weather_status == "loading":
            self.updated.value = t("weather.updating")
        else:
            self.updated.value = w["time"][-5:]


def shortcut(badge: ft.Container, heading: ft.Text, detail: ft.Text | None, on_click) -> ft.Container:
    """A white card that takes the user to another screen."""
    heading.text_align = ft.TextAlign.LEFT
    if detail is not None:
        detail.text_align = ft.TextAlign.LEFT
    return card(
        ft.Row(
            [
                badge,
                ft.Column([heading] + ([detail] if detail is not None else []), spacing=2, expand=True),
                ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, color=FAINT, size=16),
            ],
            spacing=14,
        ),
        on_click=on_click,
        ink=True,
        padding=ft.Padding.symmetric(horizontal=16, vertical=18),
    )


class Shortcuts:
    """Home: the card that leads to Fires Happening."""

    def __init__(self, app: App):
        self.app = app
        self.fires_icon = ft.Icon(ft.CupertinoIcons.MAP, color=FOREST, size=21)
        self.fires_badge = icon_badge(self.fires_icon, size=42)
        self.fires_title = text("", size=16, weight=ft.FontWeight.W_600)
        self.control = shortcut(
            self.fires_badge, self.fires_title, None, lambda e: app.go_to(FIRES_HAPPENING),
        )

    def render(self):
        app, t = self.app, self.app.t
        fires = app.fires
        if fires["status"] in ("nasa_error", "lookup_error"):
            self.fires_title.value = t("home.fires_unavailable")
        elif fires["status"] != "done":
            self.fires_title.value = t("home.fires_loading")
        elif not real_fires(fires["groups"]):
            self.fires_title.value = t("home.fires_none")
        elif len(real_fires(fires["groups"])) == 1:
            self.fires_title.value = t("home.fires_one")
        else:
            self.fires_title.value = t("home.fires_many", count=len(real_fires(fires["groups"])))
        if real_fires(fires["groups"]):
            self.fires_icon.color, self.fires_badge.bgcolor = FLAME, FLAME_TINT
        else:
            self.fires_icon.color, self.fires_badge.bgcolor = FOREST, MINT


def scenario_card(app: App, result: dict, selected: bool, on_click) -> ft.Control:
    """One line of today's fire facts: what could start the fire (picture, name, a few words) and
    how much of a forest would burn with today's weather, in its risk colour with the level word.
    Tapping a line picks the case the simulation shows; the picked line has a green frame."""
    t = app.t
    key = result["key"]
    level = case_level(result)
    color, tint = DANGER_COLORS[level]
    about = ft.Column(
        [
            text(t(f"case.{key}"), size=16.5 if app.lang == "en" else 14, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
            text(t(f"case.{key}.short"), size=13, color=MUTED, text_align=ft.TextAlign.LEFT),
        ],
        spacing=1, tight=True, expand=True,
    )
    share = ft.Container(
        ft.Column(
            [
                display(f"{result['avg_percent']:.0f}%", size=30, color=color),
                text(t(f"danger.{level}"), size=12.5 if app.lang == "en" else 11, color=color, weight=ft.FontWeight.W_700),
            ],
            spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=tint, border_radius=12, width=74,
        padding=ft.Padding.symmetric(horizontal=4, vertical=6),
    )
    return ft.Container(
        ft.Row(
            [
                ft.Container(image(CASE_ICONS[key], 36, 36), width=44, height=44, border_radius=12,
                             bgcolor=CASE_TINTS[key], alignment=ft.Alignment.CENTER),
                about,
                share,
            ],
            spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=on_click,
        ink=True,
        bgcolor=CARD,
        border_radius=14,
        border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
        padding=ft.Padding.only(left=8, right=8, top=8, bottom=8),
    )


def day_name(app: App, date: str, index: int, long: bool = False) -> str:
    """'Today' for the first forecast day, otherwise the weekday (short or long)."""
    if index == 0:
        return app.t("when.today")
    weekday = datetime.strptime(date, "%Y-%m-%d").weekday()
    return WEEKDAYS[app.lang]["long" if long else "short"][weekday]


def week_row(app: App, index: int, day: dict) -> ft.Control:
    """One day of the 7-day list, in date order. Today keeps its weekday and date and is marked
    with a frame and a 'Today' tag. The danger is written as a word on its traffic-light colour;
    the Fire Weather Index behind it is in the tooltip."""
    t = app.t
    result = day["fwi"]
    color, tint = DANGER_COLORS[result.danger]
    date = datetime.strptime(day["date"], "%Y-%m-%d")
    is_today = index == 0
    weekday = text(WEEKDAYS[app.lang]["short"][date.weekday()], size=17, weight=ft.FontWeight.W_700,
                   text_align=ft.TextAlign.LEFT)
    top_line = [weekday]
    if is_today:
        top_line.append(ft.Container(
            text(t("when.today"), size=11.5, color=CARD, weight=ft.FontWeight.W_700),
            bgcolor=BAND, border_radius=999, padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        ))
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


class DangerSign:
    """Home: the small fire danger dial in the weather card, between the temperature and the
    picture. Tapping it opens Fire Risk."""

    def __init__(self, app: "App"):
        self.app = app
        # Whatever is left between the two equal side columns (temperature, picture), so the gauge
        # sits exactly in the middle of the card, in line with the heat pill under it
        width = int(max(100, min(160, app.content_width - 28 - 2 * SIDE_COLUMN - 8)))
        self.dial = DangerDial(app, width=width, show_index=False, compact=True)
        self.control = ft.Container(
            self.dial.control,
            on_click=lambda e: app.go_to(FIRE_SPREAD),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=2, vertical=2),
        )
    def render(self):
        app = self.app
        status = app.prediction_status
        if status == "ready" and app.prediction:
            self.dial.render(app.prediction["fwi"].fwi, "ready")
        else:
            self.dial.render(None, "error" if status == "error" else "waiting")
