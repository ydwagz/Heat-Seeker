"""Ad spaces of the web version: a column on each side of the app on a computer, a thin banner
above the tabs on a phone. An empty space offers itself for rent; renting doesn't work yet.

Which ad each space shows is set in Application/ads.json. Ads are always marked "Ad" and never
use the fire danger colours, so nobody mistakes one for a warning.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import flet as ft

from ui.theme import APP_DIR, CANVAS, CARD, FAINT, FOREST, INK, LINE, MUTED, PANEL, font_for
from ui.widgets import display, input_field, primary_button, rich, text, title

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App

ADS_FILE = APP_DIR / "ads.json"
SLOTS = ("left", "right", "banner")
WIDE, MEDIUM = 1280, 900  # browser widths for 160 px ad gutters, 120 px gutters, else the phone banner
FRAME_WIDTH = 430  # the app in the middle of a wide window
NARROW_MAX = 480  # the app on a phone or tablet: full width up to this
COLUMN_HEIGHT = 600
BANNER_HEIGHT = 56  # the banner strip above the tabs
BANNER_SIZE = (320, 50)  # the picture inside it


def layout_for(width: float | None) -> tuple[str, int]:
    """("wide", ad width) for the website layout on a computer, else ("narrow", 0) for the phone
    layout with the banner. The ads are standard skyscrapers: 160 x 600, or 120 x 600."""
    width = width or 0
    if width >= WIDE:
        return "wide", 160
    if width >= MEDIUM:
        return "wide", 120
    return "narrow", 0


def load_ads(path: Path = ADS_FILE) -> dict[str, dict]:
    """{space: {"image": ..., "link": ...}} for the spaces that have an ad. A missing or broken
    file means every space shows "Your ad here"."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    ads = {}
    for slot in SLOTS:
        entry = data.get(slot)
        if isinstance(entry, dict) and isinstance(entry.get("image"), str) and entry["image"]:
            link = entry.get("link")
            ads[slot] = {"image": entry["image"], "link": link if isinstance(link, str) and link else None}
    return ads


def ad_label(app: App) -> ft.Container:
    """The small "Ad" mark every space carries."""
    return ft.Container(
        text(app.t("ads.label"), size=11, color=FAINT, weight=ft.FontWeight.W_600),
        bgcolor=CARD, border=ft.Border.all(1, LINE), border_radius=4,
        padding=ft.Padding.symmetric(horizontal=5, vertical=1),
    )


def size_text(width: int, height: int) -> str:
    return f"{width}\u00a0×\u00a0{height}"  # never split over two lines


def booked(app: App, slot: str, width: int, height: int) -> ft.Control:
    """A space with an ad in it: the picture, and its link on a tap."""
    ad = app.ads[slot]
    link = ad["link"]
    picture = ft.Image(src=ad["image"], width=width, height=height, fit=ft.BoxFit.COVER)
    return ft.Container(
        ft.Stack([picture, ft.Container(ad_label(app), top=6, left=6)], width=width, height=height),
        width=width, height=height, border_radius=8, clip_behavior=ft.ClipBehavior.HARD_EDGE,
        border=ft.Border.all(1, LINE), tooltip=link,
        on_click=(lambda e: app.page.run_task(app.page.launch_url, link)) if link else None,
    )


def rent_button(app: App, slot: str, width: int, height: int, size: int = 15, key: str = "ads.rent") -> ft.TextButton:
    return ft.TextButton(
        content=text(app.t(key), size=size, color=FOREST, weight=ft.FontWeight.W_600),
        on_click=lambda e: app.page.show_dialog(rent_sheet(app, slot, width, height)),
        style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=12, vertical=12)),
    )


