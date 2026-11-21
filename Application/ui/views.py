"""All screens built together in the app's current language."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from ui.fire_risk import PredictionView, heat_calculator
from ui.fires import FiresView
from ui.home import DangerSign, Shortcuts, WeatherPanel
from ui.navigation import BottomNav, Header, screen
from ui.theme import NAV_GAP
from ui.widgets import card

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


class Views:
    """Every screen, built in the app's current language."""

    def __init__(self, app: App):
        self.app = app
        self.header = Header(app)
        self.sign = DangerSign(app)
        self.weather = WeatherPanel(app, self.sign)
        self.shortcuts = Shortcuts(app)
        self.prediction = PredictionView(app)
        self.fires = FiresView(app)
        self.nav = BottomNav(app)

        # One card for today: temperature, fire danger, picture, conditions and the fire cases
        today = card(
            ft.Column(
                [self.weather.content, self.prediction.scenarios],
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=ft.Padding.only(left=16, right=12, top=14, bottom=16),
        )
        home = ft.Column(
            [today, self.prediction.week_block, self.shortcuts.control],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        built = [
            screen(app, home),
            screen(app, self.prediction.control, heat_calculator(app)),
            screen(app, self.fires.control),
        ]
        self.screens = [view for view, _ in built]
        self.hints = [hint for _, hint in built]  # "More below" for each screen
        # On phones, keep the header below the status bar (clock, battery, notifications) and the
        # tab bar above the gesture/navigation bar. Their backgrounds still run behind those bars,
        # so there's no stray strip of another colour. On the PC the insets are zero.
        tabs = ft.Container(
            ft.SafeArea(
                ft.Container(self.nav.control, padding=ft.Padding.only(left=14, right=14, bottom=NAV_GAP)),
                avoid_intrusions_top=False,
            ),
            left=0, right=0, bottom=0,
        )
        # Switching tabs cross-fades the screens, a quick and quiet movement
        self.switcher = ft.AnimatedSwitcher(
            self.screens[0],
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=220,
            reverse_duration=160,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
            expand=True,
        )
        # The screens run to the bottom edge and scroll behind the glass tab bar
        self.root = ft.Stack(
            [ft.Column([self.header.control, self.switcher], expand=True, spacing=0), tabs],
            expand=True,
        )

    def show_screen(self, index: int):
        self.nav.select(index)
        self.switcher.content = self.screens[index]
        if self.app.loader is None:  # while loading, App._hide_loader starts the first peek
            self.app.peek(index)

    def render_all(self):
        self.header.render()
        self.sign.render()
        self.weather.render()
        self.shortcuts.render()
        self.prediction.render()
        self.fires.render()
