"""The half-circle fire danger gauge used on Home and Fire Risk."""

from __future__ import annotations

import asyncio
import math
from typing import TYPE_CHECKING

import flet as ft
import flet.canvas as cv

from core import fwi
from core.orbits import position
from ui.theme import CARD, DANGER_COLORS, FAINT, INK, MUTED
from ui.widgets import display, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


# One segment per EFFIS danger class, left to right: green, green, yellow, red, darker red, darkest red
DIAL_SEGMENTS = [
    ("Very low", "#2E9E5B"),
    ("Low", "#5DB85C"),
    ("Moderate", "#F2C230"),
    ("High", "#EE7B30"),
    ("Very high", "#D63A2F"),
    ("Extreme", "#8E1B1B"),
]
# FWI at the start of each class, and an upper end for the last one, so the needle can sit
# inside its segment in proportion to the actual value
DIAL_BOUNDS = [0.0, 5.2, 11.2, 21.3, 38.0, 50.0, 80.0]


def dial_position(fwi_value: float) -> float:
    """Where the needle points, 0 (far left) to 1 (far right), for an FWI value."""
    for i in range(len(DIAL_SEGMENTS)):
        low, high = DIAL_BOUNDS[i], DIAL_BOUNDS[i + 1]
        if fwi_value < high or i == len(DIAL_SEGMENTS) - 1:
            fraction = min(max((fwi_value - low) / (high - low), 0.0), 1.0)
            return (i + fraction) / len(DIAL_SEGMENTS)
    return 1.0


class DangerDial:
    """'Fire danger today' sign: six coloured segments in a half circle and a needle on today's
    level, with the level written large underneath. When the danger first loads, the needle
    sweeps up from the left, the way a ranger sets the sign in the morning."""

    def __init__(self, app: "App", width: int = 280, show_index: bool = True, compact: bool = False):
        self.app = app
        t = app.t
        self.show_index = show_index  # "Fire Weather Index 12.3 · EFFIS" under the level
        self.compact = compact  # small version for the Home card: short caption, no end labels
        self.width = width
        self.stroke = round(width * 0.11)
        self.radius = (width - self.stroke) / 2
        self.cx = width / 2
        self.cy = self.radius + self.stroke / 2 + 2
        self.hub = max(6.0, width * 0.046)  # the needle's round centre
        self.height = round(self.cy + self.hub + 3)
        self.position = 0.0
        self.swept = False
        gap = 0.035  # radians between segments
        step = math.pi / len(DIAL_SEGMENTS)
        self.segments = [
            cv.Arc(
                self.cx - self.radius, self.cy - self.radius, 2 * self.radius, 2 * self.radius,
                start_angle=math.pi + i * step + gap / 2, sweep_angle=step - gap,
                paint=ft.Paint(color=color, style=ft.PaintingStyle.STROKE, stroke_width=self.stroke),
            )
            for i, (_, color) in enumerate(DIAL_SEGMENTS)
        ]
        self.canvas = cv.Canvas(self.segments + self._needle(0.0), width=width, height=self.height)
        self.caption = text(t("risk.danger_label"), size=16, color=MUTED, weight=ft.FontWeight.W_500)
        self.level = display("…", size=44 if app.lang == "en" else 30, color=FAINT, style=ft.TextStyle(height=1.05))
        self.fwi_line = text("", size=13.5, color=MUTED)
        ends = ft.Row(
            [text(t("danger.Very low"), size=12.5, color=FAINT), text(t("danger.Extreme"), size=12.5, color=FAINT)],
            width=width, alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        if compact:
            self.caption = text(t("home.danger_short"), size=12.5, color=MUTED, weight=ft.FontWeight.W_500)
            self.level = display("…", size=24 if app.lang == "en" else 16, color=FAINT)
            self.control = ft.Column(
                [self.caption, ft.Container(height=2), self.canvas, self.level],
                spacing=0,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
            return
        self.control = ft.Column(
            [self.caption, ft.Container(height=6), self.canvas, ends, self.level, self.fwi_line],
            spacing=2,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _needle(self, position: float) -> list:
        angle = math.pi + position * math.pi
        length = self.radius - self.stroke * 0.15
        tip = (self.cx + length * math.cos(angle), self.cy + length * math.sin(angle))
        return [
            cv.Line(self.cx, self.cy, *tip, paint=ft.Paint(
                color=INK, stroke_width=max(3.0, self.width * 0.021), stroke_cap=ft.StrokeCap.ROUND)),
            cv.Circle(self.cx, self.cy, self.hub, paint=ft.Paint(color=INK)),
            cv.Circle(self.cx, self.cy, self.hub * 0.4, paint=ft.Paint(color=CARD)),
        ]

    def _point(self, position: float):
        self.position = position
        self.canvas.shapes = self.segments + self._needle(position)

    def render(self, fwi_value: float | None, status: str):
        """Draw the current state. status: 'ready', 'error' or anything else for 'still working'."""
        t = self.app.t
        if status == "ready" and fwi_value is not None:
            level = fwi.danger_class(fwi_value)
            self.level.value, self.level.color = t(f"danger.{level}"), DANGER_COLORS[level][0]
            self.fwi_line.value = t("risk.fwi_line", value=f"{fwi_value:.1f}")
            self.fwi_line.visible = self.show_index
            target = dial_position(fwi_value)
            if self.swept:
                self._point(target)
            else:
                self.swept = True
                self.app.page.run_task(self.sweep, target)
        else:
            self.level.value = t("risk.unavailable") if status == "error" else "…"
            self.level.color = FAINT
            self.fwi_line.value = t("home.danger_retry") if status == "error" else t("home.danger_loading")
            self.fwi_line.visible = True
            self._point(0.0)

    async def sweep(self, target: float):
        start = self.position
        steps = 16
        for i in range(1, steps + 1):
            eased = 1 - (1 - i / steps) ** 3  # ease out: fast start, gentle stop
            self._point(start + (target - start) * eased)
            self.app.page.update()
            await asyncio.sleep(0.035)
