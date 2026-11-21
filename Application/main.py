import asyncio
import json
import math
import re
from datetime import datetime, timedelta, timezone
from datetime import time as clock
from pathlib import Path

import flet as ft
import flet.canvas as cv
import flet_map as fm

try:  # morning notifications; the app works without them (e.g. an older install)
    import flet_notifications as ftn
except ImportError:
    ftn = None

from core.fire_sim import (
    ASH,
    FIRE,
    FLAMMABLE,
    GLASS,
    OBJECTS_PER_FOREST,
    PREDICTION_RUNS,
    SCENARIOS,
    TREE,
    count_trees,
    has_fire,
    make_forest,
    predict_spread,
    spread,
    start_fire,
)
from core import fwi
from core.heat import fetch_current_weather, fetch_fire_weather, heat_risk_checker, search_places
from core.alerts import SHIFT_C, daily_shifts, hourly_series
from core.fire_marks import COLORS as FIRE_COLORS
from core.fire_marks import fire_mark
from core.morning import MORNING_HOUR, morning_advice
from core.nasa_firms import DAYS as FIRE_DAYS
from core.nasa_firms import (
    MIN_DAYS_SEEN,
    days_seen,
    fetch_fires,
    fetch_history,
    iter_fires_in_georgia,
    look_up_address,
    nearby_site,
    place_name,
)
from core.orbits import fetch_tles, position, saved_tles, track
from core.world_fires import WORLD_DAYS, big_world_fires
import Testing
from translations import (
    CITY_NAMES,
    COMPASS,
    LANGUAGES,
    MONTHS,
    REGION_NAMES,
    WEEKDAYS,
    translate,
)

APP_DIR = Path(__file__).parent
IMAGES = APP_DIR / "assets"
APP_ICON = IMAGES / "brand" / "icon.ico"

WINDOW_WIDTH = 390
WINDOW_HEIGHT = 844
PAGE_PADDING = 20

GRID_SIZE = 10
STEP_SECONDS = 0.25  # pause between fire spread steps in the Predict fire animation
SAMPLE_CELL = 26  # px per cell in the prediction forest
WEATHER_REFRESH_SECONDS = 15 * 60  # Open-Meteo updates current weather every 15 minutes
NOTIFY_ICON = "ic_stat_heat_seeker"  # android_res/drawable-*/: the app icon as a white silhouette
MORNING_DAYS = 7  # morning messages written ahead: one per forecast day
MORNING_ID = 8000  # notification ids MORNING_ID .. MORNING_ID + 6
ALERT_ID = 8100  # temperature change alerts: ALERT_ID .. ALERT_ID + 4
ALERT_SLOTS = 5
CASE_OBJECTS = {key: obj for key, _, obj in SCENARIOS}

# Design: "fire lookout". A deep forest-green band like a ranger station's sign, a pale sage
# page, and white signboards with a thin border instead of floating shadows.
BAND = "#1F4D3A"  # lookout green: header band, active tab, loading screen
CANVAS = "#EDF1EC"  # pale sage page
CARD = "#FFFFFF"  # signboards
PANEL = "#E3EAE2"  # soft sage fill: stats strip, waiting states
LINE = "#D3DDD2"  # signboard borders, dividers
FOREST = "#2B6A4C"  # pine: buttons, links, safe status
MINT = "#DCEBDF"  # soft green: safe backgrounds, selected cards
INK = "#18211C"  # text primary
MUTED = "#4A5650"  # text secondary (dark enough to read outdoors)
FAINT = "#6A756F"  # text tertiary
FLAME = "#DC2626"  # danger / warning, fires
FLAME_TINT = "#FEE2E2"
BURNED = "#57534E"  # charred tree in the forest grids
BURNING = "#F97316"  # flames in the forest grids
# Living trees vary a little in shade so a calm, all-green forest doesn't look flat
TREE_SHADES = ["#1A7F4B", "#15803D", "#22915A", "#166534"]

# Inter for Latin letters and digits, Noto Sans Georgian for Georgian letters, both bundled
# in assets/fonts (OFL) in four real weights. Flet registers one file per family name, so each
# weight is its own family. Bundling the Georgian font matters on phones: Android's built-in
# Georgian font draws thinner, so Georgian headers looked lighter there than on the PC.
FONT = "Inter"
GEORGIAN = "Noto Georgian"
FONT_FILES = {
    "Inter": "/fonts/Inter-Regular.ttf",
    "Inter Medium": "/fonts/Inter-Medium.ttf",
    "Inter SemiBold": "/fonts/Inter-SemiBold.ttf",
    "Inter Bold": "/fonts/Inter-Bold.ttf",
    "Noto Georgian": "/fonts/NotoSansGeorgian-Regular.ttf",
    "Noto Georgian Medium": "/fonts/NotoSansGeorgian-Medium.ttf",
    "Noto Georgian SemiBold": "/fonts/NotoSansGeorgian-SemiBold.ttf",
    "Noto Georgian Bold": "/fonts/NotoSansGeorgian-Bold.ttf",
    # Condensed sign lettering for what is read at a glance: danger level, temperature, titles
    "Barlow Condensed Medium": "/fonts/BarlowCondensed-Medium.ttf",
    "Barlow Condensed SemiBold": "/fonts/BarlowCondensed-SemiBold.ttf",
    "Barlow Condensed Bold": "/fonts/BarlowCondensed-Bold.ttf",
}
DISPLAY = "Barlow Condensed"
_WEIGHT_SUFFIX = {ft.FontWeight.W_500: " Medium", ft.FontWeight.W_600: " SemiBold", ft.FontWeight.W_700: " Bold"}


def font_for(weight) -> str:
    return FONT + _WEIGHT_SUFFIX.get(weight, "")


def georgian_for(weight) -> list[str]:
    """Fallback family for Georgian letters, in the same weight as the Latin text around them."""
    return [GEORGIAN + _WEIGHT_SUFFIX.get(weight, "")]

# Heat risk bands, coolest to hottest: (level, text colour, upper bound of heat index in °F)
RISK_BANDS = [  # the same green -> yellow -> orange -> red as the fire danger
    ("Safe", "#1E7A46", 80),
    ("Caution", "#A87C00", 90),
    ("Extreme Caution", "#D9630B", 103),
    ("Danger", "#C62828", 125),
    ("Extreme Danger", "#8E1414", 140),
]
RISK_COLORS = {level: color for level, color, _ in RISK_BANDS}
# Heat-risk pill background for each band
HEAT_TINTS = {"Safe": "#E3F3E8", "Caution": "#FDF3C4", "Extreme Caution": "#FFE8D2", "Danger": "#FDE0DE",
              "Extreme Danger": "#F9D0CD"}

# Fire danger classes of EFFIS (from the Fire Weather Index): (text colour, card tint), as a
# traffic light anyone reads at a glance: green = safe, yellow = caution, red = danger, with the
# red getting darker as the danger grows. "Low/Moderate/High/Extreme" also colour the forest cases.
# Text colour and soft background per danger class. Green calms, amber asks for care,
# orange and red warn: the same order as a traffic light, so it reads without words.
DANGER_COLORS = {  # one scale everywhere: green = low, yellow = moderate, orange = high, red = extreme
    "Very low": ("#1E7A46", "#E3F3E8"),
    "Low": ("#2F8A3E", "#E5F3E2"),
    "Moderate": ("#A87C00", "#FDF3C4"),
    "High": ("#D9630B", "#FFE8D2"),
    "Very high": ("#C62828", "#FDE0DE"),
    "Extreme": ("#8E1414", "#F9D0CD"),
}

# Prediction case icons, and a light tint for each case's card when it isn't selected
SAFE_LEVELS = {"Very low", "Low"}
CASE_ICONS = {"natural": "forest/sun_icon.png", "glass": "forest/broken_glass_icon.png", "flammable": "forest/cigarette_icon.png"}
CASE_TINTS = {"natural": "#FFFBEB", "glass": "#EFF6FF", "flammable": "#FFF7ED"}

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

HOME, FIRE_SPREAD, FIRES_HAPPENING = 0, 1, 2
SIDE_COLUMN = 88  # Home weather card: width of the temperature and picture columns either side of the gauge
NAV_HEIGHT = 66  # the floating glass tab bar
NAV_GAP = 10  # space under it (above the phone's own navigation bar)
NAV_SPACE = NAV_HEIGHT + NAV_GAP  # how much of each screen's bottom the bar covers


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------


def text(value="", size=14, color=INK, weight=None, text_align=ft.TextAlign.CENTER, **kwargs) -> ft.Text:
    return ft.Text(
        value, size=size, color=color, weight=weight, font_family=font_for(weight),
        font_family_fallback=georgian_for(weight), text_align=text_align, **kwargs,
    )


def display(value="", size=28, color=INK, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.CENTER, **kwargs) -> ft.Text:
    """Condensed sign lettering (Barlow Condensed). Georgian letters use bold Noto Sans Georgian."""
    return ft.Text(
        value, size=size, color=color, weight=weight, font_family=DISPLAY + _WEIGHT_SUFFIX.get(weight, " Bold"),
        font_family_fallback=georgian_for(weight), text_align=text_align, **kwargs,
    )


def rich(template_text: str, bold_color: str | None = None, bold_weight=ft.FontWeight.W_700) -> list[ft.TextSpan]:
    """Turn 'plain **bold** plain' into spans; bold parts can take a colour and weight."""
    spans = []
    for i, part in enumerate(re.split(r"\*\*", template_text)):
        if part:
            bold = i % 2 == 1
            spans.append(
                ft.TextSpan(
                    part,
                    ft.TextStyle(
                        weight=bold_weight if bold else None,
                        font_family=font_for(bold_weight) if bold else None,
                        font_family_fallback=georgian_for(bold_weight) if bold else None,
                        color=bold_color if bold else None,
                    ),
                )
            )
    return spans


def title(value: str, lang: str = "en") -> ft.Text:
    # Georgian words are longer and its letters wider, so screen titles step down a size
    return display(value, size=36 if lang == "en" else 26)


def section_title(value: str) -> ft.Text:
    return display(value, size=24, weight=ft.FontWeight.W_600)


def section_header(icon: ft.IconData, label: str, color: str, tint: str) -> ft.Row:
    heading = section_title(label)
    if len(label) > 24 or not label.isascii():  # long and Georgian headings step down to stay short
        heading.size = 20
    heading.text_align = ft.TextAlign.LEFT
    heading.expand = True
    return ft.Row([icon_badge(ft.Icon(icon, color=color, size=20), tint, size=38), heading], spacing=12)


def intro(value: str) -> ft.Text:
    """The line under a screen title that tells a new user what the screen is for."""
    return text(value, size=16, color=MUTED)


def image(name: str, width: float, height: float | None = None) -> ft.Image:
    # Served from the assets folder, so it also works in the Android app and in a browser
    return ft.Image(src=f"/{name}", width=width, height=height or width, fit=ft.BoxFit.CONTAIN)


def card(content: ft.Control, **kwargs) -> ft.Container:
    """White signboard: a thin sage border and square-ish corners, no floating shadow."""
    kwargs.setdefault("padding", 18)
    kwargs.setdefault("bgcolor", CARD)
    kwargs.setdefault("border", ft.Border.all(1, LINE))
    return ft.Container(content=content, border_radius=14, **kwargs)


def pill(label: ft.Text, color: str, tint: str, icon: ft.IconData | None = None) -> ft.Container:
    """A rounded status label, e.g. the heat risk under the temperature."""
    label.color = color
    parts = [ft.Icon(icon, color=color, size=15)] if icon else []
    return ft.Container(
        ft.Row([*parts, label], spacing=6, tight=True),
        bgcolor=tint,
        border_radius=999,
        padding=ft.Padding.symmetric(horizontal=14, vertical=7),
    )


def icon_badge(icon: ft.Control, tint: str = MINT, size: int = 44) -> ft.Container:
    """An icon on a soft circular background."""
    return ft.Container(icon, width=size, height=size, border_radius=size / 2, bgcolor=tint, alignment=ft.Alignment.CENTER)


def primary_button(label: str, on_click, color: str = FOREST, icon: ft.IconData | None = None) -> ft.FilledButton:
    return ft.FilledButton(
        label,
        icon=icon,
        on_click=on_click,
        height=52,
        style=ft.ButtonStyle(
            icon_color=CARD,
            bgcolor={ft.ControlState.DISABLED: LINE, ft.ControlState.DEFAULT: color},
            color={ft.ControlState.DISABLED: MUTED, ft.ControlState.DEFAULT: CARD},
            overlay_color=ft.Colors.with_opacity(0.12, CARD),
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.Padding.symmetric(horizontal=24),
            text_style=ft.TextStyle(font_family=font_for(ft.FontWeight.W_600), font_family_fallback=georgian_for(ft.FontWeight.W_600),
                size=16, weight=ft.FontWeight.W_600,
            ),
        ),
    )


