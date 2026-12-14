"""Small building blocks: text styles, cards, pills, buttons, inputs."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import flet as ft

from ui.theme import (
    CARD,
    DANGER_COLORS,
    DISPLAY,
    FONT,
    FOREST,
    GEORGIAN,
    INK,
    LINE,
    MINT,
    MUTED,
    _WEIGHT_SUFFIX,
    font_for,
    georgian_for,
)

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App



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


def to_unit(celsius: float, unit: str) -> float:
    return celsius * 9 / 5 + 32 if unit == "F" else celsius


def test_tag(app: App) -> ft.Control:
    """Amber pill shown while Testing.TESTING is on, so test values aren't mistaken for live data."""
    return ft.Container(
        text(app.t("test.tag"), size=11, color="#92400E", weight=ft.FontWeight.W_600),
        bgcolor="#FEF3C7",
        border_radius=999,
        padding=ft.Padding.symmetric(horizontal=8, vertical=3),
        tooltip=app.t("test.tooltip"),
    )


def tint_by_danger(box: ft.Container, level: str | None):
    """Give a card the soft colour of a danger level (white while there is none)."""
    if level is None:
        box.bgcolor, box.border = CARD, ft.Border.all(1, LINE)
    else:
        color, tint = DANGER_COLORS[level]
        box.bgcolor, box.border = tint, ft.Border.all(1.5, ft.Colors.with_opacity(0.45, color))


def jungle(size: float, bottom: float = 0) -> list[ft.Control]:
    """Jungle leaves reaching in from the top-right and bottom-left corners, behind a screen's
    cards (drawn by scripts/draw_jungle.py). `bottom`: how far up the lower leaves sit, to stay
    clear of a tab bar. Pale sage, so text over them stays easy to read."""
    tuck = size * 0.2  # part of each picture past the edge, so the leaves look cut off by it
    return [
        ft.Image(src="/jungle/top_right.png", width=size, height=size, fit=ft.BoxFit.CONTAIN,
                 right=-tuck, top=-tuck * 0.6),
        ft.Image(src="/jungle/bottom_left.png", width=size, height=size, fit=ft.BoxFit.CONTAIN,
                 left=-tuck, bottom=bottom - tuck * 0.6),
    ]


def with_jungle(content: ft.Control, size: float, bottom: float = 0) -> ft.Stack:
    """`content` filling a Stack, with the jungle leaves behind it."""
    return ft.Stack([*jungle(size, bottom), ft.Container(content, left=0, top=0, right=0, bottom=0)],
                    expand=True, clip_behavior=ft.ClipBehavior.HARD_EDGE)


def band_leaves(size: float, right: float, top: float) -> ft.Image:
    """Jungle leaves in the green header band, a shade lighter than the band."""
    return ft.Image(src="/jungle/band.png", width=size, height=size, fit=ft.BoxFit.CONTAIN, right=right, top=top)
