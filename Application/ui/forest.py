"""The 10x10 forest of the fire simulation: cells, symbols and legend."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

from core.fire_sim import (
    ASH,
    FIRE,
    FLAMMABLE,
    GLASS,
    SCENARIOS,
    TREE,
)
from ui.theme import BURNED, BURNING, CASE_ICONS, MUTED, TREE_SHADES
from ui.widgets import image, text

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


GRID_SIZE = 10
STEP_SECONDS = 0.25  # pause between fire spread steps in the Predict fire animation
SAMPLE_CELL = 26  # px per cell in the prediction forest
CASE_OBJECTS = {key: obj for key, _, obj in SCENARIOS}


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