def input_field(label: str, value: str = "", suffix: str | None = None, width: float | None = None, **kwargs) -> ft.TextField:
    return ft.TextField(
        label=label,
        value=value,
        suffix=suffix,
        width=width,
        dense=True,
        bgcolor=CARD,
        filled=True,
        border={
            ft.ControlState.FOCUSED: ft.OutlineInputBorder(side=ft.BorderSide(1.5, FOREST), border_radius=12),
            ft.ControlState.DEFAULT: ft.OutlineInputBorder(side=ft.BorderSide(1, LINE), border_radius=12),
        },
        text_style=ft.TextStyle(font_family=FONT, font_family_fallback=[GEORGIAN], size=16, color=INK),
        label_style=ft.TextStyle(font_family=FONT, font_family_fallback=[GEORGIAN], color=MUTED),
        **kwargs,
    )


def choice(options: list[tuple[str, str]], selected: str, on_change, width: float | None = None) -> ft.SegmentedButton:
    """Two-or-more option switch, used for settings and the wind direction."""
    return ft.SegmentedButton(
        width=width,
        selected=[selected],
        show_selected_icon=False,
        segments=[ft.Segment(value=value, label=label) for value, label in options],
        on_change=on_change,
        style=ft.ButtonStyle(
            bgcolor={ft.ControlState.SELECTED: FOREST, ft.ControlState.DEFAULT: CARD},
            color={ft.ControlState.SELECTED: CARD, ft.ControlState.DEFAULT: INK},
            side=ft.BorderSide(1, LINE),
            shape=ft.RoundedRectangleBorder(radius=12),
            padding=ft.Padding.symmetric(horizontal=0),
            visual_density=ft.VisualDensity.COMPACT,
            text_style=ft.TextStyle(font_family=font_for(ft.FontWeight.W_600), font_family_fallback=georgian_for(ft.FontWeight.W_600),
                size=14, weight=ft.FontWeight.W_600,
            ),
        ),
    )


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


def to_unit(celsius: float, unit: str) -> float:
    return celsius * 9 / 5 + 32 if unit == "F" else celsius


# --- Forest grids drawn with icons ------------------------------------------


def forest_symbol(symbol: str, size: int, shade: int = 0) -> ft.Control | None:
    if symbol == TREE:
        return ft.Icon(ft.Icons.PARK, color=TREE_SHADES[shade % len(TREE_SHADES)], size=size * 0.82)
    if symbol == FIRE:
        return ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, color=BURNING, size=size * 0.86)
    if symbol == ASH:
        return ft.Icon(ft.Icons.PARK, color=BURNED, size=size * 0.82)  # charred tree
    if symbol == GLASS:
        return image(CASE_ICONS["glass"], size * 0.8, size * 0.8)
    if symbol == FLAMMABLE:  # a dropped cigarette butt
        return image(CASE_ICONS["flammable"], size * 0.98, size * 0.98)
    return None


def forest_grid(rows: int, cols: int, size: int) -> tuple[ft.Control, list[list[ft.Container]]]:
    """Fixed-size cells so nothing shifts when a cell changes. Fill with `paint_forest`."""
    cells = [
        [ft.Container(width=size, height=size, alignment=ft.Alignment.CENTER) for _ in range(cols)]
        for _ in range(rows)
    ]
    control = ft.Column([ft.Row(r, spacing=0, tight=True) for r in cells], spacing=0, tight=True)
    return control, cells


def paint_forest(cells: list[list[ft.Container]], grid: list[list[str]], size: int):
    for r, (row_cells, row) in enumerate(zip(cells, grid)):
        for c, (cell, symbol) in enumerate(zip(row_cells, row)):
            if cell.data != symbol:  # only rebuild cells that changed
                cell.data = symbol
                cell.content = forest_symbol(symbol, size, shade=(r * 7 + c * 3 + r * c) % 5)


# ---------------------------------------------------------------------------
# App state: data lives here, screens draw themselves from it
# ---------------------------------------------------------------------------


async def with_retry(fetch, *args, attempts: int = 2, wait: float = 1.5):
    """Run a blocking download in a worker thread, trying again once if it fails
    (a dropped connection or a busy server usually works a moment later)."""
    for attempt in range(attempts):
        try:
            return await asyncio.to_thread(fetch, *args)
        except Exception:
            if attempt == attempts - 1:
                raise
            await asyncio.sleep(wait)


def fire_weather_index(series: list[dict]) -> list[dict]:
    """Run the Canadian Fire Weather Index over the daily noon weather, oldest day first.

    Each day keeps its weather and gains an "fwi" entry (fwi.FWIResult). The past days only
    serve to bring the slow moisture codes (DMC, DC) up to date; the app shows today and the
    forecast days.
    """
    results = fwi.run([fwi.DayWeather(d["month"], d["temp"], d["rh"], d["wind"], d["rain"]) for d in series])
    return [{**day, "fwi": result} for day, result in zip(series, results)]


LOADER_BG = "#1F4D3A"  # lookout green, like the header band and the phone's splash screen


