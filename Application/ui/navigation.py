"""Screen frame and navigation: header, glass tab bar, scrolling with 'More below' hints and blurred edges."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import flet as ft

import Testing
from ui.sheets import GEORGIAN_CITIES, location_sheet, settings_sheet
from ui.theme import (
    BAND,
    CANVAS,
    CARD,
    EDGE,
    FAINT,
    FOREST,
    MUTED,
    NAV_HEIGHT,
    NAV_SPACE,
    PAGE_PADDING,
    font_for,
)
from ui.widgets import display, pill, test_tag, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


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
        pill = ft.Container(
            ft.Row([self.label, self.arrow], spacing=6, tight=True),
            bgcolor=BAND, border_radius=999,
            padding=ft.Padding.only(left=14, right=12, top=7, bottom=7),
            shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 3), color=ft.Colors.with_opacity(0.28, "#000000")),
            on_click=self.scroll_down, ink=True,
        )
        # The tab bar rises by the phone's bottom bar (gesture or buttons); the pill rises with it
        self.control = ft.Container(
            ft.SafeArea(pill, avoid_intrusions_top=False, avoid_intrusions_left=False, avoid_intrusions_right=False),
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
    # Room for the phone's bottom bar too, which also lifts the tab bar: the last card stays clear of it
    controls.append(ft.SafeArea(ft.Container(height=0), avoid_intrusions_top=False,
                                avoid_intrusions_left=False, avoid_intrusions_right=False))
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
