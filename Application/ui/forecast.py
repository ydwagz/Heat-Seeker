"""Forecast: today's danger on the big gauge with the reasons behind it in plain words, the next
7 days, and a heat check for any temperature."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from core.briefing import dry_days
from core.heat import heat_risk_checker
from ui.dial import DIAL_BOUNDS, DangerDial
from ui.home import week_row, week_summary
from ui.theme import DANGER_COLORS, FAINT, INK, LINE, MUTED, RISK_COLORS
from ui.widgets import card, display, input_field, primary_button, section_title, text, tint_by_danger, title, to_unit

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


FAST_WIND_KMH = 20  # from here on a fire would run with the wind
DRY_AIR_RH = 30  # % humidity under which leaves and grass dry out fast
DAMP_AIR_RH = 60


def left(value: str = "", **kwargs) -> ft.Text:
    return text(value, text_align=ft.TextAlign.LEFT, **kwargs)


def reason_row(icon: ft.IconData, color: str, heading: str, detail: str) -> ft.Control:
    return ft.Container(
        ft.Row(
            [ft.Icon(icon, size=22, color=color),
             ft.Column([left(heading, size=15.5, weight=ft.FontWeight.W_700), left(detail, size=14, color=MUTED)],
                       spacing=1, expand=True)],
            spacing=12, vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding.symmetric(vertical=10),
        border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.with_opacity(0.6, LINE))),
    )


def reasons(app: App) -> list[ft.Control]:
    """Three plain reasons behind today's danger: how long it has been dry, the wind, the air."""
    t, w, p = app.t, app.prediction["weather"], app.prediction["result"]
    color = DANGER_COLORS[app.prediction["fwi"].danger][0]
    days = dry_days(app.fire_days or [])
    if days == 0:
        dry = (t("why.wet"), t("why.wet_sub"))
    else:
        dry = (t("why.dry_one") if days == 1 else t("why.dry", days=days), t("why.dry_sub"))
    speed = w["wind_speed_10m"]
    toward = t(f"toward.{p['wind']}")
    wind = (t("why.wind", speed=f"{speed:.0f}"),
            t("why.wind_fast" if speed >= FAST_WIND_KMH else "why.wind_slow", toward=toward))
    rh = w["relative_humidity_2m"]
    air_key = "why.air_dry" if rh < DRY_AIR_RH else "why.air_damp" if rh >= DAMP_AIR_RH else "why.air_mid"
    air = (t("why.air", temp=f"{to_unit(w['temperature_2m'], app.unit):.0f}°", rh=rh), t(air_key))
    return [
        reason_row(ft.CupertinoIcons.DROP, color, *dry),
        reason_row(ft.CupertinoIcons.WIND, color, *wind),
        reason_row(ft.CupertinoIcons.THERMOMETER, color, *air),
    ]


