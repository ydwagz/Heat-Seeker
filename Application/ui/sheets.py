"""Bottom sheets: choosing the place and Settings."""

from __future__ import annotations

import asyncio
from datetime import time as clock
from typing import TYPE_CHECKING

import flet as ft

from core.heat import search_places
from translations import LANGUAGES
from ui.pickers import shift_button, shift_text, time_button
from ui.theme import CANVAS, FOREST, MUTED
from ui.widgets import choice, input_field, intro, primary_button, text, title

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


# Built-in Georgian cities: (English name, lat, lon, English region)
GEORGIAN_CITIES = [
    ("Tbilisi", 41.7151, 44.8271, "Tbilisi"),
    ("Kutaisi", 42.2679, 42.6946, "Imereti"),
    ("Batumi", 41.6168, 41.6367, "Adjara"),
    ("Rustavi", 41.5495, 44.9932, "Kvemo Kartli"),
    ("Gori", 41.9842, 44.1158, "Shida Kartli"),
    ("Zugdidi", 42.5088, 41.8709, "Samegrelo-Zemo Svaneti"),
    ("Telavi", 41.9198, 45.4731, "Kakheti"),
    ("Borjomi", 41.8383, 43.3790, "Samtskhe-Javakheti"),
]


def location_sheet(app: App) -> ft.BottomSheet:
    """Search any place in Georgia by name, or tap a built-in city."""
    t = app.t
    results = ft.Column(spacing=0)
    message = text("", color=MUTED, visible=False)

    def say(value: str):
        message.value = value
        message.visible = bool(value)

    def pick(key: str | None, name: str | None, lat: float, lon: float):
        app.page.pop_dialog()
        app.pick_place(key, name, lat, lon)

    def place_row(name: str, where: str, on_click) -> ft.Control:
        return ft.Container(
            on_click=on_click,
            ink=True,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=8, vertical=10),
            content=ft.Row(
                [
                    ft.Icon(ft.CupertinoIcons.LOCATION, color=FOREST, size=20),
                    ft.Column(
                        [
                            text(name, size=15, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT),
                            text(where, size=13, color=MUTED, text_align=ft.TextAlign.LEFT),
                        ],
                        spacing=0,
                        expand=True,
                    ),
                ],
                spacing=12,
            ),
        )

    def show_cities():
        results.controls = [
            place_row(app.city_name(name), app.region_name(region), lambda e, c=(name, lat, lon): pick(c[0], None, c[1], c[2]))
            for name, lat, lon, region in GEORGIAN_CITIES
        ]

    async def on_search(e):
        query = (search.value or "").strip()
        if not query:
            say("")
            show_cities()
            app.page.update()
            return
        say(t("location.searching"))
        app.page.update()
        try:
            places = await asyncio.to_thread(search_places, query, language=app.lang)
        except Exception:
            say(t("location.error"))
            app.page.update()
            return
        if places:
            say("")
            results.controls = [
                place_row(
                    p["name"], p["region"] or t("location.georgia"),
                    lambda e, p=p: pick(None, p["name"], p["latitude"], p["longitude"]),
                )
                for p in places
            ]
        else:
            say(t("location.none", query=query))
            results.controls = []
        app.page.update()

    search = input_field(t("location.search"), prefix_icon=ft.CupertinoIcons.SEARCH, on_submit=on_search, autofocus=True)
    show_cities()
    return ft.BottomSheet(
        bgcolor=CANVAS,
        show_drag_handle=True,
        scrollable=True,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=24),
            content=ft.Column(
                [
                    title(t("location.title"), app.lang),
                    intro(t("location.intro")),
                    ft.Row(
                        [ft.Container(search, expand=True),
                         primary_button(t("location.search_button"), on_search, icon=ft.CupertinoIcons.SEARCH)],
                        spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    message,
                    results,
                ],
                spacing=10,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        ),
    )


def settings_sheet(app: App) -> ft.BottomSheet:
    t = app.t
    language = choice(
        [(code, name) for code, name in LANGUAGES.items()], app.lang,
        lambda e: app.set_language(e.control.selected[0]), width=300,
    )
    units = choice(
        [("C", t("settings.celsius")), ("F", t("settings.fahrenheit"))], app.unit,
        lambda e: app.set_unit(e.control.selected[0]), width=300,
    )
    heading = lambda key: text(t(key), size=13, color=MUTED, weight=ft.FontWeight.W_500)  # noqa: E731
    def notify_switch(kind: str, on: bool, on_change) -> ft.Row:
        return ft.Row(
            [
                ft.Column(
                    [text(t(f"{kind}.setting"), size=15, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT),
                     text(t(f"{kind}.setting_detail", shift=shift_text(app, app.alert_shift)), size=13, color=MUTED,
                          text_align=ft.TextAlign.LEFT)],
                    spacing=2, expand=True,
                ),
                ft.Switch(value=on, active_color=FOREST, on_change=on_change),
            ],
            width=300,
        )

    def notify_time(kind: str, at: clock) -> ft.Container:
        return ft.Container(
            time_button(app, at, lambda value: app.page.run_task(app.set_notify_time, kind, value)), width=300,
        )

    notifications = ft.Column(
        [
            heading("settings.notifications"),
            notify_switch("morning", app.morning == "on",
                          lambda e: app.page.run_task(app.set_notifications, e.control.value, None)),
            notify_time("morning", app.morning_at),
            notify_switch("alert", app.alerts == "on",
                          lambda e: app.page.run_task(app.set_notifications, None, e.control.value)),
            ft.Container(shift_button(app, app.alert_shift, lambda value: app.page.run_task(app.set_alert_shift, value)),
                         width=300),
        ],
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        visible=app.can_notify(),
    )
    return ft.BottomSheet(
        bgcolor=CANVAS,
        show_drag_handle=True,
        scrollable=True,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=28),
            content=ft.Column(
                [
                    title(t("settings"), app.lang),
                    ft.Container(height=4),
                    heading("settings.language"),
                    language,
                    ft.Container(height=6),
                    heading("settings.unit"),
                    units,
                    ft.Container(height=6),
                    notifications,
                    ft.Container(height=6),
                    heading("settings.sources"),
                    text(t("settings.sources_text"), size=13, color=MUTED),
                ],
                spacing=8,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )
