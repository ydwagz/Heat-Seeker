"""The web version on a computer: a website layout instead of a phone in the middle.

- One green bar across the top: logo, the three tabs, the place and Settings.
- The screens use the width: Today's cards two by two, Forecast's gauge beside the week,
  Fires' big map beside the list.
- A narrow ad gutter at each edge of the window, under the top bar, that stays put while the
  page scrolls.
Phones (and windows under 900 px) keep the phone layout with the banner above the tabs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from ui.ads import COLUMN_HEIGHT, ad_space
from ui.theme import BAND, CANVAS, CARD, FIRES, FORECAST, PAGE_PADDING, TODAY, font_for
from ui.widgets import band_leaves, text, with_jungle

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App
    from ui.views import Views

MAX_CONTENT = 1240  # the screens stop growing here, so lines and cards don't stretch too far
GUTTER_PAD = 16  # space on each side of an ad
GAP = 16  # between cards side by side
TOP_BAR_HEIGHT = 64
MAP_HEIGHT = 560  # the satellite map on the Fires screen


def gutter_width(rail: int) -> int:
    return rail + 2 * GUTTER_PAD


def content_width(page_width: float, rail: int) -> float:
    """Width of the screens between the two ad gutters, padding included."""
    return min(page_width - 2 * gutter_width(rail), MAX_CONTENT)


def column_width(page_width: float, rail: int) -> float:
    """Width of one card in a two-column row."""
    return (content_width(page_width, rail) - 2 * PAGE_PADDING - GAP) / 2


class TopTabs:
    """Today, Forecast and Fires as links in the top bar; the open one is bold and underlined."""

    ITEMS = [(TODAY, "tab.today"), (FORECAST, "tab.forecast"), (FIRES, "tab.fires")]

    def __init__(self, app: App):
        self.labels, self.tabs, items = [], [], []
        for index, key in self.ITEMS:
            label = text(app.t(key), size=16, color=CARD)
            tab = ft.Container(
                label, height=TOP_BAR_HEIGHT, alignment=ft.Alignment.CENTER,
                padding=ft.Padding.symmetric(horizontal=14),
                border=ft.Border.only(bottom=ft.BorderSide(3, ft.Colors.TRANSPARENT)),
                ink=True, on_click=lambda e, i=index: app.go_to(i),
            )
            self.labels.append(label)
            self.tabs.append(tab)
        self.control = ft.Row(self.tabs, spacing=4, tight=True)

    def select(self, index: int):
        for i, (tab, _) in enumerate(self.ITEMS):
            active = tab == index
            weight = ft.FontWeight.W_700 if active else ft.FontWeight.W_500
            self.labels[i].weight, self.labels[i].font_family = weight, font_for(weight)
            self.labels[i].opacity = 1.0 if active else 0.8
            self.tabs[i].border = ft.Border.only(bottom=ft.BorderSide(3, CARD if active else ft.Colors.TRANSPARENT))


def top_bar(views: Views) -> ft.Container:
    header = views.header
    row = ft.Container(
        ft.Row(
            [header.brand, ft.Container(width=24), views.top_tabs.control, ft.Container(expand=True),
             header.location, header.gear],
            spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.only(left=PAGE_PADDING, right=12), left=0, top=0, right=0, bottom=0,
    )
    leaves = [band_leaves(340, right=120, top=-150), band_leaves(260, right=-60, top=-110)]
    return ft.Container(ft.Stack([*leaves, row]), bgcolor=BAND, height=TOP_BAR_HEIGHT,
                        clip_behavior=ft.ClipBehavior.HARD_EDGE)


def pair(left: ft.Control, right: ft.Control) -> ft.Row:
    """Two cards side by side, each half the width, tops aligned."""
    return ft.Row([ft.Container(left, expand=True), ft.Container(right, expand=True)],
                  spacing=GAP, vertical_alignment=ft.CrossAxisAlignment.START)


def arrange(views: Views):
    """Lay the three tabs out across the width. The cards are the phone's own, just rearranged."""
    today, forecast, fires = views.today, views.forecast, views.fires
    forest_door, fires_door, week_door, heat, weather = today.rising
    today.control = ft.Column(
        [pair(today.verdict, forest_door), pair(fires_door, week_door),
         pair(heat, ft.Column([weather], horizontal_alignment=ft.CrossAxisAlignment.STRETCH))],
        spacing=GAP, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    title, panel, week, check = forecast.control.controls
    forecast.control = ft.Column(
        [title, pair(panel, ft.Column([week, check], spacing=GAP, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))],
        spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    title_row, summary, map_card, updated, empty, fire_list = fires.control.controls
    fires.fire_map.control.height = MAP_HEIGHT
    side = ft.Column([updated, empty, fire_list], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    fires.control = ft.Column(
        [title_row, summary,
         ft.Row([ft.Container(map_card, expand=3), ft.Container(side, expand=2)],
                spacing=GAP + 4, vertical_alignment=ft.CrossAxisAlignment.START)],
        spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )


def centred(control: ft.Control, width: float) -> ft.Row:
    return ft.Row([ft.Container(control, width=width)], alignment=ft.MainAxisAlignment.CENTER, spacing=0)


def root(app: App, views: Views, rail: int) -> ft.Column:
    """Top bar, then: ad gutter, the screens (centred, at most MAX_CONTENT), ad gutter."""
    width = content_width(app.page.width, rail)

    def gutter(slot: str) -> ft.Container:
        return ft.Container(ad_space(app, slot, rail, COLUMN_HEIGHT), width=gutter_width(rail),
                            alignment=ft.Alignment.TOP_CENTER, padding=ft.Padding.only(top=GUTTER_PAD),
                            clip_behavior=ft.ClipBehavior.HARD_EDGE)

    screens = ft.Row([ft.Container(views.switcher, width=width)], alignment=ft.MainAxisAlignment.CENTER,
                     spacing=0, expand=True, vertical_alignment=ft.CrossAxisAlignment.STRETCH)
    body = ft.Row([gutter("left"), screens, gutter("right")], spacing=0, expand=True,
                  vertical_alignment=ft.CrossAxisAlignment.STRETCH)
    # The jungle grows behind the whole page, around the ads too
    return ft.Column([top_bar(views), ft.Container(with_jungle(body, 560), expand=True, bgcolor=CANVAS)],
                     spacing=0, expand=True)
