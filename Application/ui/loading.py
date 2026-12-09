"""The one loading screen shown while the app starts."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

from ui.theme import CARD, DANGER_COLORS
from ui.widgets import display, image, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


LOADER_BG = "#1F4D3A"  # lookout green, like the header band and the phone's splash screen


class LoadingScreen:
    """The one loading screen inside the app: artwork, name, the six colours of the danger scale
    lighting up one by one as each startup step finishes (leading into the answer on Today), and
    a small line saying what is happening. It sits on the same
    lookout green as the phone's splash screen and Flet's startup screen (pyproject.toml), which
    show nothing else, so starting up looks like a single screen."""

    MIN_SECONDS = 1.2  # long enough to read, so it doesn't just flash

    def __init__(self, app: "App"):
        self.app = app
        t = app.t
        self.shown_at = asyncio.get_event_loop().time()
        self.done = False
        self.target = 0.08
        self.art = ft.Container(
            image("splash.png", 220),
            scale=1.0,
            animate_scale=ft.Animation(1100, ft.AnimationCurve.EASE_IN_OUT),
        )
        self.value = 0.0
        # The darkest red would vanish on the green, so the last step is a lighter red here
        colors = [c for c, _ in DANGER_COLORS.values()][:-1] + ["#E4572E"]
        self.colors = colors
        self.segments = [
            ft.Container(height=8, expand=True, border_radius=4, bgcolor=ft.Colors.with_opacity(0.22, CARD),
                         animate=ft.Animation(350, ft.AnimationCurve.EASE_OUT))
            for _ in colors
        ]
        self.bar = ft.Container(ft.Row(self.segments, spacing=5), width=228)
        self.step_text = text(t("loading.step.start"), size=13, color=ft.Colors.with_opacity(0.62, CARD), width=300)
        self.control = ft.Container(
            left=0, top=0, right=0, bottom=0,
            bgcolor=LOADER_BG,
            alignment=ft.Alignment.CENTER,
            opacity=1.0,
            animate_opacity=ft.Animation(450, ft.AnimationCurve.EASE_OUT),
            content=ft.Column(
                [
                    self.art,
                    display("Heat-Seeker", size=44, color=CARD),
                    text(t("loading.tagline"), size=15, color=ft.Colors.with_opacity(0.8, CARD)),
                    ft.Container(height=28),
                    self.bar,
                    ft.Container(height=8),
                    self.step_text,
                ],
                spacing=4,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def step(self, value: float, key: str):
        """A startup step has begun: move the bar's goal forward and say what is happening."""
        self.target = max(self.target, value)
        self.step_text.value = self.app.t(key)

    async def pulse(self):
        """Fill the bar smoothly towards the current step (creeping on slowly while a step takes
        long, so it never looks stuck) and let the artwork gently breathe."""
        tick = 0
        while not self.done:
            value = self.value
            if value < self.target:
                value += max((self.target - value) * 0.18, 0.004)
            elif value < min(self.target + 0.08, 0.97):
                value += 0.0015  # waiting on the network: keep moving, but never reach the end
            self.value = min(value, 1.0)
            self.light()
            if tick % 14 == 0:
                self.art.scale = 1.05 if self.art.scale == 1.0 else 1.0
            tick += 1
            self.app.page.update()
            await asyncio.sleep(0.08)

    def light(self):
        """Light the segments the progress has reached, in their danger colours."""
        lit = int(self.value * len(self.segments) + 0.15)
        for i, segment in enumerate(self.segments):
            segment.bgcolor = self.colors[i] if i < lit else ft.Colors.with_opacity(0.22, CARD)

    async def finish(self):
        self.step(1.0, "loading.step.almost")
        elapsed = asyncio.get_event_loop().time() - self.shown_at
        if elapsed < self.MIN_SECONDS:
            await asyncio.sleep(self.MIN_SECONDS - elapsed)
        for _ in range(12):  # let the bar reach the end before fading
            if self.value >= 0.99:
                break
            await asyncio.sleep(0.08)
        self.done = True
        self.value = 1.0
        self.light()
        self.control.opacity = 0
        self.app.page.update()
        await asyncio.sleep(0.5)
        if self.control in self.app.page.overlay:
            self.app.page.overlay.remove(self.control)
        self.app.page.update()
