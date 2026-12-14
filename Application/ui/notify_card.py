"""The picture inside the morning message and the temperature warning (Android, expanded).

Android only lets an app fill in its own notification layout, so the weather card is drawn
here as a picture and shown with Android's big-picture style:

    📍 Isani-Samgori, Tbilisi
    ☁  9°C                     7° ~ 1°
                               Cloudy
    ─────────────────────────────────────
    Fire danger
    [Very low]  Good day for a walk in the forest.

Drawn with Pillow from the app's own fonts and weather pictures, on the dark lookout green,
with a jungle leaf in the corner. The danger is written as a word on its own colour.
"""

from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from ui.theme import APP_DIR, BAND

WIDTH, HEIGHT = 1080, 540  # Android shows big pictures at about 2:1
PAD = 56
RADIUS = 44
TEXT = "#FFFFFF"
SOFT = "#CFE0D4"  # secondary text on the green
LINE = "#3A6A55"
FONTS = APP_DIR / "assets" / "fonts"
WEATHER = APP_DIR / "assets" / "weather"
LEAF = APP_DIR / "assets" / "jungle" / "band.png"

_FILES = {
    ("latin", 400): "Inter-Regular.ttf", ("latin", 500): "Inter-Medium.ttf",
    ("latin", 600): "Inter-SemiBold.ttf", ("latin", 700): "Inter-Bold.ttf",
    ("georgian", 400): "NotoSansGeorgian-Regular.ttf", ("georgian", 500): "NotoSansGeorgian-Medium.ttf",
    ("georgian", 600): "NotoSansGeorgian-SemiBold.ttf", ("georgian", 700): "NotoSansGeorgian-Bold.ttf",
    ("display", 600): "BarlowCondensed-SemiBold.ttf", ("display", 700): "BarlowCondensed-Bold.ttf",
}
_cache: dict = {}


@dataclass
class Card:
    place: str  # "Isani-Samgori, Tbilisi"
    temp: str  # "9"
    unit: str  # "°C"
    picture: str  # "weather_cloud.png"
    condition: str  # "Cloudy"
    temp_range: str  # "7° ~ 1°", or "" when unknown
    danger_label: str  # "Fire danger", in the app's language
    danger_word: str  # "Very low", in the app's language
    danger_colors: tuple[str, str]  # (text, tint) from DANGER_COLORS
    message: str  # the advice, or what the warning is about


def font(kind: str, weight: int, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, weight, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(FONTS / _FILES[(kind, weight)]), size)
    return _cache[key]


def is_georgian(char: str) -> bool:
    return "Ⴀ" <= char <= "ჿ" or "Ა" <= char <= "Ჿ" or "ⴀ" <= char <= "⴯"


def runs(value: str) -> list[tuple[str, str]]:
    """Split text into (script, piece): Inter has no Georgian letters and Noto Georgian no Latin
    ones, so each piece is drawn in the font that has it. Spaces join the piece before them."""
    out: list[tuple[str, str]] = []
    for char in value:
        script = "georgian" if is_georgian(char) else "latin"
        if out and (char == " " or out[-1][0] == script):
            out[-1] = (out[-1][0], out[-1][1] + char)
        else:
            out.append((script, char))
    return out


def width_of(value: str, weight: int, size: int) -> float:
    return sum(font(script, weight, size).getlength(piece) for script, piece in runs(value))


def write(draw: ImageDraw.ImageDraw, xy: tuple[float, float], value: str, weight: int, size: int, fill: str):
    """Draw mixed English/Georgian text with its top-left at `xy`."""
    x, y = xy
    for script, piece in runs(value):
        draw.text((x, y), piece, font=font(script, weight, size), fill=fill)
        x += font(script, weight, size).getlength(piece)


def wrap(value: str, weight: int, size: int, width: float) -> list[str]:
    lines, line = [], ""
    for word in value.split():
        test = f"{line} {word}".strip()
        if line and width_of(test, weight, size) > width:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def fit(value: str, weight: int, sizes: tuple[int, ...], width: float, max_lines: int) -> tuple[int, list[str]]:
    """The biggest size at which `value` fits in `max_lines` lines; the smallest size cut short
    with an ellipsis if even that is too long."""
    for size in sizes:
        lines = wrap(value, weight, size, width)
        if len(lines) <= max_lines:
            return size, lines
    size = sizes[-1]
    lines = wrap(value, weight, size, width)[:max_lines]
    while lines and width_of(lines[-1] + "…", weight, size) > width:
        lines[-1] = lines[-1].rsplit(" ", 1)[0] if " " in lines[-1] else lines[-1][:-1]
    lines[-1] += "…"
    return size, lines


