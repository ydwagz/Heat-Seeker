"""Sizes, colours, fonts and danger colour tables shared by every screen."""

from __future__ import annotations

from pathlib import Path

import flet as ft


APP_DIR = Path(__file__).parent.parent  # Application/
IMAGES = APP_DIR / "assets"
APP_ICON = IMAGES / "brand" / "icon.ico"

WINDOW_WIDTH = 390
WINDOW_HEIGHT = 844
PAGE_PADDING = 20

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

HOME, FIRE_SPREAD, FIRES_HAPPENING = 0, 1, 2
SIDE_COLUMN = 88  # Home weather card: width of the temperature and picture columns either side of the gauge
NAV_HEIGHT = 66  # the floating glass tab bar
NAV_GAP = 10  # space under it (above the phone's own navigation bar)
NAV_SPACE = NAV_HEIGHT + NAV_GAP  # how much of each screen's bottom the bar covers



EDGE = 18  # height of the soft, blurred band at the top and bottom of every screen