def fwi_sheet(app: App) -> ft.BottomSheet:
    """What the danger level is made of, and the index range of each level."""
    t = app.t
    rows = []
    for i, level in enumerate(DANGER_COLORS):
        low, high = DIAL_BOUNDS[i], DIAL_BOUNDS[i + 1]
        if i == 0:
            span = t("fwi.under", n=f"{high:g}")
        elif i == len(DANGER_COLORS) - 1:
            span = t("fwi.over", n=f"{low:g}")
        else:
            span = t("fwi.between", a=f"{low:g}", b=f"{high:g}")
        rows.append(ft.Container(
            ft.Row([ft.Container(width=12, height=12, border_radius=3, bgcolor=DANGER_COLORS[level][0]),
                    ft.Container(left(t(f"danger.{level}"), size=15), expand=True),
                    text(span, size=14, color=MUTED)], spacing=10),
            padding=ft.Padding.symmetric(vertical=9), border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        ))
    lines = [left(t("fwi.text"), size=15, color=INK, style=ft.TextStyle(height=1.4)), ft.Column(rows, spacing=0)]
    if app.prediction:
        lines.append(left(t("fwi.today", value=f"{app.prediction['fwi'].fwi:.1f}"), size=14, color=MUTED))
    return ft.BottomSheet(
        bgcolor="#F4F7F3", show_drag_handle=True, scrollable=True,
        content=ft.Container(
            ft.Column([display(t("fwi.title"), size=26 if app.lang == "en" else 21, text_align=ft.TextAlign.LEFT),
                       *lines], spacing=12, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.only(left=20, right=20, bottom=28),
        ),
    )


def heat_check(app: App) -> ft.Control:
    """How hot any temperature and humidity feel, with the advice for people."""
    t = app.t
    temp_field = input_field(t("calc.temperature"), "35" if app.unit == "C" else "95", f"°{app.unit}", expand=True,
                             keyboard_type=ft.KeyboardType.NUMBER)
    rh_field = input_field(t("calc.humidity"), "60", "%", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
    feels = display("", size=28, text_align=ft.TextAlign.LEFT)
    level = left("", size=15, weight=ft.FontWeight.W_600)
    advice = left("", size=14, color=MUTED)
    result = ft.Column([feels, level, advice], spacing=2, visible=False)
    problem = left(t("calc.invalid"), size=14, color=DANGER_COLORS["Very high"][0], visible=False)

    def check(e):
        try:
            value = float(temp_field.value.replace(",", "."))
            celsius = (value - 32) * 5 / 9 if app.unit == "F" else value
            risk = heat_risk_checker(celsius, float(rh_field.value.replace(",", ".")))
        except (ValueError, AttributeError):
            problem.visible, result.visible = True, False
            app.page.update()
            return
        color = RISK_COLORS[risk["level"]]
        feels.value = t("heat.feels", temp=f"{to_unit(risk['hi_c'], app.unit):.0f}°")
        level.value, level.color = t(f"risk.{risk['level']}"), color
        advice.value = t(f"heat.advice.{risk['level']}")
        problem.visible, result.visible = False, True
        app.page.update()

    return card(
        ft.Column(
            [section_title(t("check.title")), left(t("check.intro"), size=14, color=MUTED), ft.Container(height=2),
             ft.Row([temp_field, rh_field], spacing=12), primary_button(t("check.button"), check),
             problem, result],
            spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        padding=ft.Padding.symmetric(horizontal=18, vertical=18),
    )


class ForecastView:
    def __init__(self, app: App):
        self.app = app
        t = app.t
        self.dial = DangerDial(app, width=int(min(280, app.content_width - 2 * 18)), show_index=False)
        self.status = text("", size=14, color=MUTED)
        self.why_title = left("", size=16.5, weight=ft.FontWeight.W_700)
        self.reasons = ft.Column(spacing=0)
        self.fwi_line = left("", size=13, color=FAINT)
        info = ft.IconButton(ft.CupertinoIcons.INFO_CIRCLE, icon_color=MUTED, icon_size=22, tooltip=t("forecast.info"),
                             on_click=lambda e: app.page.show_dialog(fwi_sheet(app)))
        self.explained = ft.Column(
            [ft.Container(height=4), self.why_title, self.reasons,
             ft.Row([ft.Container(self.fwi_line, expand=True), info], vertical_alignment=ft.CrossAxisAlignment.CENTER)],
            spacing=4, visible=False,
        )
        self.panel = card(
            ft.Column([self.dial.control, self.status, self.explained], spacing=6,
                      horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.symmetric(horizontal=18, vertical=18),
            animate=ft.Animation(600, ft.AnimationCurve.EASE_OUT),
        )
        self.week_list = ft.Column(spacing=6, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.worst = left("", size=15.5)
        heading = section_title(t("forecast.week"))
        heading.text_align = ft.TextAlign.LEFT
        self.week_card = card(
            ft.Column([heading, self.week_list, ft.Container(height=2), self.worst], spacing=8,
                      horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.symmetric(horizontal=12, vertical=16), visible=False,
        )
        page_title = title(t("forecast.title"), app.lang)
        page_title.text_align = ft.TextAlign.LEFT
        self.control = ft.Column([page_title, self.panel, self.week_card, heat_check(app)], spacing=14,
                                 horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def render(self):
        app, t = self.app, self.app.t
        ready = app.prediction_status == "ready" and app.prediction
        self.explained.visible = self.week_card.visible = bool(ready)
        self.status.visible = not ready
        if not ready:
            tint_by_danger(self.panel, None)
            failed = app.prediction_status == "error"
            self.dial.render(None, "error" if failed else "waiting")
            self.status.value = t("risk.no_weather") if failed else t("home.danger_loading")
            return
        today = app.prediction["fwi"]
        level = today.danger
        tint_by_danger(self.panel, level)
        self.panel.bgcolor = DANGER_COLORS[level][1]
        self.dial.render(today.fwi, "ready")
        self.why_title.value = t("forecast.why", level=t(f"danger.{level}").lower())
        self.reasons.controls = reasons(app)
        self.fwi_line.value = t("risk.fwi_line", value=f"{today.fwi:.1f}")
        week = app.prediction["week"]
        self.week_list.controls = [week_row(app, i, d) for i, d in enumerate(week)]
        self.worst.value = ""
        self.worst.spans = week_summary(app, week)