class LoadingScreen:
    """The one loading screen inside the app: artwork, name, a progress bar that fills as each
    startup step finishes, and a small grey line saying what is happening. It sits on the same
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
        self.bar = ft.ProgressBar(
            value=0.0, width=220, bar_height=6, border_radius=3, color=CARD,
            bgcolor=ft.Colors.with_opacity(0.22, CARD),
        )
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
            value = self.bar.value or 0.0
            if value < self.target:
                value += max((self.target - value) * 0.18, 0.004)
            elif value < min(self.target + 0.08, 0.97):
                value += 0.0015  # waiting on the network: keep moving, but never reach the end
            self.bar.value = min(value, 1.0)
            if tick % 14 == 0:
                self.art.scale = 1.05 if self.art.scale == 1.0 else 1.0
            tick += 1
            self.app.page.update()
            await asyncio.sleep(0.08)

    async def finish(self):
        self.step(1.0, "loading.step.almost")
        elapsed = asyncio.get_event_loop().time() - self.shown_at
        if elapsed < self.MIN_SECONDS:
            await asyncio.sleep(self.MIN_SECONDS - elapsed)
        for _ in range(12):  # let the bar reach the end before fading
            if (self.bar.value or 0) >= 0.99:
                break
            await asyncio.sleep(0.08)
        self.done = True
        self.bar.value = 1.0
        self.control.opacity = 0
        self.app.page.update()
        await asyncio.sleep(0.5)
        if self.control in self.app.page.overlay:
            self.app.page.overlay.remove(self.control)
        self.app.page.update()


class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.lang = "en"
        self.unit = "C"
        name, lat, lon, _ = GEORGIAN_CITIES[0]
        # Built-in cities are stored by English key so their name can be translated;
        # searched places keep the name they were found under.
        self.place = {"key": name, "name": None, "lat": lat, "lon": lon}
        self.screen = HOME

        self.weather: dict | None = None
        # Fire Weather Index per day: past days (for the moisture codes) + today + 6 forecast days
        self.fire_days: list[dict] | None = None
        self.weather_status = "loading"  # loading | ready | error
        self.prediction: dict | None = None
        self.prediction_status = "waiting"  # waiting | running | ready | error
        self.selected_case = "natural"
        self.fire_run: dict | None = None  # last Predict fire result: case, grid, burned, total, wind
        self.animating = False
        self.fires = {"status": "loading", "total": 0, "groups": {}}
        # fires status: loading | checking | done | nasa_error | lookup_error

        self._predicting = False
        self._queued = False
        self._loading_fires = False
        self.views: "Views | None" = None
        self.prefs = ft.SharedPreferences()  # remembers language and unit between launches
        self.loader: "LoadingScreen | None" = None  # shown until the first weather arrives
        self.content_width = WINDOW_WIDTH - 2 * PAGE_PADDING  # set from the phone's width in build()
        # Morning message at 8:00: "on", "off", or None while the user hasn't been asked yet
        self.morning: str | None = None
        self.alerts: str | None = None  # temperature change alerts: "on", "off" or None (not asked)
        self.notify_allowed = False  # the phone has allowed notifications: don't ask again
        self.notifications = None  # the notifications service, on phones only
        # When the two notifications arrive (the user picks them in the survey or Settings)
        self.morning_at = clock(MORNING_HOUR, 0)
        self.alert_shift = SHIFT_C  # degrees (C) of change, compared with the day before, that trigger an alert
        self.onboarded = False  # the first-launch survey has been answered
        self.peeked: set[int] = set()  # screens that already did their "there's more below" nudge
        # Big fires around the world (for the zoomed-out globe) and the fire-spotting satellites
        self.world = {"status": "idle", "groups": []}  # status: idle | loading | done | error
        self.world_places: dict = {}  # place names looked up for tapped world fires
        try:
            self.satellites = saved_tles()  # replaced by today's orbits once they arrive
        except Exception:
            self.satellites = []
        self.asked_in_survey = False  # permission was just asked at the end of the survey

    # --- Saved settings ---------------------------------------------------------
    async def load_settings(self):
        try:
            # A storage read that never answers must not keep the app from starting
            lang = await asyncio.wait_for(self.prefs.get("lang"), 3)
            unit = await asyncio.wait_for(self.prefs.get("unit"), 3)
            morning = await asyncio.wait_for(self.prefs.get("morning"), 3)
            alerts = await asyncio.wait_for(self.prefs.get("alerts"), 3)
            allowed = await asyncio.wait_for(self.prefs.get("notify_allowed"), 3)
            morning_time = await asyncio.wait_for(self.prefs.get("morning_time"), 3)
            alert_shift = await asyncio.wait_for(self.prefs.get("alert_shift"), 3)
            onboarded = await asyncio.wait_for(self.prefs.get("onboarded"), 3)
        except Exception:
            self.onboarded = True  # nothing could be saved either: don't show the survey every time
            return  # storage unavailable or too slow: keep the defaults
        self.onboarded = onboarded == "yes"
        self.morning_at = parse_clock(morning_time, self.morning_at)
        self.alert_shift = parse_shift(alert_shift, self.alert_shift)
        if morning in ("on", "off"):
            self.morning = morning
        if alerts in ("on", "off"):
            self.alerts = alerts
        self.notify_allowed = allowed == "yes"
        if lang in LANGUAGES:
            self.lang = lang
        if unit in ("C", "F"):
            self.unit = unit

    async def save_setting(self, key: str, value: str):
        try:
            await self.prefs.set(key, value)
        except Exception:
            pass  # not being able to save a preference shouldn't break the app

    async def run_survey(self):
        """First launch: the two-step survey, before anything else is shown."""
        finished = asyncio.Event()
        survey = Survey(self, finished)
        # On the page itself, not the overlay: the time picker dialog must open on top of it
        self.page.controls.clear()
        self.page.add(survey.control)
        survey.shown = True
        await finished.wait()
        self.page.controls.clear()
        self.page.update()

    async def set_notify_time(self, kind: str, at: clock):
        """A new time for the morning message."""
        self.morning_at = at
        await self.save_setting("morning_time", clock_text(at))
        await self.schedule_notifications()

    async def set_alert_shift(self, degrees: float):
        """How many degrees warmer or colder than the day before trigger a temperature alert."""
        self.alert_shift = degrees
        await self.save_setting("alert_shift", f"{degrees:g}")
        await self.schedule_notifications()

    # --- Language helpers ----------------------------------------------------
    def t(self, key: str, **fields) -> str:
        return translate(self.lang, key, **fields)

    def city_name(self, key: str | None = None) -> str:
        key = key or self.place["key"]
        if key is None:
            return self.place["name"]
        return CITY_NAMES[key] if self.lang == "ka" else key

    def region_name(self, region: str) -> str:
        return REGION_NAMES.get(region, region) if self.lang == "ka" else region

    def compass(self, deg: float) -> str:
        return COMPASS[self.lang][round(deg / 45) % 8]

    def when(self, moment: datetime) -> str:
        today = datetime.now(GEORGIA_TZ).date()
        if moment.date() == today:
            day = self.t("when.today")
        elif moment.date() == today - timedelta(days=1):
            day = self.t("when.yesterday")
        else:
            day = f"{moment.day} {MONTHS[self.lang][moment.month - 1]}"
        return f"{day}, {moment:%H:%M}"

    # --- Building the interface -----------------------------------------------
    def fit_to_screen(self):
        """Work out the sizes that depend on the phone's width (narrow phones are 320-360 wide)."""
        global SAMPLE_CELL
        width = self.page.width or WINDOW_WIDTH
        if self.page.web or (self.page.platform and self.page.platform.is_desktop()):
            # The PC window is phone-sized, minus its borders; its reported width settles a moment later
            width = min(width, WINDOW_WIDTH - 16)
        width = min(width, 480)
        self.content_width = width - 2 * PAGE_PADDING
        fit_map(self.content_width - 26)
        # The forest window: 10 cells plus the window's own margins and padding
        SAMPLE_CELL = max(18, min(26, int((width - 24 - 32 - 22) / GRID_SIZE)))

    def build(self):
        """(Re)create every screen in the current language and draw the saved data."""
        self.fit_to_screen()
        self.views = Views(self)
        self.page.controls.clear()
        self.page.add(self.views.root)
        self.views.show_screen(self.screen)
        self.views.render_all()
        self.page.update()

    def go_to(self, index: int):
        self.screen = index
        self.views.show_screen(index)
        self.page.update()

    # --- Settings -----------------------------------------------------------
    def set_language(self, lang: str):
        if lang == self.lang:
            return
        self.lang = lang
        self.page.run_task(self.save_setting, "lang", lang)
        self.page.pop_dialog()
        self.build()
        self.page.run_task(self.schedule_notifications)  # notifications follow the app's language
        self.page.show_dialog(settings_sheet(self))  # reopen so the switch is visible in the new language

    def set_unit(self, unit: str):
        self.unit = unit
        self.page.run_task(self.save_setting, "unit", unit)
        self.page.run_task(self.schedule_notifications)
        self.views.weather.render()
        self.views.prediction.render()
        self.page.update()

    # --- Location -------------------------------------------------------------
    def pick_place(self, key: str | None, name: str | None, lat: float, lon: float):
        self.place = {"key": key, "name": name, "lat": lat, "lon": lon}
        self.fire_run = None
        self.go_to(HOME)
        self.page.run_task(self.refresh_weather)

    # --- Data -------------------------------------------------------------------
    async def refresh_weather(self):
        self.weather_status = "loading"
        self.prediction_status = "running" if self.weather else "waiting"
        self.views.render_all()
        self.loading_step(0.4, "loading.step.apis")
        self.page.update()
        if Testing.TESTING:
            w, series = Testing.test_weather(), Testing.test_fire_weather()
        else:
            # Both downloads at once; each is retried, and one failing doesn't sink the other
            lat, lon = self.place["lat"], self.place["lon"]
            w, series = await asyncio.gather(
                with_retry(fetch_current_weather, lat, lon),
                with_retry(fetch_fire_weather, lat, lon),
                return_exceptions=True,
            )
        if isinstance(w, Exception):
            self.weather_status = "error"
            self.prediction_status = "error"
            self.views.render_all()
            self.page.update()
            self._hide_loader()
            return
        self.weather, self.weather_status = w, "ready"
        self.views.weather.render()
        self.loading_step(0.65, "loading.step.weather")
        self.page.update()
        if isinstance(series, Exception):  # live weather is shown, only the fire danger is missing
            self.fire_days, self.prediction = None, None
            self.prediction_status = "error"
            self.views.prediction.render()
            self.views.sign.render()
            self.views.shortcuts.render()
            self.page.update()
            self._hide_loader()
            return
        self.loading_step(0.82, "loading.step.danger")
        self.fire_days = fire_weather_index(series)
        await self.run_prediction()
        self._hide_loader()

    def show_loader(self):
        self.loader = LoadingScreen(self)
        self.page.overlay.append(self.loader.control)
        self.page.update()
        self.page.run_task(self.loader.pulse)

    def loading_step(self, value: float, key: str):
        if self.loader:
            self.loader.step(value, key)

    def _hide_loader(self):
        if self.loader:
            loader, self.loader = self.loader, None
            self.page.run_task(loader.finish)
            self.peek(self.screen, delay=0.9)  # once the loading screen has faded

    def peek(self, index: int, delay: float = 0.0):
        """The first time each screen is shown (per start), nudge it to show there is more below."""
        if index in self.peeked or not self.views:
            return
        self.peeked.add(index)
        hint = self.views.hints[index]

        async def run():
            await asyncio.sleep(delay)
            await hint.peek()
        self.page.run_task(run)

    async def bob_forever(self):
        """Move the arrow of a visible "More below" pill gently down and up."""
        down = True
        while True:
            await asyncio.sleep(0.7)
            if not self.views:
                continue
            hint = self.views.hints[self.screen]
            if hint.control.visible:
                hint.bob(down)
                down = not down
                try:
                    hint.arrow.update()
                except Exception:
                    pass

    async def refresh_forever(self):
        """Fetch the live weather again every 15 minutes; the prediction follows it."""
        while True:
            await asyncio.sleep(WEATHER_REFRESH_SECONDS)
            if not self.animating:
                await self.refresh_weather()

    async def run_prediction(self):
        if self._predicting:
            self._queued = True
            return
        self._predicting = True
        self.prediction_status = "running"
        self.views.prediction.render()
        self.views.sign.render()
        self.views.shortcuts.render()
        self.page.update()
        w = self.weather
        week = [d for d in self.fire_days if d["forecast"]]  # today first
        today = week[0]["fwi"]
        p = await asyncio.to_thread(
            predict_spread,
            today.fwi,
            w["wind_direction_10m"], w["wind_speed_10m"],
            w["is_day"], w["cloud_cover"],
        )
        self.prediction = {"weather": w, "result": p, "fwi": today, "week": week}
        self.prediction_status = "ready"
        self._predicting = False
        self.page.run_task(self.schedule_notifications)  # new forecast: new messages and alerts
        self.views.prediction.render()
        self.views.sign.render()
        self.views.shortcuts.render()
        self.page.update()
        if self._queued:
            self._queued = False
            await self.run_prediction()

    # --- Morning message --------------------------------------------------------------
    def can_notify(self) -> bool:
        """Scheduled notifications need the phone app (not the PC window or a browser)."""
        phones = (ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV, ft.PagePlatform.IOS)
        return self.notifications is not None and not self.page.web and self.page.platform in phones

    async def ask_on_start(self):
        """Ask the phone for notification permission once the app has started. Asked at every
        start until it's allowed; once allowed, never again. Allowing turns on the 8:00 message
        and the temperature alerts (unless they were switched off in Settings)."""
        if not self.can_notify() or self.notify_allowed or self.asked_in_survey:
            return
        for _ in range(60):  # wait for the loading screen to go, so the question isn't hidden
            if self.loader is None:
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(0.8)
        try:
            allowed = await self.notifications.request_permissions()
        except Exception:
            return
        if not allowed:
            return  # asked again at the next start
        self.notify_allowed = True
        await self.save_setting("notify_allowed", "yes")
        if self.morning is None:
            self.morning = "on"
            await self.save_setting("morning", "on")
        if self.alerts is None:
            self.alerts = "on"
            await self.save_setting("alerts", "on")
        await self.schedule_notifications()

    async def ask_permission(self) -> bool:
        try:
            allowed = await self.notifications.request_permissions()
        except Exception:
            allowed = False
        if not allowed:
            self.page.show_dialog(ft.SnackBar(text(self.t("morning.denied"), color=CARD), bgcolor=INK))
        else:
            self.notify_allowed = True
            await self.save_setting("notify_allowed", "yes")
        return allowed

    async def set_notifications(self, morning: bool | None = None, alerts: bool | None = None):
        """Turn the 8:00 message and/or the temperature alerts on or off. Turning one on asks the
        phone for permission first; if that's refused, it stays off."""
        turning_on = bool(morning) or bool(alerts)
        allowed = await self.ask_permission() if turning_on else True
        if morning is not None:
            self.morning = "on" if morning and allowed else "off"
            await self.save_setting("morning", self.morning)
            if self.morning == "off":
                await self.cancel_ids(MORNING_ID, MORNING_DAYS)
        if alerts is not None:
            self.alerts = "on" if alerts and allowed else "off"
            await self.save_setting("alerts", self.alerts)
            if self.alerts == "off":
                await self.cancel_ids(ALERT_ID, ALERT_SLOTS)
        self.page.update()
        await self.schedule_notifications()

    async def schedule_notifications(self):
        await self.schedule_mornings()
        await self.schedule_alerts()

    async def cancel_ids(self, first: int, count: int):
        for i in range(count):
            try:
                await self.notifications.cancel(first + i)
            except Exception:
                pass

    def channel(self, kind: str):
        """Android notification channel in the app's language. Its name is fixed when Android first
        sees it, so each language has its own channel and the other language's one is removed."""
        t = self.t
        return ftn.NotificationChannel(
            id=f"{kind}_{self.lang}", name=t(f"{kind}.setting"), description=t(f"{kind}.setting_detail"),
        )

    async def drop_other_channels(self):
        for kind in ("morning", "alert"):
            for lang in LANGUAGES:
                if lang != self.lang:
                    try:
                        await self.notifications.delete_channel(f"{kind}_{lang}")
                    except Exception:
                        pass

    async def post(self, id: int, when: datetime, title: str, body: str, kind: str, picture: str) -> bool:
        """Hand one notification to the phone; False if notifications are unavailable.

        On the left Android shows the app's sun-and-cloud as a white silhouette (NOTIFY_ICON);
        on the right the weather picture for that day (`picture`, e.g. "weather_rain.png").
        Both are Android resources bundled from android_res/ by the build.
        """
        try:
            await self.notifications.schedule(
                id,
                when=when,  # no time zone: that time on the phone's own clock
                title=title,
                body=body,
                options=ftn.NotificationOptions(
                    android=ftn.AndroidOptions(
                        channel=self.channel(kind),
                        style=ftn.AndroidBigTextStyle(text=body),  # the whole text, not cut off
                        color=BAND,
                        large_icon=ftn.AndroidDrawableBitmap(name="notify_" + picture.removesuffix(".png")),
                    ),
                ),
            )
            return True
        except Exception:
            return False

    def morning_text(self, day: dict) -> tuple[str, str]:
        """Title and text of one morning's message."""
        t = self.t
        hour = self.morning_at.hour
        temp = hour_value(day.get("hours"), hour)
        if temp is None:
            temp = day.get("morning_temp")
        if temp is None:
            temp = day["temp"]
        wind = hour_value(day.get("wind_hours"), hour)
        if wind is None:
            wind = day.get("morning_wind")
        if wind is None:
            wind = day["wind"]
        advice = morning_advice({**day, "morning_temp": temp, "danger": day["fwi"].danger})
        body = t(
            "morning.body",
            temp=f"{to_unit(temp, self.unit):.0f}°{self.unit}",
            wind=f"{wind:.0f}",
            advice=t(f"morning.advice.{advice}"),
        )
        return t("morning.title", city=self.city_name()), body

    async def schedule_mornings(self):
        """Write the next mornings' messages from the latest forecast and hand them to the phone.

        The phone delivers them at the chosen time (8:00 unless changed) even when the app is
        closed. The text can't be worked out then (no Python runs), so it is written from the
        forecast for that hour, and rewritten whenever the forecast, place, language, unit or
        time changes.
        """
        if not self.can_notify() or self.morning != "on" or not self.fire_days or not self.weather:
            return
        await self.cancel_ids(MORNING_ID, MORNING_DAYS)
        await self.drop_other_channels()
        local_now = datetime.strptime(self.weather["time"], "%Y-%m-%dT%H:%M")  # the place's local time
        days = [d for d in self.fire_days if d["forecast"]][:MORNING_DAYS]
        for i, day in enumerate(days):
            when = datetime.combine(datetime.strptime(day["date"], "%Y-%m-%d").date(), self.morning_at)
            if when <= local_now:
                continue  # today's time has passed
            title, body = self.morning_text(day)
            if not await self.post(MORNING_ID + i, when, title, body, "morning", day_icon_name(day)):
                return  # notifications blocked or unavailable: the rest of the app carries on

    def alert_text(self, shift: dict) -> tuple[str, str]:
        """Title and text of one temperature warning, in the app's language and unit."""
        t = self.t
        up = shift["change"] > 0
        change = abs(shift["change"]) * (1.8 if self.unit == "F" else 1)
        body = t(
            "alert.body_up" if up else "alert.body_down",
            temp=f"{to_unit(shift['temp'], self.unit):.0f}°{self.unit}",
            change=f"{change:.0f}",
        )
        return t("alert.title_up" if up else "alert.title_down", city=self.city_name()), body

    async def schedule_alerts(self):
        """Warn when it will be much warmer or colder than at the same hour the day before.

        At most one per day, at the first daytime hour that is the chosen number of degrees
        (7 unless changed) warmer or colder than the same hour the day before. Like the morning
        message, they are written ahead from the hourly forecast (no Python runs in the
        background) and rewritten whenever the forecast, place, language, unit or threshold changes.
        """
        if not self.can_notify() or self.alerts != "on" or not self.fire_days or not self.weather:
            return
        await self.cancel_ids(ALERT_ID, ALERT_SLOTS)
        await self.drop_other_channels()
        local_now = datetime.strptime(self.weather["time"], "%Y-%m-%dT%H:%M")
        series = hourly_series(self.fire_days[-(ALERT_SLOTS + 8):])
        pictures = {d["date"]: day_icon_name(d) for d in self.fire_days}
        shifts = daily_shifts(series, local_now, shift_c=self.alert_shift)
        for i, (when, shift) in enumerate((s["when"], s) for s in shifts[:ALERT_SLOTS]):
            title, body = self.alert_text(shift)
            picture = pictures.get(f"{shift['date']:%Y-%m-%d}", "weather_sun.png")
            if not await self.post(ALERT_ID + i, when, title, body, "alert", picture):
                return

    async def load_fires(self, e=None):
        if self._loading_fires:
            return
        self._loading_fires = True
        try:
            await self._load_fires()
        finally:
            self._loading_fires = False

    async def load_world(self):
        """Big fires around the world (last 48 h) and today's satellite orbits, for the globe."""
        if self.world["status"] == "loading":
            return
        self.world = {"status": "loading", "groups": []}
        try:
            if Testing.TESTING:
                detections = Testing.test_world_fires()
            else:
                detections = await asyncio.to_thread(fetch_fires, "world", WORLD_DAYS)
            groups = await asyncio.to_thread(big_world_fires, detections)
            # Inside Georgia the Georgian rules apply (every fire, the factory list), not these
            groups = [g for g in groups if not in_georgia(g["lat"], g["lon"])]
            self.world = {"status": "done", "groups": groups}
        except Exception:
            self.world = {"status": "error", "groups": []}
        if not Testing.TESTING:
            try:
                self.satellites = await asyncio.to_thread(fetch_tles)
            except Exception:
                pass
        if self.views:
            self.views.fires.render()
            self.page.update()

    async def orbit_forever(self):
        """While Fires is open, move the satellites along every few seconds."""
        while True:
            await asyncio.sleep(8)
            if not self.views or self.screen != FIRES_HAPPENING:
                continue
            self.views.fires.fire_map.render_satellites()
            try:
                self.views.fires.fire_map.map.update()
            except Exception:
                pass

    async def _load_fires(self):
        self.fires = {"status": "loading", "total": 0, "groups": {}}
        self._render_fires()
        self.page.run_task(self.load_world)
        try:
            detections = Testing.test_fires() if Testing.TESTING else await asyncio.to_thread(fetch_fires)
        except Exception:
            self.fires["status"] = "nasa_error"
            self._render_fires()
            return

        self.fires.update(status="checking", total=len(detections))
        self._render_fires()
        # One fire usually shows up as several detections a few hundred metres apart:
        # group them by ~1 km cell, keep the newest, and count the rest.
        groups = self.fires["groups"]
        history: dict[str, list[dict]] = {}  # earlier detections around each industrial site
        # Test fires already carry an address, so they skip the OpenStreetMap look-up
        located = iter(detections) if Testing.TESTING else iter_fires_in_georgia(detections, self.lang)
        while True:
            try:
                fire = await asyncio.to_thread(next, located, None)
            except Exception:
                self.fires["status"] = "lookup_error"
                self._render_fires()
                return
            if fire is None:
                break
            cell = (round(float(fire["latitude"]), 2), round(float(fire["longitude"]), 2))
            group = groups.get(cell)
            if group is None:
                industrial = await self._industrial_heat(fire, detections, history)
                groups[cell] = {"fire": fire, "count": 1, "industrial": industrial, "frp_max": float(fire["frp"])}
            else:
                group["count"] += 1
                group["frp_max"] = max(group.get("frp_max", 0.0), float(fire["frp"]))
                if detected_at(fire) > detected_at(group["fire"]):
                    group["fire"] = fire
            self._render_fires()
        self.fires["status"] = "done"
        self.fires["checked"] = datetime.now(GEORGIA_TZ)
        self._render_fires()

    async def _industrial_heat(self, fire: dict, detections: list[dict], history: dict) -> dict | None:
        """{"site", "days"} when a hot spot sits at a factory and keeps coming back, else None."""
        lat, lon = float(fire["latitude"]), float(fire["longitude"])
        site = nearby_site(lat, lon)
        if site is None:
            return None
        if site["en"] not in history:
            try:
                if Testing.TESTING:
                    history[site["en"]] = Testing.test_history()
                else:
                    history[site["en"]] = await asyncio.to_thread(fetch_history, site["lat"], site["lon"])
            except Exception:
                history[site["en"]] = []  # no history: judge on the last 5 days alone
        seen = days_seen(lat, lon, history[site["en"]] + detections)
        return {"site": site, "days": seen} if seen >= MIN_DAYS_SEEN else None

    def _render_fires(self):
        self.views.fires.render()
        self.views.shortcuts.render()
        self.page.update()


    async def pulse_forever(self):
        """A thin ring in each dot's colour grows out of it and fades, every couple of seconds,
        while Fires is open. Small and slow on purpose: it shows the fires are live, it doesn't
        make a field fire look like a disaster."""
        grow = ft.Animation(duration=1600, curve=ft.AnimationCurve.EASE_OUT)
        reset = ft.Animation(duration=0)
        while True:
            rings = self.views.fires.fire_map.rings if self.views else []
            if self.screen != FIRES_HAPPENING or not rings:
                await asyncio.sleep(0.5)
                continue
            for ring in rings:
                ring.animate_scale = ring.animate_opacity = reset
                ring.scale, ring.opacity = 1.0, 0.7
            self.page.update()
            await asyncio.sleep(0.05)
            for ring in rings:
                ring.animate_scale = ring.animate_opacity = grow
                ring.scale, ring.opacity = 2.2, 0.0
            self.page.update()
            await asyncio.sleep(2.2)