def ad_space(app: App, slot: str, width: int, height: int = COLUMN_HEIGHT) -> ft.Control:
    """A side column space: the ad, or the "for rent" placeholder."""
    if slot in app.ads:
        return booked(app, slot, width, height)
    # Type and padding shrink with the space, so words never break in the middle; Georgian words
    # are longer, so they get a size smaller again
    georgian = app.lang == "ka"
    if width >= 200:
        big, small, button, padding, key = 30, 14, 15, 14, "ads.rent"
    elif width >= 150:
        big, small, button, padding, key = (20, 12, 13, 10, "ads.rent_banner") if georgian else (24, 13, 14, 12, "ads.rent")
    else:
        big, small, button, padding, key = (17, 11.5, 13, 6, "ads.rent_banner") if georgian else (20, 12, 13, 8, "ads.rent")
    body = ft.Column(
        [
            display(app.t("ads.yours"), size=big, color=INK),
            text(size_text(width, height), size=12.5, color=FAINT),
            ft.Container(height=6),
            text(app.t("ads.audience_short"), size=small, color=MUTED),
            ft.Container(height=4),
            rent_button(app, slot, width, height, size=button, key=key),
        ],
        spacing=4, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    return ft.Container(
        ft.Stack([ft.Container(body, alignment=ft.Alignment.CENTER, padding=padding, left=0, right=0, top=0, bottom=0),
                  ft.Container(ad_label(app), top=8, left=8)]),
        width=width, height=height, bgcolor=PANEL, border=ft.Border.all(1, LINE), border_radius=8,
    )


def banner(app: App) -> ft.Container:
    """The phone banner: one strip just above the tabs."""
    width, height = BANNER_SIZE
    if "banner" in app.ads:
        inner = ft.Container(booked(app, "banner", width, height), alignment=ft.Alignment.CENTER)
    else:
        inner = ft.Row(
            [
                ad_label(app),
                ft.Container(text(app.t("ads.yours"), size=14, color=INK, weight=ft.FontWeight.W_600,
                                  text_align=ft.TextAlign.LEFT, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                             expand=True),
                rent_button(app, "banner", width, height, size=14, key="ads.rent_banner"),
            ],
            spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    return ft.Container(
        inner, height=BANNER_HEIGHT, bgcolor=PANEL,
        border=ft.Border.only(top=ft.BorderSide(1, LINE)),
        padding=ft.Padding.only(left=14, right=4),
    )


def web_frame(app: App, content: ft.Control, layout: tuple[str, int], with_ads: bool = True) -> ft.Row:
    """The app in the middle of the browser: phone-wide with ad columns on a computer,
    full width (up to NARROW_MAX) on a phone."""
    kind, column = layout
    if kind == "narrow":
        width = min(app.page.width or NARROW_MAX, NARROW_MAX)
        middle = ft.Container(content, width=width)
        return ft.Row([middle], alignment=ft.MainAxisAlignment.CENTER, spacing=0, expand=True,
                      vertical_alignment=ft.CrossAxisAlignment.STRETCH)
    middle = ft.Container(content, width=FRAME_WIDTH, border=ft.Border.symmetric(vertical=ft.BorderSide(1, LINE)))

    def side(slot: str) -> ft.Container:
        return ft.Container(ad_space(app, slot, column) if with_ads else None,
                            width=column + 48, alignment=ft.Alignment.CENTER)

    return ft.Row([side("left"), middle, side("right")], alignment=ft.MainAxisAlignment.CENTER, spacing=0,
                  expand=True, vertical_alignment=ft.CrossAxisAlignment.STRETCH)


def rent_sheet(app: App, slot: str, width: int, height: int) -> ft.BottomSheet:
    """Ask to rent a space. Nothing is sent yet: pressing Send says so."""
    t = app.t
    fields = [
        input_field(t("ads.name"), width=320),
        input_field(t("ads.business"), width=320),
        input_field(t("ads.email"), width=320, keyboard_type=ft.KeyboardType.EMAIL),
        input_field(t("ads.message"), width=320, multiline=True, min_lines=3, max_lines=5),
    ]
    note = text(t("ads.not_yet"), size=14, color=MUTED, visible=False)

    def send(e):
        button.visible = False
        note.visible = True
        sheet.update()

    button = primary_button(t("ads.send"), send)
    spot = ft.Text(spans=rich(t("ads.spot", slot=t(f"ads.slot.{slot}"), size=size_text(width, height)), INK),
                   size=14, color=MUTED, text_align=ft.TextAlign.CENTER,
                   font_family=font_for(None))
    sheet = ft.BottomSheet(
        bgcolor=CANVAS,
        show_drag_handle=True,
        scrollable=True,
        content=ft.Container(
            padding=ft.Padding.only(left=20, right=20, bottom=28),
            content=ft.Column(
                [
                    title(t("ads.sheet_title"), app.lang),
                    text(t("ads.sheet_intro"), size=15, color=MUTED),
                    spot,
                    ft.Container(height=4),
                    *fields,
                    ft.Container(height=4),
                    button,
                    note,
                ],
                spacing=10, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )
    return sheet
