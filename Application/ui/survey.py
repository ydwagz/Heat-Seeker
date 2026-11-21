"""The two-step welcome survey shown on first launch."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

from translations import LANGUAGES
from ui.pickers import clock_text, shift_button, shift_text, time_button
from ui.theme import BAND, CANVAS, CARD, FOREST, LINE, MINT, MUTED, PAGE_PADDING
from ui.widgets import card, display, primary_button, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


class Survey:
    """First launch only: two short steps on their own pages, before the app loads.
    Step 1: language and temperature unit. Step 2: the two notifications, each with its time.
    Start saves everything and, on a phone, asks for notification permission."""

    def __init__(self, app: App, finished: asyncio.Event):
        self.app = app
        self.finished = finished
        self.step = 1
        self.morning_on = app.morning != "off"
        self.alerts_on = app.alerts != "off"
        self.body = ft.AnimatedSwitcher(
            ft.Container(), transition=ft.AnimatedSwitcherTransition.FADE, duration=220,
            reverse_duration=120,
        )
        self.header = ft.Container(bgcolor=BAND)
        self.shown = False  # on the page yet (set by App.run_survey)
        self.control = ft.Container(
            expand=True, bgcolor=CANVAS,
            content=ft.Column([self.header, ft.Container(self.body, expand=True)], spacing=0),
        )
        self.render()

    # one big tappable option: selected = green frame, soft green fill, tick
    def option(self, label: str, selected: bool, on_click, lead: ft.Control | None = None) -> ft.Control:
        return ft.Container(
            ft.Row(
                ([lead] if lead else [])
                + [
                    ft.Container(text(label, size=18, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT), expand=True),
                    ft.Icon(ft.CupertinoIcons.CHECKMARK_ALT_CIRCLE_FILL if selected else ft.CupertinoIcons.CIRCLE,
                            color=FOREST if selected else LINE, size=26),
                ],
                spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=on_click, ink=True,
            bgcolor=MINT if selected else CARD, border_radius=14,
            border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        )

    def notify_card(self, kind: str, on: bool, icon, color) -> ft.Control:
        t = self.app.t

        def toggle(e):
            if kind == "morning":
                self.morning_on = e.control.value
            else:
                self.alerts_on = e.control.value
            self.render()

        def pick(value):
            if kind == "morning":
                self.app.morning_at = value
            else:
                self.app.alert_shift = value

        return card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(ft.Icon(icon, color=color, size=24), width=42, height=42, border_radius=12,
                                         bgcolor=ft.Colors.with_opacity(0.12, color), alignment=ft.Alignment.CENTER),
                            ft.Column(
                                [text(t(f"{kind}.setting"), size=16, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
                                 text(t(f"{kind}.setting_detail", shift=shift_text(self.app, self.app.alert_shift)),
                                      size=13, color=MUTED, text_align=ft.TextAlign.LEFT)],
                                spacing=2, expand=True,
                            ),
                            ft.Switch(value=on, active_color=FOREST, on_change=toggle),
                        ],
                        spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    time_button(self.app, self.app.morning_at, pick, enabled=on) if kind == "morning"
                    else shift_button(self.app, self.app.alert_shift, pick, enabled=on),
                ],
                spacing=12,
            ),
            padding=ft.Padding.all(14),
        )

    def set_lang(self, lang: str):
        self.app.lang = lang
        self.render()

    def set_unit(self, unit: str):
        self.app.unit = unit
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

    def render(self):
        app, t = self.app, self.app.t
        logo = ft.Image(src="/brand/heat_seeker_mark.png", width=40, height=26, fit=ft.BoxFit.CONTAIN,
                        color=CARD, color_blend_mode=ft.BlendMode.SRC_IN)
        bars = [
            ft.Container(height=5, expand=True, border_radius=3,
                         bgcolor=CARD if n <= self.step else ft.Colors.with_opacity(0.25, CARD))
            for n in (1, 2)
        ]
        self.header.content = ft.SafeArea(
            ft.Container(
                ft.Column(
                    [
                        ft.Row([logo, display("Heat-Seeker", size=25, color=CARD)], spacing=8, tight=True),
                        ft.Container(height=6),
                        display(t("survey.welcome"), size=30, color=CARD, text_align=ft.TextAlign.LEFT),
                        ft.Container(height=4),
                        ft.Row(bars, spacing=6),
                        text(t("survey.step", n=self.step), size=13, color=ft.Colors.with_opacity(0.8, CARD),
                             text_align=ft.TextAlign.LEFT),
                    ],
                    spacing=6, tight=True,
                ),
                padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=8, bottom=18),
            ),
            avoid_intrusions_bottom=False,
        )
        heading = lambda key: display(t(key), size=24, text_align=ft.TextAlign.LEFT)  # noqa: E731
        if self.step == 1:
            # Step 1's questions are the whole page: big and centred
            heading = lambda key: display(t(key), size=30, text_align=ft.TextAlign.CENTER)  # noqa: E731
            unit_mark = lambda sign: display(sign, size=26, color=FOREST, width=40)  # noqa: E731
            items = [
                heading("survey.language"),
                *[self.option(name, app.lang == code, lambda e, c=code: self.set_lang(c))
                  for code, name in LANGUAGES.items()],
                ft.Container(height=10),
                heading("survey.unit"),
                self.option(t("settings.celsius"), app.unit == "C", lambda e: self.set_unit("C"), unit_mark("°C")),
                self.option(t("settings.fahrenheit"), app.unit == "F", lambda e: self.set_unit("F"), unit_mark("°F")),
            ]
            buttons = [ft.Container(primary_button(t("survey.next"), lambda e: self.go(2),
                                                   icon=ft.CupertinoIcons.ARROW_RIGHT), expand=True)]
        else:
            items = [
                heading("survey.notify_title"),
                text(t("survey.notify_intro"), size=14, color=MUTED, text_align=ft.TextAlign.LEFT),
                ft.Container(height=4),
                self.notify_card("morning", self.morning_on, ft.CupertinoIcons.SUN_MAX, "#D97706"),
                self.notify_card("alert", self.alerts_on, ft.CupertinoIcons.THERMOMETER, "#EA580C"),
            ]
            # One big Start; Back is small underneath, so the way forward is obvious
            start = primary_button(t("survey.done"), self.finish)
            start.height = 64
            start.style.text_style.size = 22
            buttons = [
                ft.Column(
                    [start, ft.TextButton(t("survey.back"), on_click=lambda e: self.go(1),
                                          style=ft.ButtonStyle(color=FOREST))],
                    spacing=4, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
            ]
        self.body.content = ft.Container(
            ft.Column(
                [
                    ft.Column(items, spacing=10, scroll=ft.ScrollMode.AUTO, expand=True,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    ft.SafeArea(ft.Row(buttons, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                                avoid_intrusions_top=False),
                ],
                spacing=12,
            ),
            key=f"step{self.step}",
            padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=20, bottom=16),
        )
        if self.shown:
            self.control.update()
