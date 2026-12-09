"""First launch: three short steps that explain before they ask.
1. The language (every later word depends on it).
2. What Heat-Seeker does, in three points.
3. The two warnings, each with its switch and its time or degrees.
The temperature unit isn't asked: it's °C (Georgia uses °C) and can be changed in Settings."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

from translations import LANGUAGES
from ui.pickers import clock_text, shift_button, shift_text, time_button
from ui.theme import BAND, CANVAS, CARD, FOREST, LINE, MINT, MUTED, PAGE_PADDING
from ui.widgets import card, display, icon_badge, primary_button, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


STEPS = 3


def left(value: str = "", **kwargs) -> ft.Text:
    return text(value, text_align=ft.TextAlign.LEFT, **kwargs)


class Onboarding:
    def __init__(self, app: App, finished: asyncio.Event):
        self.app = app
        self.finished = finished
        self.step = 1
        # A browser can't show notifications, so the web version skips the warnings step
        self.steps = 2 if app.page.web else STEPS
        self.morning_on = app.morning != "off"
        self.alerts_on = app.alerts != "off"
        self.body = ft.AnimatedSwitcher(
            ft.Container(), transition=ft.AnimatedSwitcherTransition.FADE, duration=220, reverse_duration=120,
            expand=True,
        )
        self.header = ft.Container(bgcolor=BAND)
        self.shown = False  # on the page yet (set by App.run_onboarding)
        self.control = ft.Container(
            expand=True, bgcolor=CANVAS,
            content=ft.Column([self.header, ft.Container(self.body, expand=True)], spacing=0),
        )
        self.render()

    # --- pieces --------------------------------------------------------------------------------
    def language_option(self, code: str, name: str) -> ft.Control:
        selected = self.app.lang == code
        return ft.Container(
            ft.Row(
                [ft.Container(display(name, size=28, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT),
                              expand=True),
                 ft.Icon(ft.CupertinoIcons.CHECKMARK_ALT_CIRCLE_FILL if selected else ft.CupertinoIcons.CIRCLE,
                         color=FOREST if selected else LINE, size=28)],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=lambda e: self.set_lang(code), ink=True,
            bgcolor=MINT if selected else CARD, border_radius=16,
            border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
            padding=ft.Padding.symmetric(horizontal=18, vertical=16),
        )

    def point(self, icon: ft.IconData, color: str, tint: str, key: str) -> ft.Control:
        return ft.Row(
            [icon_badge(ft.Icon(icon, color=color, size=24), tint, size=48),
             ft.Container(left(self.app.t(key), size=17, style=ft.TextStyle(height=1.35)), expand=True)],
            spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def warning(self, kind: str, on: bool, icon: ft.IconData, color: str) -> ft.Control:
        app, t = self.app, self.app.t

        def toggle(e):
            if kind == "morning":
                self.morning_on = e.control.value
            else:
                self.alerts_on = e.control.value
            self.render()

        def pick(value):
            if kind == "morning":
                app.morning_at = value
            else:
                app.alert_shift = value

        return card(
            ft.Column(
                [
                    ft.Row(
                        [ft.Icon(icon, color=color, size=26),
                         ft.Column([left(t(f"{kind}.setting"), size=16.5, weight=ft.FontWeight.W_700),
                                    left(t(f"{kind}.setting_detail", shift=shift_text(app, app.alert_shift)),
                                         size=14, color=MUTED)],
                                   spacing=2, expand=True),
                         ft.Switch(value=on, active_color=FOREST, on_change=toggle)],
                        spacing=12, vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    time_button(app, app.morning_at, pick, enabled=on) if kind == "morning"
                    else shift_button(app, app.alert_shift, pick, enabled=on),
                ],
                spacing=12,
            ),
            padding=ft.Padding.all(14),
        )

    # --- actions -------------------------------------------------------------------------------
    def set_lang(self, lang: str):
        self.app.lang = lang
        self.render()

    def go(self, step: int):
        self.step = step
        self.render()

    async def finish(self, e):
        app = self.app
        app.morning = "on" if self.morning_on else "off"
        app.alerts = "on" if self.alerts_on else "off"
        for key, value in (
            ("lang", app.lang), ("unit", app.unit), ("morning", app.morning), ("alerts", app.alerts),
            ("morning_time", clock_text(app.morning_at)), ("alert_shift", f"{app.alert_shift:g}"),
            ("onboarded", "yes"),
        ):
            await app.save_setting(key, value)
        app.onboarded = True
        if app.can_notify() and (self.morning_on or self.alerts_on) and not app.notify_allowed:
            app.asked_in_survey = True
            try:
                allowed = await app.notifications.request_permissions()
            except Exception:
                allowed = False
            if allowed:
                app.notify_allowed = True
                await app.save_setting("notify_allowed", "yes")
        self.finished.set()

    def start_button(self) -> ft.FilledButton:
        start = primary_button(self.app.t("survey.done"), self.finish)
        start.height = 60
        start.style.text_style.size = 20
        return start

    # --- drawing -------------------------------------------------------------------------------
    def render(self):
        app, t = self.app, self.app.t
        logo = ft.Image(src="/brand/heat_seeker_mark.png", width=40, height=26, fit=ft.BoxFit.CONTAIN,
                        color=CARD, color_blend_mode=ft.BlendMode.SRC_IN)
        bars = [ft.Container(height=5, expand=True, border_radius=3,
                             bgcolor=CARD if n <= self.step else ft.Colors.with_opacity(0.25, CARD))
                for n in range(1, self.steps + 1)]
        self.header.content = ft.SafeArea(
            ft.Container(
                ft.Column(
                    [ft.Row([logo, display("Heat-Seeker", size=25, color=CARD)], spacing=8, tight=True),
                     ft.Container(height=8),
                     ft.Row(bars, spacing=6),
                     left(t("ob.step", n=self.step, total=self.steps), size=13, color=ft.Colors.with_opacity(0.8, CARD))],
                    spacing=6, tight=True,
                ),
                padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=8, bottom=16),
            ),
            avoid_intrusions_bottom=False,
        )
        heading = lambda key: display(t(key), size=32 if app.lang == "en" else 25, text_align=ft.TextAlign.LEFT)  # noqa: E731
        back = ft.TextButton(t("survey.back"), on_click=lambda e: self.go(self.step - 1),
                             style=ft.ButtonStyle(color=FOREST))
        if self.step == 1:
            # Both languages ask, since the person may not read the other one yet
            items = [display("Choose a language", size=30, text_align=ft.TextAlign.LEFT),
                     display("აირჩიეთ ენა", size=24, color=MUTED, text_align=ft.TextAlign.LEFT),
                     ft.Container(height=8),
                     *[self.language_option(code, name) for code, name in LANGUAGES.items()]]
            buttons = [primary_button(t("survey.next"), lambda e: self.go(2), icon=ft.CupertinoIcons.ARROW_RIGHT)]
        elif self.step == 2:
            items = [heading("ob.does"), ft.Container(height=8),
                     self.point(ft.CupertinoIcons.FLAME, "#C62828", "#FDE0DE", "ob.does1"),
                     self.point(ft.Icons.SATELLITE_ALT, BAND, "#E3EAE2", "ob.does2"),
                     self.point(ft.Icons.PARK, "#1A7F4B", MINT, "ob.does3")]
            if self.steps == 2:
                buttons = [self.start_button(), back]
            else:
                buttons = [primary_button(t("survey.next"), lambda e: self.go(3), icon=ft.CupertinoIcons.ARROW_RIGHT), back]
        else:
            items = [heading("ob.warn"), left(t("ob.warn_intro"), size=15, color=MUTED), ft.Container(height=4),
                     self.warning("morning", self.morning_on, ft.CupertinoIcons.SUN_MAX, "#D97706"),
                     self.warning("alert", self.alerts_on, ft.CupertinoIcons.THERMOMETER, "#EA580C")]
            buttons = [self.start_button(), back]
        self.body.content = ft.Container(
            ft.Column(
                [ft.Column(items, spacing=14, scroll=ft.ScrollMode.AUTO, expand=True,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                 ft.SafeArea(ft.Column(buttons, spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                             avoid_intrusions_top=False)],
                spacing=12,
            ),
            key=f"step{self.step}",
            padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=24, bottom=16),
        )
        if self.shown:
            self.control.update()