def shorten(value: str, weight: int, size: int, width: float) -> str:
    if width_of(value, weight, size) <= width:
        return value
    while value and width_of(value + "…", weight, size) > width:
        value = value[:-1]
    return value.rstrip(" ,") + "…"


def pin(draw: ImageDraw.ImageDraw, x: float, y: float, size: float, fill: str):
    """A map pin, `size` tall, top-left at (x, y)."""
    r = size * 0.36
    cx, cy = x + r, y + r
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)
    draw.polygon([(cx - r * 0.8, cy + r * 0.55), (cx + r * 0.8, cy + r * 0.55), (cx, y + size)], fill=fill)
    hole = r * 0.42
    draw.ellipse((cx - hole, cy - hole, cx + hole, cy + hole), fill=BAND)


def rounded_mask(scale: int = 4) -> Image.Image:
    """The card's rounded corners, smoothed by drawing them bigger and shrinking."""
    big = Image.new("L", (WIDTH * scale, HEIGHT * scale), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, WIDTH * scale - 1, HEIGHT * scale - 1), RADIUS * scale, fill=255)
    return big.resize((WIDTH, HEIGHT), Image.LANCZOS)


def draw_card(card: Card) -> bytes:
    """The card as PNG bytes, ready for the notification."""
    image = Image.new("RGBA", (WIDTH, HEIGHT), BAND)
    if LEAF.exists():  # a jungle leaf reaching in from the right
        leaf = Image.open(LEAF).convert("RGBA").resize((520, 520), Image.LANCZOS)
        image.alpha_composite(leaf, (WIDTH - 400, -150))
    draw = ImageDraw.Draw(image)

    # Place
    pin(draw, PAD, PAD + 4, 40, SOFT)
    write(draw, (PAD + 44, PAD - 4), shorten(card.place, 500, 38, WIDTH - 2 * PAD - 44), 500, 38, TEXT)

    # Weather picture, temperature, and on the right the day's range and the sky
    top = 140
    picture = WEATHER / card.picture
    if picture.exists():
        icon = Image.open(picture).convert("RGBA")
        icon.thumbnail((170, 170), Image.LANCZOS)
        image.alpha_composite(icon, (PAD - 6, top + (170 - icon.height) // 2))
    big = font("display", 700, 190)
    x = PAD + 190
    draw.text((x, top - 34), card.temp, font=big, fill=TEXT)
    x += big.getlength(card.temp) + 6
    draw.text((x, top + 6), card.unit, font=font("display", 600, 64), fill=TEXT)
    right = WIDTH - PAD
    if card.temp_range:
        size = 64
        range_width = font("display", 600, size).getlength(card.temp_range)
        draw.text((right - range_width, top + 18), card.temp_range, font=font("display", 600, size), fill=TEXT)
    condition = shorten(card.condition, 500, 38, 360)
    write(draw, (right - width_of(condition, 500, 38), top + 104), condition, 500, 38, SOFT)

    # The fire danger as a word on its own colour, then the advice or the warning
    line_y = 352
    draw.line((PAD, line_y, WIDTH - PAD, line_y), fill=LINE, width=2)
    write(draw, (PAD, line_y + 22), card.danger_label, 500, 24, SOFT)
    color, tint = card.danger_colors
    tag_size = 32
    tag_width = width_of(card.danger_word, 700, tag_size) + 40
    tag_top = line_y + 62
    draw.rounded_rectangle((PAD, tag_top, PAD + tag_width, tag_top + 62), 14, fill=tint)
    write(draw, (PAD + 20, tag_top + 10), card.danger_word, 700, tag_size, color)
    text_x = PAD + tag_width + 28
    size, lines = fit(card.message, 400, (32, 29, 26), WIDTH - PAD - text_x, 2)
    line_height = size * 1.3
    text_top = tag_top + 31 - line_height * len(lines) / 2
    for i, line in enumerate(lines):
        write(draw, (text_x, text_top + i * line_height), line, 400, size, TEXT)

    image.putalpha(rounded_mask())
    # 256 colours are plenty for flat greens and text, and make the picture a third of the size:
    # a week of messages is handed to Android at once
    out = io.BytesIO()
    image.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(out, format="PNG", optimize=True)
    return out.getvalue()