# ---------------------------------------------------------------------------
# Home screen
# ---------------------------------------------------------------------------


def metric_label(value: str) -> ft.Text:
    return text(value, size=12, color=MUTED, weight=ft.FontWeight.W_500)


def metric(icon: ft.IconData, label: ft.Text | None, value: ft.Text, color: str = MUTED, name: str = "") -> ft.Control:
    """One column of the Humidity / Wind / Clouds strip: a clear icon and the number. Only the wind
    has a small line under it (its direction); the name is in the tooltip."""
    parts = [ft.Icon(icon, color=color, size=24), ft.Container(height=2), value]
    if label is not None:
        parts.append(label)
    return ft.Container(
        ft.Column(parts, spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        expand=True,
        tooltip=name or None,
    )


# WMO weather codes reported by Open-Meteo
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}
FOG_CODES = {45, 48}
WINDY_KMH = 30
RAIN_MIN_MM = 1.0  # less rain than this over a day still reads as a dry, cloudy day


def weather_icon_name(w: dict) -> str:
    """Which of the weathers.png icons fits the current weather, most noticeable condition first."""
    code = w.get("weather_code", 0)
    if code in SNOW_CODES:
        return "weather_snow.png"
    if code in RAIN_CODES:
        return "weather_rain.png"
    if w["wind_speed_10m"] >= WINDY_KMH:
        return "weather_wind.png"
    if not w["is_day"]:
        return "weather_night.png"
    if code in FOG_CODES or w["cloud_cover"] >= 60:
        return "weather_cloud.png"
    return "weather_sun.png"


def day_icon_name(day: dict) -> str:
    """Picture for a forecast day: snow or rain first, then strong wind, then cloud or sun.
    Days are always shown as daytime, so there is no night picture here."""
    code = day.get("code") or 0
    amount = day.get("rain_day")
    wet = amount is None or amount >= RAIN_MIN_MM  # the weather type alone counts a single drop as rain
    if code in SNOW_CODES and wet:
        return "weather_snow.png"
    if code in RAIN_CODES and wet:
        return "weather_rain.png"
    if day.get("wind", 0) >= WINDY_KMH:
        return "weather_wind.png"
    if code in FOG_CODES or code == 3 or code in RAIN_CODES or code in SNOW_CODES:  # fog, overcast, a few drops
        return "weather_cloud.png"
    return "weather_sun.png"  # clear, mainly clear or partly cloudy


