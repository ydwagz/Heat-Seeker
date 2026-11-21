"""Fire Risk screen: the big gauge, the weather behind it, the fire simulation window and the heat calculator."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

from core.fire_sim import (
    OBJECTS_PER_FOREST,
    PREDICTION_RUNS,
    count_trees,
    has_fire,
    make_forest,
    spread,
    start_fire,
)
from core.heat import heat_risk_checker
from ui import forest
from ui.dial import DangerDial
from ui.forest import CASE_OBJECTS, GRID_SIZE, STEP_SECONDS, forest_grid, forest_legend, paint_forest
from ui.home import day_name, scenario_card, week_row
from ui.theme import (
    BAND,
    CANVAS,
    DANGER_COLORS,
    FLAME,
    FLAME_TINT,
    FONT,
    FOREST,
    GEORGIAN,
    HEAT_TINTS,
    INK,
    LINE,
    MINT,
    MUTED,
    PANEL,
    RISK_COLORS,
    SAFE_LEVELS,
)
from ui.widgets import (
    card,
    display,
    input_field,
    pill,
    primary_button,
    rich,
    section_header,
    section_title,
    text,
    tint_by_danger,
    title,
    to_unit,
)

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


def heat_calculator(app: App) -> ft.Control:
    t = app.t
    temp_field = input_field(t("calc.temperature"), "35", "°C", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
    rh_field = input_field(t("calc.humidity"), "60", "%", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
    # hidden until there's something to show, so the card has no empty space at the bottom
    message = text("", size=14, color=FLAME, visible=False)
    result = display("", size=30 if app.lang == "en" else 22, visible=False)
    level_label = text("", size=16, weight=ft.FontWeight.W_600)
    level = pill(level_label, FOREST, MINT, ft.CupertinoIcons.THERMOMETER)
    level.visible = False

    def on_check(e):
        try:
            risk = heat_risk_checker(float(temp_field.value), float(rh_field.value))
        except ValueError:
            message.value, message.visible = t("calc.invalid"), True
            result.visible = level.visible = False
            app.page.update()
            return
        message.visible = False
        result.visible = level.visible = True
        result.value = t("calc.result", c=f"{risk['hi_c']:.0f}", f=f"{risk['hi_f']:.0f}")
        level_label.value = t(f"risk.{risk['level']}")
        level_label.color = level.content.controls[0].color = RISK_COLORS[risk["level"]]
        level.bgcolor = HEAT_TINTS[risk["level"]]
        app.page.update()

    return card(ft.Column(
        [
            section_header(ft.CupertinoIcons.THERMOMETER, t("calc.title"), "#D9630B", "#FFE8D2"),
            ft.Container(height=6),
            ft.Row([temp_field, rh_field], spacing=12),
            ft.Container(height=4),
            primary_button(t("calc.check"), on_check, icon=ft.CupertinoIcons.CHECKMARK_ALT),
            message,
            result,
            ft.Row([level], alignment=ft.MainAxisAlignment.CENTER),
        ],
        spacing=10,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    ), padding=ft.Padding.symmetric(horizontal=18, vertical=20))


class PredictionView:
    """Fire danger for the chosen place, worked out from live weather, plus Predict fire."""

    def __init__(self, app: App):
        self.app = app
        t = app.t
        self.dial = DangerDial(app, width=int(min(290, app.content_width - 24 - 6)), show_index=False)
        self.conditions = text("", size=13.5, color=MUTED)  # status line while there's no prediction
        self.explain = text("", size=16, color=INK, style=ft.TextStyle(height=1.35))
        # Four compact weather stats: icon, value, label
        self.stat_values = [display("", size=24 if app.lang == "en" else 19, weight=ft.FontWeight.W_600) for _ in range(4)]
        # No words under the numbers; only the wind keeps its unit (km/h) small underneath
        self.stat_labels = [text("", size=12, color=MUTED, visible=False) for _ in range(4)]
        # Coloured by what they are: warm air, water, moving air, sun or night
        self.stat_icons = [ft.Icon(icon, color=color, size=26) for icon, color in (
            (ft.CupertinoIcons.THERMOMETER, "#EA580C"), (ft.CupertinoIcons.DROP, "#2563EB"),
            (ft.CupertinoIcons.WIND, "#0D9488"), (ft.CupertinoIcons.SUN_MAX, "#D97706"),
        )]
        self.stats = ft.Container(
            ft.Row(
                [
                    ft.Column([icon, value, label], spacing=1, tight=True, expand=True,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                    for icon, value, label in zip(self.stat_icons, self.stat_values, self.stat_labels)
                ],
                spacing=2,
            ),
            bgcolor=PANEL,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=2, vertical=12),
            visible=False,
        )
        # Next 7 days of fire danger, and the riskiest of them
        self.week_list = ft.Column(spacing=6, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.week_peak = text("", size=16, color=INK)
        self.peak_chip = ft.Container(
            self.week_peak, border_radius=14, padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        )
        self.week_block = card(
            ft.Column(
                [
                    section_header(ft.CupertinoIcons.CALENDAR, t("risk.week_title"), BAND, MINT),
                    ft.Container(height=6),
                    self.week_list,
                    ft.Container(height=8),
                    self.peak_chip,  # full width, so a long Georgian line wraps instead of running off
                ],
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=18),
            visible=False,
        )
        # The explanation lives behind the "i": the screen itself shows only the gauge and numbers
        self.info_button = ft.IconButton(
            ft.CupertinoIcons.INFO_CIRCLE, icon_color=MUTED, icon_size=24, tooltip=t("risk.info"),
            on_click=self.show_info, visible=False,
        )
        self.panel = card(
            padding=ft.Padding.symmetric(horizontal=12, vertical=20),
            content=ft.Stack(
                [
                    ft.Column(
                        [
                            self.dial.control,
                            ft.Container(height=8),
                            self.conditions,
                            self.stats,
                        ],
                        spacing=6,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Container(self.info_button, right=-8, top=-14),
                ],
            ),
        )
        self.cards = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        # Detail for the selected case: built once, so Predict fire can animate the same grid
        self.case_title = section_title("")
        self.case_about = text("", size=14.5, color=MUTED)
        self.callout = ft.Text("", size=17, color=INK, font_family=FONT, font_family_fallback=[GEORGIAN], text_align=ft.TextAlign.CENTER)
        self.callout_detail = text("", size=13.5, color=MUTED)
        grid, self.cells = forest_grid(GRID_SIZE, GRID_SIZE, forest.SAMPLE_CELL)
        self.legend = ft.Row(spacing=14, run_spacing=6, wrap=True, alignment=ft.MainAxisAlignment.CENTER)
        self.predict_button = primary_button(t("predict.button"), self.start, color=FLAME, icon=ft.CupertinoIcons.FLAME_FILL)
        self.outcome = ft.Text("", size=14, color=INK, font_family=FONT, font_family_fallback=[GEORGIAN], text_align=ft.TextAlign.CENTER)
        self.detail = ft.Column(
            [
                self.case_about,
                ft.Container(height=2),
                ft.Container(
                    bgcolor=PANEL,
                    border_radius=12,
                    content=ft.Column(
                        [
                            self.callout,
                            self.callout_detail,
                            ft.Container(grid, margin=ft.Margin.only(top=10), alignment=ft.Alignment.CENTER),
                            ft.Container(self.legend, margin=ft.Margin.only(top=10)),
                        ],
                        spacing=4,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.Padding.symmetric(horizontal=10, vertical=16),
                ),
                ft.Container(height=2),
                self.outcome,
            ],
            spacing=8,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        # The forest opens in its own window; the X appears once the fire has burned out
        self.case_title.text_align = ft.TextAlign.LEFT
        self.close_button = ft.IconButton(
            ft.CupertinoIcons.XMARK, icon_color=INK, icon_size=22, tooltip=t("predict.close"),
            visible=False, on_click=lambda e: app.page.pop_dialog(),
        )
        self.dialog = ft.AlertDialog(
            modal=True,
            bgcolor=CANVAS,
            shape=ft.RoundedRectangleBorder(radius=18),
            inset_padding=ft.Padding.symmetric(horizontal=12, vertical=24),
            title_padding=ft.Padding.only(left=20, right=8, top=12, bottom=0),
            content_padding=ft.Padding.only(left=16, right=16, top=8, bottom=18),
            title=ft.Row(
                [ft.Container(self.case_title, expand=True), self.close_button],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            content=ft.Container(self.detail, width=360),  # sized to its content, no empty space below
        )
        self.control = ft.Column(
            [title(t("risk.title"), app.lang), self.panel],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        # In the Home card, under the weather: heat alone, glass, flammable litter, then the button
        self.scenarios = ft.Column(
            [
                ft.Divider(height=8, color=LINE),
                section_header(ft.CupertinoIcons.FLAME, t("cases.title"), FLAME, FLAME_TINT),
                text(t("cases.caption"), size=13.5, color=MUTED, text_align=ft.TextAlign.LEFT),
                ft.Container(height=2),
                self.cards,
                ft.Container(height=4),
                self.predict_button,
            ],
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            visible=False,
        )

    def show_info(self, e):
        """The words behind the gauge: the index, what the weather means for a fire, the advice."""
        app, t = self.app, self.app.t
        if not app.prediction:
            return
        today = app.prediction["fwi"]
        left = ft.TextAlign.LEFT
        lines = [
            text(t("risk.fwi_line", value=f"{today.fwi:.1f}"), size=14, color=MUTED, text_align=left),
            text(self.explain.value, size=16, color=INK, text_align=left),
            text(t(f"advice.{today.danger}"), size=16, color=DANGER_COLORS[today.danger][0],
                 weight=ft.FontWeight.W_600, text_align=left),
        ]
        app.page.show_dialog(ft.AlertDialog(
            bgcolor=CANVAS,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=display(t("risk.info"), size=26, text_align=ft.TextAlign.LEFT),
            content=ft.Container(ft.Column(lines, spacing=12, tight=True), width=320),
            actions=[ft.TextButton(t("predict.close"), on_click=lambda e: app.page.pop_dialog())],
        ))

    def select(self, key: str):
        if self.app.animating:
            return
        self.app.selected_case = key
        self.render()
        self.app.page.update()

    async def start(self, e):
        """Open the forest window and run the simulation in it."""
        if self.app.animating:
            return
        self.close_button.visible = False
        self.outcome.spans = []
        self.outcome.value, self.outcome.color = self.app.t("predict.getting"), MUTED
        self.app.page.show_dialog(self.dialog)
        await self.predict(e)

    async def predict(self, e):
        """Fetch the current weather, then light a fire in the selected forest and let it spread."""
        app, t = self.app, self.app.t
        if app.animating:
            return
        app.animating = True
        app.fire_run = None
        self.render()
        app.page.update()

        await app.refresh_weather()
        while app._predicting:  # a refresh started elsewhere may still be finishing
            await asyncio.sleep(0.1)
        if app.weather_status == "error" or not app.prediction:
            app.animating = False
            app.views.prediction.render(message=t("predict.offline"))
            self.close_button.visible = True
            app.page.update()
            return

        p, key = app.prediction["result"], app.selected_case
        grid = make_forest(GRID_SIZE, CASE_OBJECTS[key], OBJECTS_PER_FOREST)
        total = count_trees(grid)
        start_fire(grid, CASE_OBJECTS[key])
        while True:
            view = app.views.prediction  # the screen is rebuilt if the language changes meanwhile
            view.outcome.spans = []
            view.outcome.value, view.outcome.color = app.t("predict.burning", toward=app.t(f"toward.{p['wind']}")), FLAME
            paint_forest(view.cells, grid, forest.SAMPLE_CELL)
            app.page.update()
            if not has_fire(grid):
                break
            await asyncio.sleep(STEP_SECONDS)
            spread(grid, p["wind"], p["danger"], p["wind_strength"])

        app.fire_run = {"case": key, "grid": grid, "burned": total - count_trees(grid), "total": total, "wind": p["wind"]}
        app.animating = False
        app.views.prediction.render()
        self.close_button.visible = True  # the fire is out: let them close the window
        app.page.update()

    def render(self, message: str | None = None):
        app, t = self.app, self.app.t
        self.scenarios.visible = bool(app.prediction)
        self.stats.visible, self.conditions.visible = False, True
        self.predict_button.disabled = app.animating
        self.predict_button.content = t("predict.running") if app.animating else t("predict.button")

        self.explain.value = ""
        tint_by_danger(self.panel, None)
        if app.prediction_status == "error" and not app.prediction:
            self.dial.render(None, "error")
            self.conditions.value = t("risk.no_weather")
            return
        if not app.prediction:
            self.dial.render(None, "waiting")
            self.conditions.value = t("risk.simulating", runs=PREDICTION_RUNS)
            return

        w, p, today = app.prediction["weather"], app.prediction["result"], app.prediction["fwi"]
        week = app.prediction["week"]
        level = today.danger
        color, tint = DANGER_COLORS[level]
        self.week_list.controls = [week_row(app, i, d) for i, d in enumerate(week)]
        peak_index = max(range(len(week)), key=lambda i: week[i]["fwi"].fwi)
        peak = week[peak_index]["fwi"]
        self.week_peak.value = ""
        peak_key = "risk.week_peak_safe" if peak.danger in SAFE_LEVELS else "risk.week_peak"
        self.week_peak.spans = rich(
            t(peak_key, level=t(f"danger.{peak.danger}"), day=day_name(app, week[peak_index]["date"], peak_index, long=True)),
            bold_color=DANGER_COLORS[peak.danger][0],
        )
        self.peak_chip.bgcolor = DANGER_COLORS[peak.danger][1]
        self.week_block.visible = True
        if not w["is_day"]:
            light = "night"
        elif p["sun"] < 0.05:
            light = "overcast"
        else:
            light = "sun"
        self.dial.render(today.fwi, "ready")
        tint_by_danger(self.panel, level)
        self.conditions.visible, self.stats.visible, self.info_button.visible = False, True, True
        values = [
            f"{to_unit(w['temperature_2m'], app.unit):.0f}°{app.unit}",
            f"{w['relative_humidity_2m']}%",
            f"{w['wind_speed_10m']:.0f}",  # the unit (km/h) sits small underneath, so the number never wraps
            f"{p['sun'] * 100:.0f}%" if light == "sun" else "–",
        ]
        labels = ["", "", t("risk.stat_wind_unit"), ""]  # no words under the numbers
        for value_text, label_text, value, label in zip(self.stat_values, self.stat_labels, values, labels):
            value_text.value, label_text.value = value, label
        self.stat_labels[2].visible = True  # wind: its unit under the number
        self.stat_labels[2].value = t("risk.stat_wind_unit")
        self.stat_icons[3].icon, self.stat_icons[3].color = {
            "sun": (ft.CupertinoIcons.SUN_MAX, "#D97706"),
            "overcast": (ft.CupertinoIcons.CLOUD, "#475569"),
            "night": (ft.CupertinoIcons.MOON, "#4F46E5"),
        }[light]
        self.explain.value = t(f"risk.explain.{light}", toward=t(f"toward.{p['wind']}"))

        results = p["results"]
        self.cards.controls = [
            scenario_card(app, r, r["key"] == app.selected_case, lambda e, k=r["key"]: self.select(k)) for r in results
        ]
        result = next(r for r in results if r["key"] == app.selected_case)
        self.case_title.value = t(f"case.{result['key']}")
        self.case_about.value = t(f"case.{result['key']}.about")
        self.legend.controls = forest_legend(app, result["key"])
        self.callout.spans = rich(t("risk.callout", burned=f"{result['avg_burned']:.0f}", total=result["total_trees"]))
        self.callout_detail.value = t(
            "risk.callout_detail", chance=f"{result['fire_chance']:.0f}", worst=result["max_burned"]
        )
        if app.animating:
            return  # the animation owns the grid and the outcome line

        run = app.fire_run if app.fire_run and app.fire_run["case"] == app.selected_case else None
        paint_forest(self.cells, run["grid"] if run else result["sample_grid"], forest.SAMPLE_CELL)
        self.outcome.spans = []
        if message:
            self.outcome.value, self.outcome.color = message, FLAME
        elif run:
            self.outcome.value, self.outcome.color = "", INK
            self.outcome.spans = rich(
                t("predict.result", burned=run["burned"], total=run["total"], toward=t(f"toward.{run['wind']}")),
                bold_color=FLAME if run["burned"] else FOREST,
            )
        else:
            self.outcome.value, self.outcome.color = t("predict.hint"), MUTED
