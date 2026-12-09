"""All screens built together in the app's current language."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from ui.fires import FiresView
from ui.forecast import ForecastView
from ui.navigation import BottomNav, Header, screen
from ui.simulation import SimulationView
from ui.theme import SIMULATION
from ui.today import TodayView

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


class Views:
    """The three tabs (Today, Forecast, Fires) and the full-screen simulation, built in the app's
    current language."""

    def __init__(self, app: App):
        self.app = app
        self.header = Header(app)
        self.today = TodayView(app)
        self.forecast = ForecastView(app)
        self.fires = FiresView(app)
        self.sim = SimulationView(app)
        self.nav = BottomNav(app)

        built = [
            screen(app, self.today.control),
            screen(app, self.forecast.control),
            screen(app, self.fires.control),
            screen(app, self.sim.body, tabs=False),
        ]
        self.screens = [view for view, _ in built]
        # The simulation has its own green bar with a back arrow, instead of the band and the tabs
        self.screens[SIMULATION] = ft.Column([self.sim.header, self.screens[SIMULATION]], spacing=0, expand=True)
        self.hints = [hint for _, hint in built]  # "More below" for each screen
        self.tabs = ft.Container(self.nav.control, left=0, right=0, bottom=0)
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
        self.root = ft.Stack(
            [ft.Column([self.header.control, self.switcher], expand=True, spacing=0), self.tabs],
            expand=True,
        )

    def show_screen(self, index: int):
        full = index == SIMULATION
        self.header.control.visible = self.tabs.visible = not full
        if not full:
            self.nav.select(index)
        self.switcher.content = self.screens[index]
        if self.app.loader is None:  # while loading, App._hide_loader starts the first peek
            self.app.peek(index)

    def render_danger(self):
        """Everything that follows the fire danger and the weather."""
        self.today.render_verdict()
        self.today.render_weather()
        self.forecast.render()
        self.sim.render()

    def render_all(self):
        self.header.render()
        self.today.render()
        self.forecast.render()
        self.fires.render()
        self.sim.render()