class WeatherPanel:
    """Home: temperature, weather picture, heat risk, feels-like and conditions."""

    def __init__(self, app: App, sign: "DangerSign"):
        self.app = app
        t = app.t
        self.degrees = display("–", size=72, text_align=ft.TextAlign.LEFT, style=ft.TextStyle(height=1.0))
        self.picture = ft.Container(width=64, height=64, alignment=ft.Alignment.CENTER)
        self.feels = text("", size=13, color=MUTED, text_align=ft.TextAlign.LEFT)
        self.heat_label = text("", size=16, weight=ft.FontWeight.W_600)
        self.heat_pill = pill(self.heat_label, FOREST, MINT, ft.CupertinoIcons.THERMOMETER)
        self.heat_pill.visible = False
        self.humidity, self.wind, self.clouds = (
            # Georgian units are longer ("კმ/სთ"), so the numbers step down to stay on one line
            display("–", size=26 if app.lang == "en" else 20, weight=ft.FontWeight.W_600) for _ in range(3)
        )
        self.wind_label = metric_label("")  # only the direction the wind comes from, e.g. "NW"
        self.updated = text("", size=12.5, color=FAINT)
        stats = ft.Container(
            ft.Row(
                [
                    metric(ft.CupertinoIcons.DROP, None, self.humidity, "#2563EB", t("weather.humidity")),
                    metric(ft.CupertinoIcons.WIND, self.wind_label, self.wind, "#0D9488", t("weather.wind")),
                    metric(ft.CupertinoIcons.CLOUD, None, self.clouds, "#475569", t("weather.clouds")),
                ],
                spacing=0,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            bgcolor=PANEL,
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=4, vertical=10),
        )
        # The time of the reading sits under the picture, so it costs no extra line
        picture = ft.Column(
            [self.picture, self.updated],
            spacing=2, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        # Three columns: temperature with feels-like under it; the gauge; the weather picture with the
        # time of the reading under it. The heat pill is centred on its own line below, so a long
        # label ("Extreme caution") is never cut off.
        top = ft.Row(
            [
                ft.Column([self.degrees, self.feels], spacing=2, tight=True, width=SIDE_COLUMN),
                ft.Container(sign.control, expand=True, alignment=ft.Alignment.CENTER),
                ft.Container(picture, width=SIDE_COLUMN, alignment=ft.Alignment.TOP_CENTER),
            ],
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=4,
        )
        # Placed in the Home card by Views, above the fire cases
        self.content = ft.Column(
            [
                top,
                ft.Row([self.heat_pill], alignment=ft.MainAxisAlignment.CENTER),
                stats,
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def render(self):
        app, t, w = self.app, self.app.t, self.app.weather
        self.feels.spans = []
        if app.weather_status == "error":
            self.feels.value = t("weather.error")
            self.updated.value = ""
            return
        if w is None:
            self.feels.value = t("weather.loading")
            return
        risk = heat_risk_checker(w["temperature_2m"], w["relative_humidity_2m"])
        self.degrees.value = f"{to_unit(w['temperature_2m'], app.unit):.0f}°"
        # Fits the side column: "9°" big, "38°" a little smaller, "104°" or "-12°" smaller again
        self.degrees.size = {2: 72, 3: 68}.get(len(self.degrees.value), 52)
        self.feels.value = t("weather.feels_only", temp=f"{to_unit(risk['hi_c'], app.unit):.0f}")
        self.heat_label.value = t(f"risk.{risk['level']}")
        self.heat_label.color = RISK_COLORS[risk["level"]]
        self.heat_pill.content.controls[0].color = RISK_COLORS[risk["level"]]
        self.heat_pill.bgcolor = HEAT_TINTS[risk["level"]]
        self.heat_pill.visible = True
        self.picture.content = image("weather/" + weather_icon_name(w), 64)
        self.humidity.value = f"{w['relative_humidity_2m']}%"
        self.wind.value = t("weather.wind_value", speed=f"{w['wind_speed_10m']:.0f}")
        self.wind_label.value = app.compass(w["wind_direction_10m"])
        self.clouds.value = f"{w['cloud_cover']}%"
        if app.weather_status == "loading":
            self.updated.value = t("weather.updating")
        else:
            self.updated.value = w["time"][-5:]


def shortcut(badge: ft.Container, heading: ft.Text, detail: ft.Text | None, on_click) -> ft.Container:
    """A white card that takes the user to another screen."""
    heading.text_align = ft.TextAlign.LEFT
    if detail is not None:
        detail.text_align = ft.TextAlign.LEFT
    return card(
        ft.Row(
            [
                badge,
                ft.Column([heading] + ([detail] if detail is not None else []), spacing=2, expand=True),
                ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, color=FAINT, size=16),
            ],
            spacing=14,
        ),
        on_click=on_click,
        ink=True,
        padding=ft.Padding.symmetric(horizontal=16, vertical=18),
    )


class Shortcuts:
    """Home: the card that leads to Fires Happening."""

    def __init__(self, app: App):
        self.app = app
        self.fires_icon = ft.Icon(ft.CupertinoIcons.MAP, color=FOREST, size=21)
        self.fires_badge = icon_badge(self.fires_icon, size=42)
        self.fires_title = text("", size=16, weight=ft.FontWeight.W_600)
        self.control = shortcut(
            self.fires_badge, self.fires_title, None, lambda e: app.go_to(FIRES_HAPPENING),
        )

    def render(self):
        app, t = self.app, self.app.t
        fires = app.fires
        if fires["status"] in ("nasa_error", "lookup_error"):
            self.fires_title.value = t("home.fires_unavailable")
        elif fires["status"] != "done":
            self.fires_title.value = t("home.fires_loading")
        elif not real_fires(fires["groups"]):
            self.fires_title.value = t("home.fires_none")
        elif len(real_fires(fires["groups"])) == 1:
            self.fires_title.value = t("home.fires_one")
        else:
            self.fires_title.value = t("home.fires_many", count=len(real_fires(fires["groups"])))
        if real_fires(fires["groups"]):
            self.fires_icon.color, self.fires_badge.bgcolor = FLAME, FLAME_TINT
        else:
            self.fires_icon.color, self.fires_badge.bgcolor = FOREST, MINT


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


# ---------------------------------------------------------------------------
# Fire risk screen
# ---------------------------------------------------------------------------


def case_level(result: dict) -> str:
    """Risk step for one forest case, from the share of trees that burn on average."""
    percent = result["avg_percent"]
    if percent < 5:
        return "Low"
    if percent < 20:
        return "Moderate"
    if percent < 45:
        return "High"
    return "Extreme"


def scenario_card(app: App, result: dict, selected: bool, on_click) -> ft.Control:
    """One line of today's fire facts: what could start the fire (picture, name, a few words) and
    how much of a forest would burn with today's weather, in its risk colour with the level word.
    Tapping a line picks the case the simulation shows; the picked line has a green frame."""
    t = app.t
    key = result["key"]
    level = case_level(result)
    color, tint = DANGER_COLORS[level]
    about = ft.Column(
        [
            text(t(f"case.{key}"), size=16.5 if app.lang == "en" else 14, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
            text(t(f"case.{key}.short"), size=13, color=MUTED, text_align=ft.TextAlign.LEFT),
        ],
        spacing=1, tight=True, expand=True,
    )
    share = ft.Container(
        ft.Column(
            [
                display(f"{result['avg_percent']:.0f}%", size=30, color=color),
                text(t(f"danger.{level}"), size=12.5 if app.lang == "en" else 11, color=color, weight=ft.FontWeight.W_700),
            ],
            spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=tint, border_radius=12, width=74,
        padding=ft.Padding.symmetric(horizontal=4, vertical=6),
    )
    return ft.Container(
        ft.Row(
            [
                ft.Container(image(CASE_ICONS[key], 36, 36), width=44, height=44, border_radius=12,
                             bgcolor=CASE_TINTS[key], alignment=ft.Alignment.CENTER),
                about,
                share,
            ],
            spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=on_click,
        ink=True,
        bgcolor=CARD,
        border_radius=14,
        border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
        padding=ft.Padding.only(left=8, right=8, top=8, bottom=8),
    )


def day_name(app: App, date: str, index: int, long: bool = False) -> str:
    """'Today' for the first forecast day, otherwise the weekday (short or long)."""
    if index == 0:
        return app.t("when.today")
    weekday = datetime.strptime(date, "%Y-%m-%d").weekday()
    return WEEKDAYS[app.lang]["long" if long else "short"][weekday]


def week_row(app: App, index: int, day: dict) -> ft.Control:
    """One day of the 7-day list, in date order. Today keeps its weekday and date and is marked
    with a frame and a 'Today' tag. The danger is written as a word on its traffic-light colour;
    the Fire Weather Index behind it is in the tooltip."""
    t = app.t
    result = day["fwi"]
    color, tint = DANGER_COLORS[result.danger]
    date = datetime.strptime(day["date"], "%Y-%m-%d")
    is_today = index == 0
    weekday = text(WEEKDAYS[app.lang]["short"][date.weekday()], size=17, weight=ft.FontWeight.W_700,
                   text_align=ft.TextAlign.LEFT)
    top_line = [weekday]
    if is_today:
        top_line.append(ft.Container(
            text(t("when.today"), size=11.5, color=CARD, weight=ft.FontWeight.W_700),
            bgcolor=BAND, border_radius=999, padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        ))
    when = ft.Column(
        [
            ft.Row(top_line, spacing=6, tight=True),
            text(f"{date.day} {MONTHS[app.lang][date.month - 1]}", size=13.5, color=MUTED, text_align=ft.TextAlign.LEFT),
        ],
        spacing=0, tight=True, width=94,
    )
    top = day.get("tmax")
    temperature = ft.Column(
        [
            display(f"{to_unit(top, app.unit):.0f}°" if top is not None else "–", size=24, weight=ft.FontWeight.W_600),
            text(t("week.max"), size=11.5, color=FAINT),
        ],
        spacing=0, tight=True, width=40, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    danger = ft.Container(
        ft.Row(
            [
                ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                ft.Container(
                    text(t(f"danger.{result.danger}"), size=14.5 if app.lang == "en" else 13, color=color,
                         weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
                    expand=True,
                ),
            ],
            spacing=6,
        ),
        bgcolor=tint, border_radius=10, expand=True,
        padding=ft.Padding.symmetric(horizontal=8, vertical=9),
    )
    return ft.Container(
        ft.Row(
            [when, image("weather/" + day_icon_name(day), 32), temperature, danger],
            spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=MINT if is_today else None,
        border=ft.Border.all(2, BAND) if is_today else None,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=6, vertical=7),
        tooltip=f"{t(f'danger.{result.danger}')} · FWI {result.fwi:.1f}",
    )


def forest_legend(app: App, case: str) -> list[ft.Control]:
    """What each symbol in the forest grid means, for the case being shown."""
    t = app.t
    entry = lambda symbol, key: ft.Row(  # noqa: E731
        [ft.Container(forest_symbol(symbol, 18), width=18, height=18, alignment=ft.Alignment.CENTER),
         text(t(key), size=12, color=MUTED)],
        spacing=4, tight=True,
    )
    items = [entry(TREE, "legend.tree"), entry(FIRE, "legend.fire"), entry(ASH, "legend.burned")]
    if case == "glass":
        items.append(entry(GLASS, "legend.glass"))
    if case == "flammable":
        items.append(entry(FLAMMABLE, "legend.litter"))
    return items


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
        grid, self.cells = forest_grid(GRID_SIZE, GRID_SIZE, SAMPLE_CELL)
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
            paint_forest(view.cells, grid, SAMPLE_CELL)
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
        paint_forest(self.cells, run["grid"] if run else result["sample_grid"], SAMPLE_CELL)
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


# ---------------------------------------------------------------------------
# Fires happening screen
# ---------------------------------------------------------------------------

GEORGIA_TZ = timezone(timedelta(hours=4))  # Georgia is UTC+4 all year


def _data(name: str, default=None):
    path = APP_DIR / "data" / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


GEORGIA = _data("georgia_outline.json")  # land border + real coastline, [lon, lat]
# Map box size: Georgia's proportions at the card's width (the satellite map is a little taller)
MAP_BG = "#EEF1F4"
MAP_WIDTH = WINDOW_WIDTH - 2 * PAGE_PADDING - 26
MAP_PAD_X = 14
MAP_PAD_Y = 26
_LONS = [lon for lon, _ in GEORGIA["outline"]]
_LATS = [lat for _, lat in GEORGIA["outline"]]
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = min(_LONS), max(_LONS), min(_LATS), max(_LATS)
LON_SQUEEZE = math.cos(math.radians((LAT_MIN + LAT_MAX) / 2))
MAP_SCALE = (MAP_WIDTH - 2 * MAP_PAD_X) / ((LON_MAX - LON_MIN) * LON_SQUEEZE)
MAP_HEIGHT = round((LAT_MAX - LAT_MIN) * MAP_SCALE + 2 * MAP_PAD_Y)


def fit_map(width: float):
    """Size the map box to the screen, so narrow phones get a smaller map instead of a cropped one."""
    global MAP_WIDTH, MAP_SCALE, MAP_HEIGHT
    width = round(width)
    if width == MAP_WIDTH:
        return
    MAP_WIDTH = width
    MAP_SCALE = (MAP_WIDTH - 2 * MAP_PAD_X) / ((LON_MAX - LON_MIN) * LON_SQUEEZE)
    MAP_HEIGHT = round((LAT_MAX - LAT_MIN) * MAP_SCALE + 2 * MAP_PAD_Y)


def fire_mark_of(group: dict) -> dict:
    """Map dot for one fire group: strongest heat seen there, number of detections, age."""
    fire = group["fire"]
    hours = (datetime.now(GEORGIA_TZ) - detected_at(fire)).total_seconds() / 3600
    return fire_mark(group.get("frp_max", float(fire["frp"])), group["count"], hours)


def real_fires(groups: dict) -> list[dict]:
    return [g for g in groups.values() if not g.get("industrial")]


def industrial_spots(groups: dict) -> list[dict]:
    return [g for g in groups.values() if g.get("industrial")]


def detected_at(fire: dict) -> datetime:
    """FIRMS reports UTC date + HHMM; convert to Georgian time."""
    hhmm = fire["acq_time"].zfill(4)
    utc = datetime.strptime(f"{fire['acq_date']} {hhmm}", "%Y-%m-%d %H%M").replace(tzinfo=timezone.utc)
    return utc.astimezone(GEORGIA_TZ)


def place_card(app: App, fire: dict, icon: ft.Control, tint: str, tag: str | None, details: list[str],
               link_color: str) -> ft.Control:
    """A short card: icon, place and time (and a small tag for industrial heat). Tapping it opens
    the details: what the satellite measured and a link to the spot on Google Maps."""
    t = app.t
    lat, lon = fire["latitude"], fire["longitude"]
    place = place_name(fire["address"])
    when = app.when(detected_at(fire))
    left = lambda value, **kw: text(value, text_align=ft.TextAlign.LEFT, **kw)  # noqa: E731

    def open_details(e):
        app.page.show_dialog(ft.AlertDialog(
            bgcolor=CANVAS,
            shape=ft.RoundedRectangleBorder(radius=18),
            title=display(place, size=26, text_align=ft.TextAlign.LEFT),
            content=ft.Container(
                ft.Column([left(when, size=15, color=MUTED)] + [left(line, size=15) for line in details],
                          spacing=8, tight=True),
                width=320,
            ),
            actions=[
                ft.TextButton(t("fires.open_map"), url=f"https://www.google.com/maps?q={lat},{lon}",
                              style=ft.ButtonStyle(color=link_color)),
                ft.TextButton(t("predict.close"), on_click=lambda e: app.page.pop_dialog(),
                              style=ft.ButtonStyle(color=MUTED)),
            ],
        ))

    lines = [left(place, size=16, weight=ft.FontWeight.W_600), left(when, size=14, color=MUTED)]
    if tag:
        lines.insert(0, ft.Row([ft.Container(
            text(tag, size=11, color=MUTED, weight=ft.FontWeight.W_600),
            bgcolor=PANEL, border_radius=999, padding=ft.Padding.symmetric(horizontal=8, vertical=1),
        )], spacing=0))
    return card(
        ft.Row(
            [
                icon_badge(icon, tint),
                ft.Column(lines, spacing=2, expand=True),
                ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, color=FAINT, size=16),
            ],
            spacing=14,
        ),
        on_click=open_details,
        ink=True,
        padding=ft.Padding.only(left=14, right=12, top=12, bottom=12),
    )


def fire_card(app: App, fire: dict, detections: int, color: str = FLAME) -> ft.Control:
    t = app.t
    details = [t("fires.power", power=f"{float(fire['frp']):.1f}")]
    if detections > 1:
        details.append(t("fires.seen_times", count=detections))
    return place_card(
        app, fire, ft.Icon(ft.CupertinoIcons.FLAME_FILL, color=color, size=21), FLAME_TINT, None, details, FLAME,
    )


def map_legend(app: App) -> ft.Control:
    """Small key under the map: fire pin, industrial heat square, city dot."""
    t = app.t
    entry = lambda mark, key: ft.Row([mark, text(t(key), size=12, color=MUTED)], spacing=5, tight=True)  # noqa: E731
    return ft.Row(
        [
            entry(ft.Row([ft.Container(width=d, height=d, border_radius=d / 2, bgcolor=FIRE_COLORS[level])
                          for level, d in (("small", 8), ("medium", 11), ("large", 14))],
                         spacing=3, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER), "map.legend_fire"),
            entry(ft.Container(width=10, height=10, border_radius=2.5, bgcolor="#4B5563"), "map.legend_industrial"),
            entry(ft.Icon(ft.Icons.SATELLITE_ALT, size=14, color="#16324F"), "map.legend_satellite"),
        ],
        spacing=14,
        run_spacing=4,
        wrap=True,
        alignment=ft.MainAxisAlignment.CENTER,
    )


def industrial_card(app: App, group: dict) -> ft.Control:
    t, fire, info = app.t, group["fire"], group["industrial"]
    site = info["site"]["ka" if app.lang == "ka" else "en"]
    return place_card(
        app, fire, ft.Icon(ft.Icons.FACTORY_OUTLINED, color=MUTED, size=21), PANEL, t("fires.industrial_label"),
        [t("fires.industrial_detail", site=site, days=info["days"])], MUTED,
    )


GEORGIA_CENTRE = fm.MapLatitudeLongitude(42.2, 43.4)
GEORGIA_ZOOM = 5.75  # all of Georgia fits the map box
SATELLITE_LINE = "#9CC9FF"
INDUSTRIAL_GREY = "#9CA3AF"
# Free satellite photos of the Earth with country borders and place names on top (Esri)
IMAGERY_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
LABELS_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/"
              "World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}")


def in_georgia(lat: float, lon: float) -> bool:
    """Point-in-polygon test against Georgia's outline."""
    ring = GEORGIA["outline"]
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def map_dot(mark: dict) -> tuple[ft.Control, ft.Container, float]:
    """A Georgian fire on the map: the coloured dot with its pulsing ring. Returns
    (control, ring, box size)."""
    size = mark["size"]
    box = size + 24  # a bigger tap target than the dot itself
    ring = ft.Container(
        width=size, height=size, border_radius=size / 2,
        border=ft.Border.all(2, mark["color"]), opacity=0.0, scale=1.0,
        left=12, top=12,
    )
    dot = ft.Container(
        width=size, height=size, border_radius=size / 2,
        bgcolor=mark["color"], opacity=mark["opacity"], border=ft.Border.all(1.5, CARD),
        shadow=ft.BoxShadow(blur_radius=4, offset=ft.Offset(0, 1), color=ft.Colors.with_opacity(0.4, "#000000")),
        left=12, top=12,
    )
    control = ft.Container(ft.Stack([ring, dot], width=box, height=box, clip_behavior=ft.ClipBehavior.NONE),
                           width=box, height=box)
    return control, ring, box


def orbit_lines(points: list[tuple[float, float, float]]) -> list[list[fm.MapLatitudeLongitude]]:
    """An orbit as map lines, cut where it crosses the date line so it doesn't streak across."""
    lines, line, last_lon = [], [], None
    for lat, lon, _ in points:
        if last_lon is not None and abs(lon - last_lon) > 180:
            if len(line) > 1:
                lines.append(line)
            line = []
        line.append(fm.MapLatitudeLongitude(lat, lon))
        last_lon = lon
    if len(line) > 1:
        lines.append(line)
    return lines


class FireMap:
    """The map on the Fires screen: real satellite photos of the Earth (smooth pinch, drag,
    + and −), opening on Georgia. It shows Georgia's fires (all of them), the big fires
    everywhere else (same rules, small ones abroad left out), likely industrial heat in grey,
    and the five fire-spotting satellites where they are now, with the rest of their orbit."""

    def __init__(self, app: App):
        self.app = app
        t = app.t
        self.height = MAP_HEIGHT + 64
        self.zoom = GEORGIA_ZOOM
        self.rings: list[ft.Container] = []  # Georgian dots, pulsed by App.pulse_forever
        self.targets: list[tuple[float, float, dict, bool]] = []  # (lat, lon, group, georgian) for taps
        self.open_key = None

        self.orbit_layer = fm.PolylineLayer(polylines=[])
        self.world_layer = fm.CircleLayer(circles=[])
        self.georgia_layer = fm.MarkerLayer(markers=[])
        self.satellite_layer = fm.MarkerLayer(markers=[])
        self.map = fm.Map(
            expand=True,
            initial_center=GEORGIA_CENTRE,
            initial_zoom=GEORGIA_ZOOM,
            min_zoom=1.5,
            max_zoom=17,
            bgcolor="#0A1424",
            interaction_configuration=fm.InteractionConfiguration(
                flags=fm.InteractionFlag.ALL & ~fm.InteractionFlag.ROTATE,
            ),
            on_tap=self.tap,
            animation_duration=ft.Duration(milliseconds=250),
            layers=[
                fm.TileLayer(url_template=IMAGERY_URL, max_native_zoom=18,
                             user_agent_package_name="com.heatseeker.heat_seeker"),
                fm.TileLayer(url_template=LABELS_URL, max_native_zoom=13,
                             user_agent_package_name="com.heatseeker.heat_seeker"),
                self.orbit_layer,
                self.world_layer,
                self.georgia_layer,
                self.satellite_layer,
                fm.SimpleAttribution(
                    text="Imagery © Esri, Maxar, Earthstar · Fires: NASA FIRMS",
                    text_style=ft.TextStyle(size=9, color=ft.Colors.with_opacity(0.85, CARD)),
                    bgcolor=ft.Colors.with_opacity(0.35, "#000000"),
                ),
            ],
        )

        def button(icon, tooltip, handler) -> ft.Control:
            return ft.Container(
                ft.Icon(icon, size=22, color=INK), width=42, height=42, border_radius=21,
                alignment=ft.Alignment.CENTER, tooltip=tooltip, ink=True, on_click=handler,
                bgcolor=ft.Colors.with_opacity(0.9, CARD),
                shadow=ft.BoxShadow(blur_radius=10, offset=ft.Offset(0, 2), color=ft.Colors.with_opacity(0.3, "#000000")),
            )

        buttons = ft.Column(
            [
                button(ft.Icons.ADD, t("map.zoom_in"), self.zoom_in),
                button(ft.Icons.REMOVE, t("map.zoom_out"), self.zoom_out),
                button(ft.Icons.MY_LOCATION, t("map.georgia"), self.to_georgia),
            ],
            spacing=8, tight=True, right=10, top=10,
        )
        self.caption = text("", size=11.5, color=CARD, text_align=ft.TextAlign.LEFT)
        caption = ft.Container(
            self.caption, left=10, top=10, bgcolor=ft.Colors.with_opacity(0.45, "#000000"),
            border_radius=8, padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        )
        self.tip = ft.Container(visible=False, left=10, right=62, bottom=26)
        self.control = ft.Container(
            ft.Stack([self.map, caption, buttons, self.tip], expand=True),
            height=self.height, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    # --- buttons ---------------------------------------------------------------------------------
    async def zoom_in(self, e):
        await self.map.zoom_in(cancel_ongoing_animations=True)

    async def zoom_out(self, e):
        await self.map.zoom_out(cancel_ongoing_animations=True)

    async def to_georgia(self, e):
        await self.map.move_to(destination=GEORGIA_CENTRE, zoom=GEORGIA_ZOOM, cancel_ongoing_animations=True)

    # --- contents --------------------------------------------------------------------------------
    def render(self):
        """Fires (Georgia's and the world's) and satellites onto the map layers."""
        app, t = self.app, self.app.t
        fires = app.fires["groups"].values()
        markers, self.rings, self.targets = [], [], []
        # Big dots first, so a small one next to a big one stays visible on top
        for group in sorted(fires, key=lambda g: -fire_mark_of(g)["size"] if not g.get("industrial") else 1):
            fire = group["fire"]
            lat, lon = float(fire["latitude"]), float(fire["longitude"])
            self.targets.append((lat, lon, group, True))
            if group.get("industrial"):
                control = ft.Container(width=13, height=13, border_radius=2.5, bgcolor="#4B5563",
                                       border=ft.Border.all(1.5, CARD))
                markers.append(fm.Marker(content=control, coordinates=fm.MapLatitudeLongitude(lat, lon),
                                         width=13, height=13))
                continue
            control, ring, box = map_dot(fire_mark_of(group))
            self.rings.append(ring)
            markers.append(fm.Marker(content=control, coordinates=fm.MapLatitudeLongitude(lat, lon), width=box, height=box))
        self.georgia_layer.markers = markers

        circles = []
        for group in app.world["groups"]:
            lat, lon = group["lat"], group["lon"]
            self.targets.append((lat, lon, group, False))
            if group["industrial"]:
                circles.append(fm.CircleMarker(radius=3.5, coordinates=fm.MapLatitudeLongitude(lat, lon),
                                               color=INDUSTRIAL_GREY, border_color=CARD, border_stroke_width=1))
            else:
                mark = fire_mark_of(group)
                circles.append(fm.CircleMarker(radius=max(3.0, mark["size"] / 4.5),
                                               coordinates=fm.MapLatitudeLongitude(lat, lon),
                                               color=mark["color"], border_color=CARD, border_stroke_width=1.2))
        self.world_layer.circles = circles
        self.render_satellites()

        status = app.world["status"]
        if status == "loading":
            self.caption.value = t("map.world_loading")
        elif status == "error":
            self.caption.value = t("map.world_error")
        else:
            self.caption.value = t("map.caption")

    def render_satellites(self):
        """The satellites where they are now, and where they go in the next 100 minutes."""
        now = datetime.now(timezone.utc)
        lines, markers = [], []
        for sat in self.app.satellites:
            for line in orbit_lines(track(sat, now, 100, 2)):
                lines.append(fm.PolylineMarker(
                    coordinates=line, color=SATELLITE_LINE, stroke_width=2.2,
                    border_color=ft.Colors.with_opacity(0.5, "#000000"), border_stroke_width=1.0,
                    stroke_pattern=fm.DashedStrokePattern(segments=[10, 6]),
                ))
            lat, lon, _ = position(sat, now)
            badge = ft.Stack(
                [
                    ft.Container(
                        ft.Icon(ft.Icons.SATELLITE_ALT, size=14, color=CARD), width=22, height=22, border_radius=11,
                        bgcolor=ft.Colors.with_opacity(0.85, "#16324F"), alignment=ft.Alignment.CENTER,
                        border=ft.Border.all(1, SATELLITE_LINE), left=44, top=1,
                    ),
                    ft.Container(
                        ft.Text(sat["name"], size=10, color=CARD, weight=ft.FontWeight.W_600,
                                font_family=font_for(ft.FontWeight.W_600)),
                        left=69, top=4, bgcolor=ft.Colors.with_opacity(0.45, "#000000"), border_radius=4,
                        padding=ft.Padding.symmetric(horizontal=4, vertical=1),
                    ),
                ],
                width=110, height=24,
            )
            markers.append(fm.Marker(content=badge, coordinates=fm.MapLatitudeLongitude(lat, lon), width=110, height=24))
        self.orbit_layer.polylines = lines
        self.satellite_layer.markers = markers

    # --- tapping a fire ------------------------------------------------------------------------
    async def tap(self, e):
        """Map tap: open the info box of the nearest fire within a finger's width, else close it.
        All taps come here (the dots themselves don't take taps: the map's own gestures would
        win), and the map is asked for its zoom so "a finger's width" is right at any zoom."""
        lat, lon = e.coordinates.latitude, e.coordinates.longitude
        try:
            self.zoom = (await self.map.get_camera()).zoom
        except Exception:
            pass
        metres_per_px = 156543.03 * math.cos(math.radians(lat)) / (2 ** self.zoom)
        best = None
        for flat, flon, group, georgian in self.targets:
            dy = (flat - lat) * 111_320
            dx = (flon - lon) * 111_320 * math.cos(math.radians(lat))
            px = math.hypot(dx, dy) / max(metres_per_px, 1e-6)
            if px < 24 and (best is None or px < best[0]):
                best = (px, group, georgian)
        if best is None:
            self.close_tip()
            return
        self.show_tip(best[1], best[2])

    def show_tip(self, group: dict, georgian: bool):
        app, t = self.app, self.app.t
        fire = group["fire"]
        key = (fire["latitude"], fire["longitude"])
        self.open_key = key
        if group.get("industrial"):
            heading, color = t("fires.industrial_label"), INDUSTRIAL_GREY
        else:
            mark = fire_mark_of(group)
            heading, color = t(f"fires.level.{mark['level']}"), mark["color"]
        if georgian:
            place = place_name(fire["address"])
        elif Testing.TESTING:
            place = f"{float(fire['latitude']):.1f}°, {float(fire['longitude']):.1f}°"
        else:
            place = app.world_places.get(key)
            if place is None:
                place = t("map.locating")
                app.page.run_task(self._look_up, key, group)
        facts = [t("fires.power", power=f"{group.get('frp_max', float(fire['frp'])):.1f}")]
        if group.get("count", 1) > 1:
            facts.append(t("fires.seen_times", count=group["count"]))
        left = ft.TextAlign.LEFT
        self.tip.content = ft.Column(
            [
                ft.Row([ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                        ft.Container(text(heading, size=13, weight=ft.FontWeight.W_700, text_align=left), expand=True),
                        ft.Icon(ft.CupertinoIcons.XMARK, size=14, color=FAINT)],
                       spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                text(place, size=13, weight=ft.FontWeight.W_600, text_align=left),
                text(f"{app.when(detected_at(fire))} · {' · '.join(facts)}", size=11.5, color=MUTED, text_align=left),
            ],
            spacing=2, tight=True,
        )
        self.tip.bgcolor, self.tip.border_radius = CARD, 12
        self.tip.padding = ft.Padding.symmetric(horizontal=10, vertical=8)
        self.tip.shadow = ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.35, "#000000"))
        self.tip.on_click = lambda e: self.close_tip()
        self.tip.visible = True
        app.page.update()

    def close_tip(self):
        if self.tip.visible:
            self.tip.visible, self.open_key = False, None
            self.app.page.update()

    async def _look_up(self, key, group):
        try:
            address = await asyncio.to_thread(look_up_address, key[0], key[1], self.app.lang)
            place = place_name(address)
            country = address.get("country")
            if country and country not in place:
                place = f"{place}, {country}" if place and place != "Georgia" else country
        except Exception:
            place = f"{float(key[0]):.1f}°, {float(key[1]):.1f}°"
        self.app.world_places[key] = place
        if self.tip.visible and self.open_key == key:
            self.show_tip(group, False)


class FiresView:
    """Map + list of fires in Georgia, drawn from `app.fires`."""

    def __init__(self, app: App):
        self.app = app
        t = app.t
        self.fire_map = FireMap(app)  # satellite map: Georgia first, the whole world when zoomed out
        self.world_note = text("", size=12.5, color=FAINT, visible=False)
        self.status = text("", size=15)  # while loading or when something went wrong
        self.count = display("", size=64, style=ft.TextStyle(height=1.0))
        self.count_label = text("", size=17, weight=ft.FontWeight.W_600)
        self.updated = text("", size=11.5, color=FAINT)  # source and time, small and secondary
        self.note = text("", size=12.5, color=FAINT, visible=False)
        self.list = ft.Column(spacing=10)
        self.status_card = card(
            ft.Column(
                [self.count, self.count_label, self.status, self.note, self.world_note],
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=20, vertical=18),
        )
        self.refresh = ft.IconButton(
            ft.CupertinoIcons.ARROW_CLOCKWISE, icon_color=MUTED, icon_size=20, tooltip=t("fires.check_again"),
            on_click=lambda e: app.page.run_task(app.load_fires),
        )
        self.control = ft.Column(
            [
                ft.Row(
                    [ft.Container(width=40), ft.Container(title(t("fires.title"), app.lang), expand=True), self.refresh],
                    spacing=0,
                ),
                self.updated,
                ft.Container(height=4),
                card(
                    ft.Column([self.fire_map.control, ft.Container(map_legend(app), padding=ft.Padding.only(top=10))],
                              spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    padding=ft.Padding.only(bottom=12), bgcolor=MAP_BG,
                    alignment=ft.Alignment.CENTER, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                ),
                self.status_card,
                self.list,
            ],
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def render(self):
        app, t, fires = self.app, self.app.t, self.app.fires
        fire_groups, heat_groups = real_fires(fires["groups"]), industrial_spots(fires["groups"])
        groups = fire_groups  # the counts and messages below are about real fires
        status = fires["status"]
        self.refresh.disabled = status in ("loading", "checking")

        self.fire_map.render()
        newest = lambda gs: sorted(gs, key=lambda g: detected_at(g["fire"]), reverse=True)  # noqa: E731
        self.list.controls = [fire_card(app, g["fire"], g["count"], fire_mark_of(g)["color"]) for g in newest(fire_groups)] + [
            industrial_card(app, g) for g in newest(heat_groups)
        ]

        checked = fires.get("checked")
        self.updated.value = t("fires.source", days=FIRE_DAYS) + (f" · {checked:%H:%M}" if checked else "")
        self.note.visible = bool(heat_groups) and status not in ("loading", "nasa_error")
        self.note.value = t("fires.industrial_short", count=len(heat_groups))
        world_fires = [g for g in app.world["groups"] if not g["industrial"]]
        self.world_note.visible = app.world["status"] == "done"
        self.world_note.value = t("fires.world", count=len(world_fires))

        # The answer is a big number: red when there are fires, green when there are none
        counted = status in ("done", "checking", "lookup_error") and (groups or status == "done")
        self.count.visible = self.count_label.visible = bool(counted)
        self.status.visible = not counted or status != "done"
        self.count.value = str(len(groups))
        self.count.color = FLAME if groups else FOREST
        self.count_label.value = t("fires.active_one" if len(groups) == 1 else "fires.active_many")
        self.status_card.bgcolor = "#FEF2F2" if groups else ("#F0FAF4" if status == "done" else CARD)
        if status == "loading":
            self.status.value = t("fires.getting")
        elif status == "nasa_error":
            self.status.value = t("fires.nasa_error")
        elif status == "lookup_error":
            self.status.value = t("fires.lookup_error")
        elif status == "checking":
            self.status.value = t("fires.so_far", count=len(groups)) if groups else t("fires.checking", count=fires["total"])
        else:
            self.status.value = ""


# ---------------------------------------------------------------------------
# App chrome: top bar, bottom navigation, sheets
# ---------------------------------------------------------------------------


EDGE = 18  # height of the soft, blurred band at the top and bottom of every screen


def edge_blur() -> list[ft.Control]:
    """Two thin bands that blur and fade the content as it scrolls under the header and above the
    tab bar. They let touches through to the screen below."""
    def band(top: bool) -> ft.Control:
        fade = [CANVAS, ft.Colors.with_opacity(0.0, CANVAS)]
        return ft.TransparentPointer(
            ft.Container(
                height=EDGE,
                blur=ft.Blur(3, 3),
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_CENTER if top else ft.Alignment.BOTTOM_CENTER,
                    end=ft.Alignment.BOTTOM_CENTER if top else ft.Alignment.TOP_CENTER,
                    colors=fade,
                ),
            ),
            left=0, right=0, top=0 if top else None, bottom=None if top else 0,
        )
    return [band(True), band(False)]


class ScrollHint:
    """Tells people a screen goes on below the bottom edge, which isn't obvious when a card ends
    exactly at the tab bar. Two nudges:
    - a small 'More below' pill with a bobbing arrow at the bottom, shown only while the screen is
      at the top and has more under the edge; tapping it scrolls down;
    - `peek`: the first time a screen is shown, the content glides up a little and settles back,
      so the eye catches that it moves (and the scroll position tells us how much is below)."""

    MORE = 80  # px still below the edge before the pill is worth showing

    def __init__(self, app: "App", column: ft.Column):
        self.app = app
        self.column = column
        self.peeked = False
        self.busy = False  # our own scrolling: don't let it hide the pill
        self.arrow = ft.Container(
            ft.Icon(ft.CupertinoIcons.CHEVRON_DOWN, size=16, color=CARD),
            offset=ft.Offset(0, 0), animate_offset=ft.Animation(650, ft.AnimationCurve.EASE_IN_OUT),
        )
        self.label = text(app.t("scroll.more"), size=13.5, color=CARD, weight=ft.FontWeight.W_600)
        self.control = ft.Container(
            ft.Container(
                ft.Row([self.label, self.arrow], spacing=6, tight=True),
                bgcolor=BAND, border_radius=999,
                padding=ft.Padding.only(left=14, right=12, top=7, bottom=7),
                shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.28, "#000000")),
                on_click=self.scroll_down, ink=True,
            ),
            left=0, right=0, bottom=NAV_SPACE + 10, alignment=ft.Alignment.CENTER,
            visible=False, opacity=0.0, animate_opacity=ft.Animation(250, ft.AnimationCurve.EASE_OUT),
        )
        column.on_scroll = self.on_scroll
        column.scroll_interval = 60

    def show(self, on: bool):
        if on == self.control.visible:
            return
        self.control.visible = on
        self.control.opacity = 1.0 if on else 0.0

    def on_scroll(self, e: ft.OnScrollEvent):
        if self.busy:
            return
        below = e.max_scroll_extent - e.pixels
        self.show(e.pixels < 40 and below > self.MORE)
        self.control.update()

    async def scroll_down(self, e):
        self.show(False)
        self.control.update()
        await self.column.scroll_to(delta=360, duration=450, curve=ft.AnimationCurve.EASE_OUT)

    async def peek(self):
        """First view only: glide 70px down and back, then show the pill if there's more below."""
        if self.peeked:
            return
        self.peeked = True
        self.busy = True
        try:
            await asyncio.sleep(0.5)
            await self.column.scroll_to(offset=70, duration=420, curve=ft.AnimationCurve.EASE_OUT)
            await asyncio.sleep(0.45)
            await self.column.scroll_to(offset=0, duration=380, curve=ft.AnimationCurve.EASE_IN_OUT)
            await asyncio.sleep(0.4)
        except Exception:
            return
        finally:
            self.busy = False
        # Ask once more where we are (a 1px nudge reports the size of the content)
        try:
            await self.column.scroll_to(delta=1, duration=0)
            await self.column.scroll_to(delta=-1, duration=0)
        except Exception:
            pass

    def bob(self, down: bool):
        if self.control.visible:
            self.arrow.offset = ft.Offset(0, 0.25 if down else -0.05)


def screen(app: "App", *sections: ft.Control, footer: ft.Control | None = None) -> tuple[ft.Container, ScrollHint]:
    """Pad sections, separate them with space and a hairline, and let the screen scroll on its own.

    A footer stays pinned under the scrolling part, 20px above the tab bar, so it is never cut off.
    """
    controls = []
    for section in sections:
        if controls:
            controls.append(ft.Container(height=16))
        controls.append(section)
    column = ft.Column(controls, scroll=ft.ScrollMode.AUTO, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    hint = ScrollHint(app, column)
    scrolling = ft.Container(
        left=0, top=0, right=0, bottom=0,
        content=column,
        padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=16,
                                bottom=NAV_SPACE + 24 if footer is None else 16),
    )
    scrolling = ft.Stack([scrolling, *edge_blur(), hint.control], expand=True)
    if footer is None:
        return ft.Container(scrolling, expand=True), hint
    pinned = ft.Container(footer, padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=12, bottom=20))
    return ft.Container(expand=True, content=ft.Column([scrolling, pinned], spacing=0)), hint


def test_tag(app: App) -> ft.Control:
    """Amber pill shown while Testing.TESTING is on, so test values aren't mistaken for live data."""
    return ft.Container(
        text(app.t("test.tag"), size=11, color="#92400E", weight=ft.FontWeight.W_600),
        bgcolor="#FEF3C7",
        border_radius=999,
        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
        tooltip=app.t("test.tooltip"),
    )


# ---------------------------------------------------------------------------
# Fire danger sign: the half-circle dial from forest ranger stations
# ---------------------------------------------------------------------------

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


def tint_by_danger(box: ft.Container, level: str | None):
    """Give a card the soft colour of a danger level (white while there is none)."""
    if level is None:
        box.bgcolor, box.border = CARD, ft.Border.all(1, LINE)
    else:
        color, tint = DANGER_COLORS[level]
        box.bgcolor, box.border = tint, ft.Border.all(1.5, ft.Colors.with_opacity(0.45, color))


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


class Header:
    """Green band across the top: logo, settings and the place the app is showing."""

    def __init__(self, app: "App"):
        self.app = app
        t = app.t
        self.city = text("", size=16, color=CARD, weight=ft.FontWeight.W_600)
        cities = [
            ft.PopupMenuItem(
                content=text(app.city_name(name), size=15, text_align=ft.TextAlign.LEFT),
                on_click=lambda e, c=(name, lat, lon): app.pick_place(c[0], None, c[1], c[2]),
            )
            for name, lat, lon, _ in GEORGIAN_CITIES
        ]
        search = ft.PopupMenuItem(
            content=ft.Row(
                [ft.Icon(ft.CupertinoIcons.SEARCH, color=FOREST, size=18),
                 text(t("location.search_other"), size=15, color=FOREST, weight=ft.FontWeight.W_600)],
                spacing=8,
            ),
            on_click=lambda e: app.page.show_dialog(location_sheet(app)),
        )
        location = ft.PopupMenuButton(
            tooltip=t("weather.change_location"),
            menu_position=ft.PopupMenuPosition.UNDER,
            content=ft.Container(
                ft.Row(
                    [ft.Icon(ft.CupertinoIcons.MAP_PIN, color=CARD, size=18), self.city,
                     ft.Icon(ft.CupertinoIcons.CHEVRON_DOWN, color=CARD, size=14)],
                    spacing=6,
                    tight=True,
                ),
                bgcolor=ft.Colors.with_opacity(0.14, CARD),
                border_radius=999,
                padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            ),
            items=cities + [ft.PopupMenuItem(), search],
        )
        logo = ft.Image(src="/brand/heat_seeker_mark.png", width=40, height=26, fit=ft.BoxFit.CONTAIN,
                        color=CARD, color_blend_mode=ft.BlendMode.SRC_IN)
        top = ft.Row(
            [
                ft.Row(
                    [logo, display("Heat-Seeker", size=25, color=CARD), test_tag(app) if Testing.TESTING else ft.Container()],
                    spacing=8,
                    tight=True,
                ),
                ft.IconButton(
                    ft.CupertinoIcons.GEAR_ALT, icon_color=CARD, icon_size=24, tooltip=t("settings"),
                    on_click=lambda e: app.page.show_dialog(settings_sheet(app)),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self.control = ft.Container(
            bgcolor=BAND,
            content=ft.SafeArea(
                ft.Container(
                    ft.Column([top, ft.Row([location], spacing=0)], spacing=4, tight=True),
                    padding=ft.Padding.only(left=PAGE_PADDING, right=8, top=6, bottom=14),
                ),
                avoid_intrusions_bottom=False,
            ),
        )

    def render(self):
        self.city.value = self.app.city_name()


class DangerSign:
    """Home: the small fire danger dial in the weather card, between the temperature and the
    picture. Tapping it opens Fire Risk."""

    def __init__(self, app: "App"):
        self.app = app
        # Whatever is left between the two equal side columns (temperature, picture), so the gauge
        # sits exactly in the middle of the card, in line with the heat pill under it
        width = int(max(100, min(160, app.content_width - 28 - 2 * SIDE_COLUMN - 8)))
        self.dial = DangerDial(app, width=width, show_index=False, compact=True)
        self.control = ft.Container(
            self.dial.control,
            on_click=lambda e: app.go_to(FIRE_SPREAD),
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=2, vertical=2),
        )
    def render(self):
        app = self.app
        status = app.prediction_status
        if status == "ready" and app.prediction:
            self.dial.render(app.prediction["fwi"].fwi, "ready")
        else:
            self.dial.render(None, "error" if status == "error" else "waiting")


class BottomNav:
    """A floating liquid-glass capsule: line icon + label per screen. Active: filled white icon on a
    solid green pill, bold green label."""

    ITEMS = [
        (ft.CupertinoIcons.HOUSE, ft.CupertinoIcons.HOUSE_FILL, "nav.home"),
        (ft.CupertinoIcons.FLAME, ft.CupertinoIcons.FLAME_FILL, "nav.fire_spread"),
        (ft.CupertinoIcons.MAP, ft.CupertinoIcons.MAP_FILL, "nav.fires"),
    ]

    def __init__(self, app: App):
        self.icons, self.pills, self.labels = [], [], []
        items = []
        for index, (outlined, _, key) in enumerate(self.ITEMS):
            icon = ft.Icon(outlined, size=22)
            pill = ft.Container(icon, width=56, height=30, border_radius=15, alignment=ft.Alignment.CENTER)
            label = text(app.t(key), size=11.5, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
            self.icons.append(icon)
            self.pills.append(pill)
            self.labels.append(label)
            items.append(
                ft.Container(
                    expand=True,
                    ink=True,
                    on_click=lambda e, i=index: app.go_to(i),
                    alignment=ft.Alignment.CENTER,
                    border_radius=NAV_HEIGHT / 2,
                    content=ft.Column(
                        [pill, label],
                        spacing=3,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                )
            )
        # Liquid glass: a floating capsule that blurs whatever scrolls behind it, with a frosted
        # white tint that is brighter at the top (like light catching glass) and a thin bright rim
        self.control = ft.Container(
            height=NAV_HEIGHT,
            blur=ft.Blur(18, 18),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER,
                colors=[ft.Colors.with_opacity(0.78, CARD), ft.Colors.with_opacity(0.52, CARD)],
            ),
            border=ft.Border.all(1.2, ft.Colors.with_opacity(0.85, CARD)),
            border_radius=NAV_HEIGHT / 2,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            shadow=[
                ft.BoxShadow(blur_radius=28, offset=ft.Offset(0, 10), color=ft.Colors.with_opacity(0.16, "#0B2A1E")),
                ft.BoxShadow(blur_radius=4, offset=ft.Offset(0, 1), color=ft.Colors.with_opacity(0.08, "#000000")),
            ],
            padding=ft.Padding.symmetric(horizontal=6),
            content=ft.Row(items, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH),
        )

    def select(self, index: int):
        for i, (outlined, filled, _) in enumerate(self.ITEMS):
            active = i == index
            self.icons[i].icon = filled if active else outlined
            self.icons[i].color = CARD if active else FAINT  # white icon on a solid green pill
            self.pills[i].bgcolor = BAND if active else None
            weight = ft.FontWeight.W_700 if active else ft.FontWeight.W_500
            self.labels[i].weight, self.labels[i].font_family = weight, font_for(weight)
            self.labels[i].color = BAND if active else MUTED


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


class Survey:
    """First launch only: two short steps on their own pages, before the app loads.
    Step 1: language and temperature unit. Step 2: the two notifications, each with its time.
    Start saves everything and, on a phone, asks for notification permission."""

    def __init__(self, app: App, finished: asyncio.Event):
        self.app = app
        self.finished = finished
        self.step = 1
        self.morning_on = app.morning != "off"
        self.alerts_on = app.alerts != "off"
        self.body = ft.AnimatedSwitcher(
            ft.Container(), transition=ft.AnimatedSwitcherTransition.FADE, duration=220,
            reverse_duration=120,
        )
        self.header = ft.Container(bgcolor=BAND)
        self.shown = False  # on the page yet (set by App.run_survey)
        self.control = ft.Container(
            expand=True, bgcolor=CANVAS,
            content=ft.Column([self.header, ft.Container(self.body, expand=True)], spacing=0),
        )
        self.render()

    # one big tappable option: selected = green frame, soft green fill, tick
    def option(self, label: str, selected: bool, on_click, lead: ft.Control | None = None) -> ft.Control:
        return ft.Container(
            ft.Row(
                ([lead] if lead else [])
                + [
                    ft.Container(text(label, size=18, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.LEFT), expand=True),
                    ft.Icon(ft.CupertinoIcons.CHECKMARK_ALT_CIRCLE_FILL if selected else ft.CupertinoIcons.CIRCLE,
                            color=FOREST if selected else LINE, size=26),
                ],
                spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=on_click, ink=True,
            bgcolor=MINT if selected else CARD, border_radius=14,
            border=ft.Border.all(2, BAND) if selected else ft.Border.all(1, LINE),
            padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        )

    def notify_card(self, kind: str, on: bool, icon, color) -> ft.Control:
        t = self.app.t

        def toggle(e):
            if kind == "morning":
                self.morning_on = e.control.value
            else:
                self.alerts_on = e.control.value
            self.render()

        def pick(value):
            if kind == "morning":
                self.app.morning_at = value
            else:
                self.app.alert_shift = value

        return card(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(ft.Icon(icon, color=color, size=24), width=42, height=42, border_radius=12,
                                         bgcolor=ft.Colors.with_opacity(0.12, color), alignment=ft.Alignment.CENTER),
                            ft.Column(
                                [text(t(f"{kind}.setting"), size=16, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
                                 text(t(f"{kind}.setting_detail", shift=shift_text(self.app, self.app.alert_shift)),
                                      size=13, color=MUTED, text_align=ft.TextAlign.LEFT)],
                                spacing=2, expand=True,
                            ),
                            ft.Switch(value=on, active_color=FOREST, on_change=toggle),
                        ],
                        spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    time_button(self.app, self.app.morning_at, pick, enabled=on) if kind == "morning"
                    else shift_button(self.app, self.app.alert_shift, pick, enabled=on),
                ],
                spacing=12,
            ),
            padding=ft.Padding.all(14),
        )

    def set_lang(self, lang: str):
        self.app.lang = lang
        self.render()

    def set_unit(self, unit: str):
        self.app.unit = unit
        self.render()

    def go(self, step: int):
        self.step = step
        self.render()

    async def finish(self, e):
        app = self.app
        app.morning = "on" if self.morning_on else "off"
        app.alerts = "on" if self.alerts_on else "off"
        for key, value in (
            ("lang", app.lang), ("unit", app.unit), ("morning", app.morning), ("alerts", app.alerts),
            ("morning_time", clock_text(app.morning_at)), ("alert_shift", f"{app.alert_shift:g}"),
            ("onboarded", "yes"),
        ):
            await app.save_setting(key, value)
        app.onboarded = True
        if app.can_notify() and (self.morning_on or self.alerts_on) and not app.notify_allowed:
            app.asked_in_survey = True
            try:
                allowed = await app.notifications.request_permissions()
            except Exception:
                allowed = False
            if allowed:
                app.notify_allowed = True
                await app.save_setting("notify_allowed", "yes")
        self.finished.set()

    def render(self):
        app, t = self.app, self.app.t
        logo = ft.Image(src="/brand/heat_seeker_mark.png", width=40, height=26, fit=ft.BoxFit.CONTAIN,
                        color=CARD, color_blend_mode=ft.BlendMode.SRC_IN)
        bars = [
            ft.Container(height=5, expand=True, border_radius=3,
                         bgcolor=CARD if n <= self.step else ft.Colors.with_opacity(0.25, CARD))
            for n in (1, 2)
        ]
        self.header.content = ft.SafeArea(
            ft.Container(
                ft.Column(
                    [
                        ft.Row([logo, display("Heat-Seeker", size=25, color=CARD)], spacing=8, tight=True),
                        ft.Container(height=6),
                        display(t("survey.welcome"), size=30, color=CARD, text_align=ft.TextAlign.LEFT),
                        ft.Container(height=4),
                        ft.Row(bars, spacing=6),
                        text(t("survey.step", n=self.step), size=13, color=ft.Colors.with_opacity(0.8, CARD),
                             text_align=ft.TextAlign.LEFT),
                    ],
                    spacing=6, tight=True,
                ),
                padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=8, bottom=18),
            ),
            avoid_intrusions_bottom=False,
        )
        heading = lambda key: display(t(key), size=24, text_align=ft.TextAlign.LEFT)  # noqa: E731
        if self.step == 1:
            # Step 1's questions are the whole page: big and centred
            heading = lambda key: display(t(key), size=30, text_align=ft.TextAlign.CENTER)  # noqa: E731
            unit_mark = lambda sign: display(sign, size=26, color=FOREST, width=40)  # noqa: E731
            items = [
                heading("survey.language"),
                *[self.option(name, app.lang == code, lambda e, c=code: self.set_lang(c))
                  for code, name in LANGUAGES.items()],
                ft.Container(height=10),
                heading("survey.unit"),
                self.option(t("settings.celsius"), app.unit == "C", lambda e: self.set_unit("C"), unit_mark("°C")),
                self.option(t("settings.fahrenheit"), app.unit == "F", lambda e: self.set_unit("F"), unit_mark("°F")),
            ]
            buttons = [ft.Container(primary_button(t("survey.next"), lambda e: self.go(2),
                                                   icon=ft.CupertinoIcons.ARROW_RIGHT), expand=True)]
        else:
            items = [
                heading("survey.notify_title"),
                text(t("survey.notify_intro"), size=14, color=MUTED, text_align=ft.TextAlign.LEFT),
                ft.Container(height=4),
                self.notify_card("morning", self.morning_on, ft.CupertinoIcons.SUN_MAX, "#D97706"),
                self.notify_card("alert", self.alerts_on, ft.CupertinoIcons.THERMOMETER, "#EA580C"),
            ]
            # One big Start; Back is small underneath, so the way forward is obvious
            start = primary_button(t("survey.done"), self.finish)
            start.height = 64
            start.style.text_style.size = 22
            buttons = [
                ft.Column(
                    [start, ft.TextButton(t("survey.back"), on_click=lambda e: self.go(1),
                                          style=ft.ButtonStyle(color=FOREST))],
                    spacing=4, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
            ]
        self.body.content = ft.Container(
            ft.Column(
                [
                    ft.Column(items, spacing=10, scroll=ft.ScrollMode.AUTO, expand=True,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    ft.SafeArea(ft.Row(buttons, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                                avoid_intrusions_top=False),
                ],
                spacing=12,
            ),
            key=f"step{self.step}",
            padding=ft.Padding.only(left=PAGE_PADDING, right=PAGE_PADDING, top=20, bottom=16),
        )
        if self.shown:
            self.control.update()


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


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


async def center_window(page: ft.Page):
    try:
        await page.window.center()
    except Exception:
        pass  # centring is only cosmetic; never let it surface as an error


async def main(page: ft.Page):
    page.title = "Heat Seeker"
    page.padding = 0
    page.spacing = 0
    page.bgcolor = CANVAS
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(
        font_family=FONT,
        scaffold_bgcolor=CANVAS,
        color_scheme=ft.ColorScheme(
            primary=FOREST,
            on_primary=CARD,
            surface=CANVAS,
            on_surface=INK,
            on_surface_variant=MUTED,
            outline=LINE,
            outline_variant=LINE,
        ),
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_color=ft.Colors.TRANSPARENT,
            status_bar_icon_brightness=ft.Brightness.LIGHT,  # white clock and battery on the green band
            system_navigation_bar_color=CARD,
            system_navigation_bar_icon_brightness=ft.Brightness.DARK,
        ),
    )
    page.window.width = WINDOW_WIDTH
    page.window.height = WINDOW_HEIGHT
    page.window.resizable = False
    page.window.maximizable = False
    page.window.icon = str(APP_ICON)
    page.fonts = FONT_FILES
    page.update()  # apply the window size and fonts now, before waiting for the saved settings

    app = App(page)
    if ftn is not None and not page.web and page.platform in (
        ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV, ft.PagePlatform.IOS,
    ):
        app.notifications = ftn.Notifications(android_default_icon=NOTIFY_ICON)  # registers with the page; used for the 8:00 message
    await app.load_settings()  # saved language and unit, before anything is drawn
    if not app.onboarded:
        await app.run_survey()  # first launch: language, unit and notification times
    app.show_loader()
    app.loading_step(0.25, "loading.step.info")
    app.build()
    if page.platform and page.platform.is_desktop() and not page.web:
        page.run_task(center_window, page)  # phones and browsers have no window to move
    page.run_task(app.refresh_weather)
    page.run_task(app.refresh_forever)
    page.run_task(app.load_fires)
    page.run_task(app.ask_on_start)
    page.run_task(app.pulse_forever)
    page.run_task(app.bob_forever)
    page.run_task(app.orbit_forever)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
