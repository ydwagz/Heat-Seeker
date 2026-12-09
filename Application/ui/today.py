"""Today: the answer first (how dangerous fire is today, in plain words, and what to do), then a
door to each of the other screens with a live preview of it, then heat for people and a small
weather strip. People who open the app for a few seconds get the answer; the doors show there
is more."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft
import flet.canvas as cv

from core.briefing import ACTIONS, nearest_km
from core.fire_marks import COLORS as FIRE_COLORS
from core.fire_sim import FIRE, FLAMMABLE, TREE, has_fire, spread
from core.heat import heat_risk_checker
from core.nasa_firms import DAYS as FIRE_DAYS
from ui import geo
from ui.fires import fire_mark_of, real_fires
from ui.forest import forest_grid, paint_forest
from ui.home import day_name, weather_icon_name, week_summary
from ui.theme import (
    BAND,
    CARD,
    DANGER_COLORS,
    FAINT,
    FIRES,
    FOREST,
    FORECAST,
    INK,
    LINE,
    MUTED,
    PANEL,
    RISK_COLORS,
    SIMULATION,
    TODAY,
)
from ui.widgets import card, display, image, primary_button, rich, text, to_unit

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


LEVELS = list(DANGER_COLORS)  # Very low .. Extreme
CARD_PADDING = 18
MAP_FILL = "#DCE5DA"  # Georgia's land on the small map: a shade darker than the sage panel
MINI_ROWS, MINI_COLS = 5, 10
MINI_STEP = 0.42  # seconds between steps of the small forest's fire
MINI_PAUSE = 1.6  # seconds the burned forest stays before it grows back

# Pictures for the "What you can do" lines (core.briefing.ACTIONS names them)
ACTION_ICONS = {
    "check": ft.CupertinoIcons.CHECKMARK_ALT_CIRCLE,
    "flame": ft.CupertinoIcons.FLAME,
    "noflame": ft.Icons.FIRE_EXTINGUISHER,
    "cig": ft.Icons.SMOKE_FREE,
    "drop": ft.CupertinoIcons.DROP,
    "bottle": ft.Icons.LIQUOR,
    "car": ft.Icons.DIRECTIONS_CAR_OUTLINED,
    "bag": ft.Icons.BACKPACK_OUTLINED,
}
CALL_RED = "#C62828"


def left(value: str = "", **kwargs) -> ft.Text:
    return text(value, text_align=ft.TextAlign.LEFT, **kwargs)


def level_size(word: str, lang: str) -> int:
    """The level word is the biggest thing on the screen; long words step down to stay on one line."""
    size = 60 if len(word) <= 8 else 48 if len(word) <= 11 else 40
    return size if lang == "en" else round(size * 0.72)  # Georgian letters are wider


def door(title: str, preview: ft.Control, line: ft.Text, on_click) -> ft.Container:
    """A card that previews another screen and opens it."""
    heading = ft.Row(
        [ft.Container(display(title, size=22, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT), expand=True),
         ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, color=FAINT, size=18)],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return card(
        ft.Column([heading, preview, line], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        on_click=on_click, ink=True, padding=ft.Padding.only(left=16, right=14, top=14, bottom=16),
    )


class MiniMap:
    """A small drawing of Georgia with today's fires as pulsing dots and the chosen place as a
    black dot. It's a preview: the real satellite map is on the Fires tab."""

    def __init__(self, width: float):
        self.width = width
        pad = 8
        outline = geo.GEORGIA["outline"]
        self.scale = (width - 2 * pad) / ((geo.LON_MAX - geo.LON_MIN) * geo.LON_SQUEEZE)
        self.pad = pad
        self.height = round((geo.LAT_MAX - geo.LAT_MIN) * self.scale + 2 * pad)
        points = [self.xy(lat, lon) for lon, lat in outline]
        land = [cv.Path.MoveTo(*points[0]), *[cv.Path.LineTo(*p) for p in points[1:]], cv.Path.Close()]
        self.canvas = cv.Canvas(
            [cv.Path(land, paint=ft.Paint(color=MAP_FILL, style=ft.PaintingStyle.FILL)),
             cv.Path(land, paint=ft.Paint(color="#B9C8B7", style=ft.PaintingStyle.STROKE, stroke_width=1.2))],
            width=width, height=self.height,
        )
        self.marks = ft.Stack([], width=width, height=self.height, clip_behavior=ft.ClipBehavior.NONE)
        self.rings: list[ft.Container] = []
        self.control = ft.Container(
            ft.Stack([self.canvas, self.marks], width=width, height=self.height),
            bgcolor=PANEL, border_radius=10, alignment=ft.Alignment.CENTER,
        )

    def xy(self, lat: float, lon: float) -> tuple[float, float]:
        x = self.pad + (lon - geo.LON_MIN) * geo.LON_SQUEEZE * self.scale
        y = self.pad + (geo.LAT_MAX - lat) * self.scale
        return x, y

    def render(self, groups: list[dict], place: dict):
        marks, self.rings = [], []
        for group in sorted(groups, key=lambda g: -fire_mark_of(g)["size"]):
            fire = group["fire"]
            x, y = self.xy(float(fire["latitude"]), float(fire["longitude"]))
            if group.get("industrial"):
                marks.append(ft.Container(width=9, height=9, border_radius=2, bgcolor="#4B5563",
                                          left=x - 4.5, top=y - 4.5))
                continue
            mark = fire_mark_of(group)
            d = max(8.0, mark["size"] * 0.55)
            ring = ft.Container(width=d, height=d, border_radius=d / 2, border=ft.Border.all(2, mark["color"]),
                                left=x - d / 2, top=y - d / 2, opacity=0.0, scale=1.0)
            self.rings.append(ring)
            marks += [ring, ft.Container(width=d, height=d, border_radius=d / 2, bgcolor=mark["color"],
                                         border=ft.Border.all(1.2, CARD), left=x - d / 2, top=y - d / 2)]
        x, y = self.xy(place["lat"], place["lon"])
        marks.append(ft.Container(width=8, height=8, border_radius=4, bgcolor=INK, border=ft.Border.all(1.5, CARD),
                                  left=x - 4, top=y - 4))
        self.marks.controls = marks


