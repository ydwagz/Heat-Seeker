"""What a fire would do here: a full screen opened from the forest door on Today. Pick how the
fire starts (heat alone, broken glass, a cigarette), watch it spread through a forest in today's
weather, and read the result of the 300-forest simulation in plain words."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

from core.briefing import sim_level
from core.fire_sim import OBJECTS_PER_FOREST, PREDICTION_RUNS, count_trees, has_fire, make_forest, spread, start_fire
from ui import forest
from ui.forest import CASE_OBJECTS, GRID_SIZE, STEP_SECONDS, forest_grid, paint_forest
from ui.theme import (
    BAND, CARD, CASE_ICONS, DANGER_COLORS, FOREST, INK, LINE, MINT, MUTED, PAGE_PADDING, PANEL, SIMULATION,
)
from ui.widgets import display, image, rich, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


CASES = ["natural", "glass", "flammable"]
COUNT_SECONDS = 0.6  # the result number counts up over this long


def left(value: str = "", **kwargs) -> ft.Text:
    return text(value, text_align=ft.TextAlign.LEFT, **kwargs)


class SimulationView:
    def __init__(self, app: App):
        self.app = app
        t = app.t
        back = ft.IconButton(ft.CupertinoIcons.ARROW_LEFT, icon_color=CARD, icon_size=24, tooltip=t("sim.back"),
                             on_click=lambda e: app.close_simulation())
        self.header = ft.Container(
            bgcolor=BAND,
            content=ft.SafeArea(
                ft.Container(
                    ft.Row([back, ft.Container(display(t("sim.title"), size=24 if app.lang == "en" else 19, color=CARD,
                                                       text_align=ft.TextAlign.LEFT), expand=True)],
                           spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=ft.Padding.only(left=6, right=PAGE_PADDING, top=6, bottom=10),
                ),
                avoid_intrusions_bottom=False,
            ),
        )
        self.case_buttons = {key: ft.Container(expand=True) for key in CASES}
        grid, self.cells = forest_grid(GRID_SIZE, GRID_SIZE, forest.SAMPLE_CELL)
        self.wind_line = left("", size=14, color=MUTED)
        self.replay = ft.OutlinedButton(
            t("sim.replay"), icon=ft.CupertinoIcons.ARROW_CLOCKWISE, on_click=self.on_replay,
            style=ft.ButtonStyle(color=FOREST, side=ft.BorderSide(1, LINE), shape=ft.RoundedRectangleBorder(radius=12),
                                 padding=ft.Padding.symmetric(horizontal=14)),
        )
        self.run_line = left("", size=14.5, color=INK)
        self.number = display("", size=60, style=ft.TextStyle(height=1.0))
        self.number_label = left("", size=16, weight=ft.FontWeight.W_600)
        self.detail = left("", size=14.5, color=INK, style=ft.TextStyle(height=1.35))
        self.about = left("", size=14, color=MUTED, style=ft.TextStyle(height=1.35))
        self.waiting = left(t("sim.waiting"), size=15, color=MUTED)
        self.result = ft.Column(
            [ft.Row([self.number, ft.Container(self.number_label, expand=True)], spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER),
             self.detail],
            spacing=6,
        )
        self.body = ft.Column(
            [
                ft.Row(list(self.case_buttons.values()), spacing=8),
                ft.Container(grid, bgcolor=PANEL, border_radius=14, alignment=ft.Alignment.CENTER,
                             padding=ft.Padding.symmetric(vertical=12)),
                ft.Row([ft.Icon(ft.CupertinoIcons.WIND, size=18, color=MUTED), ft.Container(self.wind_line, expand=True),
                        self.replay], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                self.run_line,
                self.waiting,
                self.result,
                ft.Container(self.about, border=ft.Border.only(top=ft.BorderSide(1, LINE)),
                             padding=ft.Padding.only(top=12), margin=ft.Margin.only(top=6)),
            ],
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.playing = False

    def case_button(self, key: str) -> ft.Control:
        t, selected = self.app.t, key == self.app.selected_case
        return ft.Container(
            ft.Column([image(CASE_ICONS[key], 34), text(t(f"case.{key}"), size=13 if self.app.lang == "en" else 11.5,
                                                         weight=ft.FontWeight.W_600, max_lines=2)],
                      spacing=4, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            expand=True, on_click=lambda e: self.select(key), ink=True,
            bgcolor=MINT if selected else CARD, border_radius=14,
            border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
            padding=ft.Padding.symmetric(horizontal=4, vertical=10),
        )

    def select(self, key: str):
        if key == self.app.selected_case:
            return
        self.app.selected_case = key
        self.render()
        self.app.page.update()
        self.app.page.run_task(self.play)

    def on_replay(self, e):
        self.app.page.run_task(self.play)

    def result_for(self, key: str) -> dict | None:
        p = self.app.prediction
        return next(r for r in p["result"]["results"] if r["key"] == key) if p else None

    def render(self, count: int | None = None):
        """Draw everything but the forest itself (`play` owns that). `count` shows the result
        number part-way through its count-up."""
        app, t = self.app, self.app.t
        row = self.body.controls[0]
        row.controls = [self.case_button(key) for key in CASES]
        result = self.result_for(app.selected_case)
        self.waiting.visible = result is None
        self.result.visible = self.replay.visible = result is not None
        key = app.selected_case
        self.about.value = f"{t(f'case.{key}.about')} {t('sim.average', runs=PREDICTION_RUNS)}"
        if result is None:
            self.wind_line.value, self.run_line.value, self.run_line.spans = "", "", []
            return
        p, w = app.prediction["result"], app.prediction["weather"]
        self.wind_line.value = t("sim.wind", speed=f"{w['wind_speed_10m']:.0f}", toward=t(f"toward.{p['wind']}"))
        n = round(result["avg_percent"])
        if n == 0:
            self.number.value, self.number.color = "0", DANGER_COLORS["Very low"][0]
            self.number_label.value = t("sim.zero")
            self.detail.value = t(f"sim.zero.{key}")
            return
        level = sim_level(result["avg_percent"])
        self.number.value = str(n if count is None else count)
        self.number.color = DANGER_COLORS[level][0]
        self.number_label.value = t("sim.avg")
        facts = t("sim.detail", chance=f"{result['fire_chance']:.0f}", worst=result["max_burned"])
        self.detail.value = f"{facts} {t(f'sim.mean.{level}')}"

    async def play(self):
        """Light one forest for the picked case and let the fire spread, step by step, with
        today's wind and danger. Then count the result up."""
        app, t = self.app, self.app.t
        if self.playing:
            return
        result = self.result_for(app.selected_case)
        self.render()
        if result is None:
            paint_forest(self.cells, make_forest(GRID_SIZE, None, 0), forest.SAMPLE_CELL)
            app.page.update()
            return
        self.playing = app.animating = True
        try:
            p = app.prediction["result"]
            obj = CASE_OBJECTS[app.selected_case]
            grid = make_forest(GRID_SIZE, obj, OBJECTS_PER_FOREST)
            total = count_trees(grid)
            if result["fire_chance"] > 0:  # no fire can start today in this case: show the forest as it is
                start_fire(grid, obj)
            self.run_line.spans, self.run_line.value, self.run_line.color = [], t("sim.burning"), MUTED
            while True:
                if app.views is None or app.views.sim is not self or app.screen != SIMULATION:
                    return  # left the screen, or it was rebuilt in another language
                paint_forest(self.cells, grid, forest.SAMPLE_CELL)
                app.page.update()
                if not has_fire(grid):
                    break
                await asyncio.sleep(STEP_SECONDS)
                spread(grid, p["wind"], p["danger"], p["wind_strength"])
            burned = total - count_trees(grid)
            self.run_line.value, self.run_line.color = "", INK
            self.run_line.spans = rich(t("sim.run", burned=burned, total=total),
                                       bold_color=DANGER_COLORS["Very high"][0] if burned else FOREST)
            await self.count_up(round(result["avg_percent"]))
        finally:
            self.playing = app.animating = False

    async def count_up(self, target: int):
        steps = 12
        for i in range(1, steps + 1):
            self.render(count=round(target * i / steps))
            self.app.page.update()
            await asyncio.sleep(COUNT_SECONDS / steps)
