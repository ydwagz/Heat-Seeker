"""All screens built together in the app's current language."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from ui import web_layout
from ui.ads import BANNER_HEIGHT, banner as ad_banner
from ui.fires import FiresView
from ui.forecast import ForecastView
from ui.navigation import BottomNav, Header, screen
from ui.simulation import SimulationView
from ui.theme import NAV_SPACE, SIMULATION
from ui.widgets import with_jungle
from ui.today import TodayView

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


class Views:
    """The three tabs (Today, Forecast, Fires) and the full-screen simulation, built in the app's
    current language."""

    def __init__(self, app: App, layout: str = "phone"):
        """`layout`: "phone" (the app), "banner" (the web version on a phone: an ad strip just
        above the tabs) or "wide" (the web version on a computer: see ui/web_layout.py)."""
        self.app = app
        self.wide = layout == "wide"
        self.header = Header(app)
        self.today = TodayView(app)
        self.forecast = ForecastView(app)
        self.fires = FiresView(app)
        self.sim = SimulationView(app)

        if self.wide:
            web_layout.arrange(self)
            self.top_tabs = web_layout.TopTabs(app)
            sim = web_layout.centred(self.sim.body, 560)  # the forest at its own size, not stretched
            built = [screen(app, view.control, tabs=False) for view in (self.today, self.forecast, self.fires)]
            built.append(screen(app, sim, tabs=False))
        else:
            self.nav = BottomNav(app)
            extra = BANNER_HEIGHT if layout == "banner" else 0
            built = [screen(app, view.control, bottom_extra=extra) for view in (self.today, self.forecast, self.fires)]
            built.append(screen(app, self.sim.body, tabs=False))
        self.screens = [view for view, _ in built]
        # The simulation has its own green bar with a back arrow, instead of the band and the tabs
        self.screens[SIMULATION] = ft.Column([self.sim.header, self.screens[SIMULATION]], spacing=0, expand=True)
        self.hints = [hint for _, hint in built]  # "More below" for each screen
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
        if self.wide:
            self.root = web_layout.root(app, self, app.layout[1])
            return
        bottom = ft.Column([ad_banner(app), self.nav.control], spacing=0, tight=True) if layout == "banner" \
            else self.nav.control
        self.tabs = ft.Container(bottom, left=0, right=0, bottom=0)  # the banner goes and comes with the tabs
        leaves_bottom = NAV_SPACE + (BANNER_HEIGHT if layout == "banner" else 0) - 30
        self.root = ft.Stack(
            [ft.Column([self.header.control, with_jungle(self.switcher, 280, leaves_bottom)], expand=True, spacing=0),
             self.tabs],
            expand=True,
        )

    def show_screen(self, index: int):
        full = index == SIMULATION
        if self.wide:
            self.top_tabs.select(index)  # the simulation keeps the top bar, with no tab underlined
        else:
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
