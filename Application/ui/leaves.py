"""Jungle leaves drawn with Pillow: palm fronds, monstera and banana leaves.

They make the leafy corners behind the screens (assets/jungle/, drawn once by
scripts/draw_jungle.py) and the leaf in the corner of the notification card. Drawn as shapes, not
photos, in a few soft greens, so text on top of them stays easy to read.
"""

from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

Point = tuple[float, float]
SUPERSAMPLE = 3  # drawn this many times bigger, then shrunk: smooth edges

# Pale sage tones just darker than the page (#EDF1EC): far leaves lightest
PAGE = ("#DCE6DA", "#D0DFCE", "#C6D8C4")
# For the green header band (#1F4D3A): leaves a shade lighter than the band, so white text stays clear
BAND = ("#22533F", "#265943", "#2A5F48")
BACK, MIDDLE, FRONT = PAGE


def lighter(color: str, share: float = 0.3) -> str:
    """`color` mixed with `share` of white: the pale midrib of a leaf."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (255 - c) * share):02X}" for c in (r, g, b))


def place(points: list[Point], at: Point, angle: float, scale: float) -> list[Point]:
    """Turn points drawn around (0, 0), pointing up, to `angle` degrees (0 = up, clockwise),
    `scale` times bigger, around `at`."""
    a = math.radians(angle)
    cos, sin = math.cos(a), math.sin(a)
    return [(at[0] + (x * cos - y * sin) * scale, at[1] + (x * sin + y * cos) * scale) for x, y in points]


def cubic(p0: Point, p1: Point, p2: Point, p3: Point, steps: int = 24) -> list[Point]:
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def blade(length: float, width: float, bend: float = 0.0, steps: int = 20) -> list[Point]:
    """A long leaf or leaflet from (0, 0) to (0, -length): widest in the middle, pointed at both
    ends, curving sideways by `bend` (a share of its length) towards the tip."""
    left, right = [], []
    for i in range(steps + 1):
        s = i / steps
        y = -s * length
        x = bend * length * s * s
        half = width / 2 * math.sin(math.pi * s) ** 0.75
        left.append((x - half, y))
        right.append((x + half, y))
    return left + right[::-1]


def frond(draw: ImageDraw.ImageDraw, at: Point, angle: float, size: float, color: str, droop: float = 0.25):
    """A palm frond: a curved stem with narrow leaflets on both sides, longest in the middle."""
    stem = cubic((0, 0), (0, -0.4), (droop * 0.5, -0.75), (droop, -1.0), steps=40)
    draw.line(place(stem, at, angle, size), fill=color, width=max(2, int(size * 0.012)), joint="curve")
    for i in range(4, 40, 2):
        x, y = stem[i]
        nx, ny = stem[i + 1]
        heading = math.degrees(math.atan2(nx - x, -(ny - y)))  # the stem's direction here
        share = i / 40
        length = 0.42 * math.sin(math.pi * (0.15 + 0.85 * share)) + 0.06
        for side in (-1, 1):
            leaflet = blade(length * 1.1, 0.034, bend=0.2 * side)
            tilt = heading + side * (62 - 22 * share)
            draw.polygon(place(place(leaflet, (x, y), tilt, 1), at, angle, size), fill=color)


def monstera_outline() -> tuple[list[Point], list[Point]]:
    """Both halves of a monstera leaf, from the notch at the stem (0, 0) to the tip (0, -1)."""
    right = cubic((0, -0.08), (0.78, 0.24), (0.9, -0.74), (0, -1.0), steps=60)
    left = [(-x, y) for x, y in right]
    return right, left


def monstera(image: Image.Image, at: Point, angle: float, size: float, color: str, seed: int = 1):
    """A monstera leaf: heart-shaped, with deep slits from the edge and a few holes."""
    rng = random.Random(seed)
    right, left = monstera_outline()
    leaf = Image.new("L", image.size, 0)
    shape = ImageDraw.Draw(leaf)
    shape.polygon(place(right + left[::-1], at, angle, size), fill=255)
    for half, sign in ((right, 1), (left, -1)):
        for k in range(1, 8):
            edge = half[4 + k * 7]
            inner = (0.0, edge[1] - 0.06)  # the slits run in towards the midrib, a little upwards
            depth = rng.uniform(0.58, 0.78)
            end = (edge[0] + (inner[0] - edge[0]) * depth, edge[1] + (inner[1] - edge[1]) * depth)
            gap = 0.03
            outside = (edge[0] + sign * 0.1, edge[1] + 0.02)
            slit = [(edge[0], edge[1] - gap), end, (edge[0], edge[1] + gap), outside]
            shape.polygon(place(slit, at, angle, size), fill=0)
        for k in range(1, 5):
            cx = sign * rng.uniform(0.12, 0.18)
            cy = -0.1 - k * 0.17
            r = rng.uniform(0.018, 0.026)
            hole = [(cx + 1.7 * r * math.cos(a / 10 * math.tau), cy + r * math.sin(a / 10 * math.tau)) for a in range(10)]
            shape.polygon(place(hole, at, angle, size), fill=0)
    colour = Image.new("RGBA", image.size, color)
    ImageDraw.Draw(colour).line(place([(0, -0.02), (0.02, -0.5), (0, -0.97)], at, angle, size), fill=lighter(color, 0.14),
                                width=max(2, int(size * 0.014)), joint="curve")
    image.paste(colour, (0, 0), leaf)


def banana(image: Image.Image, at: Point, angle: float, size: float, color: str, seed: int = 2):
    """A long banana leaf with a pale midrib and a few tears along its edge."""
    rng = random.Random(seed)
    outline = blade(1.0, 0.32, bend=0.12, steps=40)
    leaf = Image.new("L", image.size, 0)
    shape = ImageDraw.Draw(leaf)
    shape.polygon(place(outline, at, angle, size), fill=255)
    for _ in range(4):
        s = rng.uniform(0.25, 0.8)
        side = rng.choice((-1, 1))
        y = -s
        x = 0.12 * s * s
        tear = [(x + side * 0.2, y - 0.012), (x + side * 0.03, y - 0.004), (x + side * 0.03, y + 0.004), (x + side * 0.2, y + 0.012)]
        shape.polygon(place(tear, at, angle, size), fill=0)
    colour = Image.new("RGBA", image.size, color)
    rib = [(0.12 * s * s, -s) for s in (i / 20 for i in range(21))]
    ImageDraw.Draw(colour).line(place(rib, at, angle, size), fill=lighter(color, 0.14), width=max(2, int(size * 0.008)), joint="curve")
    image.paste(colour, (0, 0), leaf)


def corner(width: int, height: int, mirror: bool = False, tones: tuple[str, str, str] = PAGE) -> Image.Image:
    """Leaves growing in from the top-right corner (from the bottom-left with `mirror`), in
    `tones` (far, middle, near)."""
    back, middle, front = tones
    k = SUPERSAMPLE
    w, h = width * k, height * k
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    s = min(w, h)
    draw = ImageDraw.Draw(image)
    banana(image, (w * 1.0, h * 0.18), 248, s * 0.92, back, seed=3)
    frond(draw, (w * 1.02, h * 0.62), 285, s * 0.72, back, droop=-0.2)
    monstera(image, (w * 0.97, h * 0.0), 222, s * 0.6, middle, seed=5)
    frond(draw, (w * 1.0, -h * 0.02), 198, s * 0.82, front, droop=0.32)
    monstera(image, (w * 1.03, h * 0.66), 262, s * 0.36, front, seed=8)
    image = image.resize((width, height), Image.LANCZOS)
    return image.transpose(Image.ROTATE_180) if mirror else image