class TodayView:
    """The first tab."""

    def __init__(self, app: App):
        self.app = app
        t = app.t
        inner = app.content_width - 2 * CARD_PADDING
        self.revealed = app.loader is None  # on the very first start, the cards rise in once it's loaded

        # --- the verdict ---------------------------------------------------------------------
        self.caption = left(t("today.caption"), size=14, color=MUTED, weight=ft.FontWeight.W_500)
        self.level = display("…", size=48, color=FAINT, text_align=ft.TextAlign.LEFT,
                             style=ft.TextStyle(height=1.0))
        self.meaning = left(t("today.waiting"), size=16, color=INK, style=ft.TextStyle(height=1.35))
        bars = ft.Row(
            [ft.Container(height=8, expand=True, border_radius=4, bgcolor=DANGER_COLORS[l][0]) for l in LEVELS],
            spacing=4, top=14, left=0, right=0,
        )
        self.marker = ft.Container(
            ft.Icon(ft.Icons.ARROW_DROP_DOWN, size=26, color=INK), width=26, height=18,
            alignment=ft.Alignment.TOP_CENTER, left=-13, top=-6, opacity=0.0,
            animate_position=ft.Animation(800, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_opacity=ft.Animation(300),
        )
        self.scale_width = inner
        ends = ft.Row([text(t("danger.Very low"), size=12, color=MUTED), text(t("danger.Extreme"), size=12, color=MUTED)],
                      alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        self.scale = ft.Column(
            [ft.Stack([bars, self.marker], height=24, clip_behavior=ft.ClipBehavior.NONE), ends],
            spacing=2, visible=False,
        )
        self.actions_button = primary_button(t("today.actions"), lambda e: app.page.show_dialog(actions_sheet(app)),
                                             color=FOREST, icon=ft.CupertinoIcons.ARROW_RIGHT)
        self.actions_button.visible = False
        self.live_dot = ft.Container(width=8, height=8, border_radius=4, bgcolor=FOREST,
                                     animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT))
        self.live_text = left("", size=13, color=MUTED)
        self.live = ft.Row([self.live_dot, self.live_text], spacing=8, visible=False)
        self.verdict = ft.Container(
            ft.Column([self.caption, self.level, self.meaning, ft.Container(height=2), self.scale,
                       self.actions_button, self.live],
                      spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            bgcolor=CARD, border=ft.Border.all(1, LINE), border_radius=16,
            padding=ft.Padding.symmetric(horizontal=CARD_PADDING, vertical=18),
            animate=ft.Animation(600, ft.AnimationCurve.EASE_OUT),
        )

        # --- door 1: a small forest where a dropped cigarette starts a fire ---------------------
        cell = int(max(18, min(28, (app.content_width - 30) / MINI_COLS)))
        self.mini_cell = cell
        grid, self.mini_cells = forest_grid(MINI_ROWS, MINI_COLS, cell)
        paint_forest(self.mini_cells, [[TREE] * MINI_COLS for _ in range(MINI_ROWS)], cell)
        self.forest_line = left(t("door.forest_wait"), size=14.5, color=INK)
        forest_door = door(t("door.forest"), ft.Container(grid, alignment=ft.Alignment.CENTER),
                           self.forest_line, lambda e: app.go_to(SIMULATION))

        # --- door 2: Georgia with today's fires ------------------------------------------------
        self.mini_map = MiniMap(app.content_width - 30)
        self.fires_line = left(t("door.fires_loading"), size=14.5, color=INK)
        fires_door = door(t("door.fires"), self.mini_map.control, self.fires_line, lambda e: app.go_to(FIRES))

        # --- door 3: the week as seven coloured bars --------------------------------------------
        self.week_bars = ft.Row(spacing=6, height=74, vertical_alignment=ft.CrossAxisAlignment.END)
        self.week_line = left(t("sim.waiting"), size=14.5, color=INK)
        week_door = door(t("door.week"), self.week_bars, self.week_line, lambda e: app.go_to(FORECAST))

        # --- heat for people, then the weather itself --------------------------------------------
        self.heat_icon = ft.Icon(ft.CupertinoIcons.THERMOMETER, size=28, color=MUTED)
        self.heat_feels = display("", size=28, text_align=ft.TextAlign.LEFT)
        self.heat_level = left("", size=15, weight=ft.FontWeight.W_600)
        self.heat_advice = left("", size=14, color=MUTED)
        self.heat_card = card(
            ft.Row(
                [ft.Container(self.heat_icon, padding=ft.Padding.only(top=2)),
                 ft.Column([left(t("heat.caption"), size=13, color=MUTED, weight=ft.FontWeight.W_500),
                            self.heat_feels, self.heat_level, self.heat_advice], spacing=2, expand=True)],
                spacing=12, vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=14), visible=False,
        )
        self.picture = ft.Container(width=44, height=44)
        self.temp = display("", size=34, weight=ft.FontWeight.W_600)
        self.strip_lines = [left("", size=13, color=MUTED) for _ in range(3)]
        strip_icons = [ft.CupertinoIcons.DROP, ft.CupertinoIcons.WIND, ft.CupertinoIcons.CLOUD]
        self.weather_strip = ft.Container(
            ft.Row(
                [self.picture, self.temp,
                 ft.Column([ft.Row([ft.Icon(icon, size=14, color=FAINT), line], spacing=6)
                            for icon, line in zip(strip_icons, self.strip_lines)],
                           spacing=2, expand=True, horizontal_alignment=ft.CrossAxisAlignment.END)],
                spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=PANEL, border_radius=12, padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            visible=False,
        )

        self.rising = [forest_door, fires_door, week_door, self.heat_card, self.weather_strip]
        for item in [self.verdict, *self.rising]:
            item.animate_opacity = ft.Animation(420, ft.AnimationCurve.EASE_OUT)
            item.animate_offset = ft.Animation(520, ft.AnimationCurve.EASE_OUT_CUBIC)
            if not self.revealed:
                item.opacity, item.offset = 0.0, ft.Offset(0, 0.12)
        self.control = ft.Column([self.verdict, *self.rising], spacing=14,
                                 horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.marker_level: str | None = None

    # --- motion --------------------------------------------------------------------------------
    async def reveal(self):
        """First start only: the verdict, then each card below it, rise into place one by one."""
        if self.revealed:
            return
        self.revealed = True
        for item in [self.verdict, *self.rising]:
            item.opacity, item.offset = 1.0, ft.Offset(0, 0)
            self.app.page.update()
            await asyncio.sleep(0.09)

    async def slide_marker(self, level: str):
        """The marker starts at the green end and slides to today's level."""
        target = (LEVELS.index(level) + 0.5) / len(LEVELS) * self.scale_width - 13
        self.marker.left, self.marker.opacity = -13, 1.0
        self.app.page.update()
        await asyncio.sleep(0.25)
        self.marker.left = target
        self.app.page.update()

    async def burn_forever(self):
        """The small forest on the first door: a dropped cigarette catches with today's danger and
        wind, the fire spreads, the forest grows back, and again. Only while Today is open."""
        app = self.app
        while True:
            if app.views is None or app.views.today is not self:
                return  # the screens were rebuilt (language change): the new Today runs its own loop
            p = app.prediction["result"] if app.prediction else None
            if app.screen != TODAY or p is None:
                await asyncio.sleep(0.6)
                continue
            grid = [[TREE] * MINI_COLS for _ in range(MINI_ROWS)]
            start_col = {"east": 1, "west": MINI_COLS - 2}.get(p["wind"], MINI_COLS // 2)
            grid[MINI_ROWS // 2][start_col] = FLAMMABLE
            paint_forest(self.mini_cells, grid, self.mini_cell)
            app.page.update()
            await asyncio.sleep(0.9)
            cigarette = next(r for r in p["results"] if r["key"] == "flammable")
            if cigarette["fire_chance"] > 0:  # as in the full simulation: no fire can start, none is lit
                grid[MINI_ROWS // 2][start_col] = FIRE
            while has_fire(grid) and app.screen == TODAY:
                paint_forest(self.mini_cells, grid, self.mini_cell)
                app.page.update()
                await asyncio.sleep(MINI_STEP)
                spread(grid, p["wind"], p["danger"], p["wind_strength"])
            paint_forest(self.mini_cells, grid, self.mini_cell)
            app.page.update()
            await asyncio.sleep(MINI_PAUSE)

    # --- drawing -------------------------------------------------------------------------------
    def render(self):
        self.render_verdict()
        self.render_weather()
        self.render_fires()

    def render_verdict(self):
        app, t = self.app, self.app.t
        ready = app.prediction_status == "ready" and app.prediction
        failed = app.weather_status == "error" and not app.weather
        self.scale.visible = self.actions_button.visible = self.live.visible = bool(ready)
        if failed:
            self.verdict.bgcolor, self.verdict.border = PANEL, ft.Border.all(1, LINE)
            self.level.value, self.level.color, self.level.size = t("today.error_title"), MUTED, 34
            self.meaning.value = t("today.error")
        elif not ready:
            self.verdict.bgcolor, self.verdict.border = CARD, ft.Border.all(1, LINE)
            self.level.value, self.level.color, self.level.size = "…", FAINT, 48
            self.meaning.value = t("today.waiting") if app.prediction_status != "error" else t("risk.no_weather")
        else:
            level = app.prediction["fwi"].danger
            color, tint = DANGER_COLORS[level]
            self.verdict.bgcolor = tint
            self.verdict.border = ft.Border.all(1.5, ft.Colors.with_opacity(0.35, color))
            word = t(f"danger.{level}")
            self.level.value, self.level.color, self.level.size = word, color, level_size(word, app.lang)
            self.meaning.value = t(f"mean.{level}")
            if level != self.marker_level:
                self.marker_level = level
                app.page.run_task(self.slide_marker, level)
            stamp = app.weather["time"][-5:] if app.weather else ""
            self.live_text.value = t("today.updating") if app.weather_status == "loading" else t("today.live", time=stamp)
        self.render_doors()

    def render_doors(self):
        app, t = self.app, self.app.t
        if not app.prediction:
            self.forest_line.spans, self.forest_line.value = [], t("door.forest_wait")
            self.week_line.spans, self.week_line.value = [], t("sim.waiting")
            self.week_bars.controls = []
            return
        cigarette = next(r for r in app.prediction["result"]["results"] if r["key"] == "flammable")
        n = round(cigarette["avg_percent"])
        self.forest_line.value = ""
        self.forest_line.spans = rich(t("door.forest_text", n=n),
                                      bold_color=DANGER_COLORS[app.prediction["fwi"].danger][0])
        week = app.prediction["week"]
        bars = []
        for i, d in enumerate(week):
            level = d["fwi"].danger
            step = LEVELS.index(level)
            bar = ft.Container(height=10 + step * 7, border_radius=ft.BorderRadius.only(top_left=5, top_right=5),
                               bgcolor=DANGER_COLORS[level][0],
                               border=ft.Border.all(2, INK) if i == 0 else None,
                               tooltip=t(f"danger.{level}"))
            bars.append(ft.Column(
                [ft.Container(bar, padding=ft.Padding.symmetric(horizontal=3)),
                 text(day_name(app, d["date"], i), size=11.5, color=INK if i == 0 else MUTED,
                      weight=ft.FontWeight.W_700 if i == 0 else None, max_lines=1)],
                spacing=4, expand=True, alignment=ft.MainAxisAlignment.END,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ))
        self.week_bars.controls = bars
        self.week_line.value = ""
        self.week_line.spans = week_summary(app, week)

    def render_weather(self):
        app, t, w = self.app, self.app.t, self.app.weather
        self.heat_card.visible = self.weather_strip.visible = w is not None
        if w is None:
            return
        risk = heat_risk_checker(w["temperature_2m"], w["relative_humidity_2m"])
        color = RISK_COLORS[risk["level"]]
        self.heat_icon.color = color
        self.heat_feels.value = t("heat.feels", temp=f"{to_unit(risk['hi_c'], app.unit):.0f}°")
        self.heat_level.value, self.heat_level.color = t(f"risk.{risk['level']}"), color
        self.heat_advice.value = t(f"heat.advice.{risk['level']}")
        self.picture.content = image("weather/" + weather_icon_name(w), 44)
        self.temp.value = f"{to_unit(w['temperature_2m'], app.unit):.0f}°"
        self.strip_lines[0].value = t("strip.humidity", n=w["relative_humidity_2m"])
        self.strip_lines[1].value = t("strip.wind", speed=f"{w['wind_speed_10m']:.0f}",
                                      dir=app.compass(w["wind_direction_10m"]))
        self.strip_lines[2].value = t("strip.cloud", n=w["cloud_cover"])

    def render_fires(self):
        app, t, fires = self.app, self.app.t, self.app.fires
        groups = real_fires(fires["groups"])
        self.mini_map.render(list(fires["groups"].values()), app.place)
        self.fires_line.spans = []
        if fires["status"] in ("nasa_error", "lookup_error") and not groups:
            self.fires_line.value = t("door.fires_error")
        elif fires["status"] != "done" and not groups:
            self.fires_line.value = t("door.fires_loading")
        elif not groups:
            self.fires_line.value = t("door.fires_none", days=FIRE_DAYS)
        else:
            km = f"{nearest_km(app.place['lat'], app.place['lon'], groups):.0f}"
            key = "door.fires_one" if len(groups) == 1 else "door.fires_many"
            self.fires_line.value = ""
            self.fires_line.spans = rich(t(key, count=len(groups), days=FIRE_DAYS, km=km), bold_color=FIRE_COLORS["large"])


def actions_sheet(app: App) -> ft.BottomSheet:
    """What anyone can do at today's danger level, the number to call, and why it matters."""
    t = app.t
    level = app.prediction["fwi"].danger if app.prediction else "Moderate"
    color = DANGER_COLORS[level][0]
    rows = []
    for icon, key in ACTIONS[level]:
        rows.append(ft.Container(
            ft.Row([ft.Icon(ACTION_ICONS[icon], size=24, color=FOREST if icon == "check" else color),
                    ft.Container(left(t(key), size=16), expand=True)],
                   spacing=14, vertical_alignment=ft.CrossAxisAlignment.START),
            padding=ft.Padding.symmetric(vertical=12),
            border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        ))
    subtitle = left("", size=14, color=MUTED)
    subtitle.spans = rich(t("actions.level", level=t(f"danger.{level}")), bold_color=color)
    call = primary_button(t("actions.call"), None, color=CALL_RED, icon=ft.CupertinoIcons.PHONE_FILL)
    call.url = "tel:112"
    smoke = ft.Container(
        ft.Column([left(t("actions.smoke"), size=16, weight=ft.FontWeight.W_700),
                   left(t("actions.smoke_text"), size=14, color=MUTED), ft.Container(height=4), call],
                  spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        bgcolor=CARD, border=ft.Border.all(1, LINE), border_radius=14, padding=16,
    )
    heading = ft.Row(
        [ft.Container(display(t("actions.title"), size=28 if app.lang == "en" else 22, text_align=ft.TextAlign.LEFT),
                      expand=True),
         ft.IconButton(ft.CupertinoIcons.XMARK, icon_color=INK, tooltip=t("close"),
                       on_click=lambda e: app.page.pop_dialog())],
        vertical_alignment=ft.CrossAxisAlignment.START,
    )
    return ft.BottomSheet(
        bgcolor="#F4F7F3", show_drag_handle=True, scrollable=True,
        content=ft.Container(
            ft.Column([heading, subtitle, ft.Column(rows, spacing=0), ft.Container(height=6), smoke,
                       ft.Container(height=4), left(t("actions.mission"), size=14, color=BAND,
                                                    weight=ft.FontWeight.W_600)],
                      spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.only(left=20, right=12, bottom=28),
        ),
    )
