"""The time and temperature-change pickers used by the survey and Settings."""

from __future__ import annotations

from datetime import time as clock
from typing import TYPE_CHECKING

import flet as ft

from ui.theme import CANVAS, CARD, FAINT, FOREST, INK, MUTED, PANEL
from ui.widgets import display, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


def parse_clock(value: str | None, default: clock) -> clock:
    """'07:30' -> 7:30; anything else -> default."""
    try:
        hour, minute = (int(part) for part in (value or "").split(":"))
        return clock(hour, minute)
    except ValueError:
        return default


SHIFT_CHOICES = (3, 4, 5, 6, 7, 8, 10, 12)  # degrees C the user can pick for temperature alerts


def parse_shift(value: str | None, default: float) -> float:
    try:
        degrees = float(value or "")
    except ValueError:
        return default
    return degrees if 1 <= degrees <= 20 else default


def shift_text(app: "App", degrees: float) -> str:
    """A temperature difference in the app's unit: 7 degC -> '7°' or '13°' (F)."""
    return f"{degrees * (1.8 if app.unit == 'F' else 1):.0f}°"


def shift_button(app: "App", degrees: float, on_pick, enabled: bool = True) -> ft.Container:
    """'Temperature  7° >' : opens a small window to pick how big a change triggers an alert."""
    t = app.t
    label = display(shift_text(app, degrees), size=22, color=INK, data=degrees)  # data: the chosen degrees C

    def choose(value: float):
        app.page.pop_dialog()
        label.value, label.data = shift_text(app, value), value
        app.page.update()
        on_pick(value)

    def open_picker(e):
        current = label.data
        chips = [
            ft.Container(
                display(shift_text(app, c), size=22, color=CARD if c == current else INK),
                width=64, height=52, border_radius=12, alignment=ft.Alignment.CENTER,
                bgcolor=FOREST if c == current else PANEL, ink=True,
                on_click=lambda e, c=c: choose(c),
            )
            for c in SHIFT_CHOICES
        ]
        app.page.show_dialog(ft.AlertDialog(
            bgcolor=CANVAS,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=display(t("notify.shift_pick"), size=24, text_align=ft.TextAlign.LEFT),
            content=ft.Container(ft.Row(chips, wrap=True, spacing=10, run_spacing=10), width=300),
            actions=[ft.TextButton(t("notify.cancel"), on_click=lambda e: app.page.pop_dialog())],
        ))

    return ft.Container(
        ft.Row(
            [
                ft.Icon(ft.CupertinoIcons.THERMOMETER, size=20, color=FOREST),
                ft.Container(text(t("notify.shift"), size=14, color=MUTED, text_align=ft.TextAlign.LEFT), expand=True),
                label,
                ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, size=16, color=FAINT),
            ],
            spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=open_picker if enabled else None,
        opacity=1.0 if enabled else 0.4,
        bgcolor=PANEL, border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
    )


def clock_text(at: clock) -> str:
    return f"{at.hour:02d}:{at.minute:02d}"


def hour_value(values: list | None, hour: int):
    """The value for one hour from a day's list of 24 hourly values, or None."""
    if values and hour < len(values):
        return values[hour]
    return None


def time_button(app: "App", at: clock, on_pick, enabled: bool = True) -> ft.Container:
    """'Arrives at  08:00 >' : opens the phone's clock to pick a time (24-hour)."""
    t = app.t
    label = display(clock_text(at), size=22, color=INK)

    def picked(e):
        value = e.control.value
        if value is None:
            return
        at_new = clock(value.hour, value.minute)
        label.value = clock_text(at_new)
        app.page.update()
        on_pick(at_new)

    def open_picker(e):
        app.page.show_dialog(ft.TimePicker(
            value=clock(*(int(x) for x in label.value.split(":"))),
            hour_format=ft.TimePickerHourFormat.H24,
            help_text=t("notify.pick"), confirm_text=t("notify.ok"), cancel_text=t("notify.cancel"),
            on_change=picked,
        ))

    return ft.Container(
        ft.Row(
            [
                ft.Icon(ft.CupertinoIcons.CLOCK, size=20, color=FOREST),
                ft.Container(text(t("notify.time"), size=14, color=MUTED, text_align=ft.TextAlign.LEFT), expand=True),
                label,
                ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, size=16, color=FAINT),
            ],
            spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=open_picker if enabled else None,
        opacity=1.0 if enabled else 0.4,
        bgcolor=PANEL, border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
    )
