"""Fires screen: the satellite map (Georgia's fires, big fires worldwide, satellites) and the list of fires."""

from __future__ import annotations

import asyncio
import math
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import flet as ft
import flet_map as fm

from core.fire_marks import COLORS as FIRE_COLORS
from core.fire_marks import fire_mark
from core.nasa_firms import DAYS as FIRE_DAYS
from core.nasa_firms import look_up_address, place_name
from core.briefing import distance_km
from core.orbits import position, track
import Testing
from ui import geo
from ui.geo import GEORGIA_TZ, MAP_BG
from ui.theme import CARD, DANGER_COLORS, FAINT, FONT, INK, LINE, MUTED, PANEL, font_for
from ui.widgets import card, display, icon_badge, primary_button, text, title

if TYPE_CHECKING:  # for type hints only; importing at run time would be circular
    from app import App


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


SIZE_TEXT = {"small": "#A87C00", "medium": "#D9630B", "large": "#C62828"}  # size words, dark enough to read
FACTORY = "#475569"


def left(value: str = "", **kwargs) -> ft.Text:
    return text(value, text_align=ft.TextAlign.LEFT, **kwargs)


def fire_place(app: App, fire: dict) -> str:
    """The fire's place name, or a short note while it is still being looked up."""
    address = fire.get("address")
    return app.t("fires.naming") if address is None else place_name(address)


def fire_sheet(app: App, group: dict) -> ft.BottomSheet:
    """Details of one fire (or factory heat): when, how big, how far, and a link to the map."""
    t, fire = app.t, group["fire"]
    lat, lon = float(fire["latitude"]), float(fire["longitude"])
    place = fire_place(app, fire)
    km = distance_km(app.place["lat"], app.place["lon"], lat, lon)

    def row(label: str, value: str, color: str = INK) -> ft.Control:
        return ft.Container(
            ft.Row([ft.Container(left(label, size=15, color=MUTED), expand=True),
                    text(value, size=15, color=color, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.RIGHT)],
                   spacing=12),
            padding=ft.Padding.symmetric(vertical=10), border=ft.Border.only(bottom=ft.BorderSide(1, LINE)),
        )

    seen = row(t("fire.seen"), app.when(detected_at(fire)))
    distance = row(t("fire.from", city=app.city_name()), t("fire.km", km=f"{km:.0f}"))
    if group.get("industrial"):
        info = group["industrial"]
        site = info["site"]["ka" if app.lang == "ka" else "en"]
        body = [
            ft.Container(
                ft.Column([left(t("fire.factory_title"), size=15.5, weight=ft.FontWeight.W_700),
                           left(t("fire.factory_text", site=site, days=info["days"]), size=14, color=MUTED)],
                          spacing=4),
                bgcolor=PANEL, border_radius=12, padding=14,
            ),
            seen, distance,
        ]
    else:
        mark = fire_mark_of(group)
        size = t(f"fires.level.{mark['level']}")
        count = group.get("count", 1)
        size_line = t("fire.size_once", size=size) if count == 1 else t("fire.size_many", size=size, count=count)
        power = group.get("frp_max", float(fire["frp"]))
        body = [seen, row(t("fire.size"), size_line, SIZE_TEXT[mark["level"]]), distance,
                row(t("fire.power"), t("fire.mw", power=f"{power:.1f}"), FAINT)]
    open_map = primary_button(t("fires.open_map"), None, icon=ft.CupertinoIcons.MAP)
    open_map.url = f"https://www.google.com/maps?q={lat},{lon}"
    address = fire.get("address") or {}
    region = address.get("state") or address.get("region") or ""
    if region and region in place:  # the place name already ends with its region
        region = ""
    heading = ft.Row(
        [ft.Column([display(place, size=26 if app.lang == "en" else 22, text_align=ft.TextAlign.LEFT),
                    left(region, size=14, color=MUTED, visible=bool(region))], spacing=0, expand=True),
         ft.IconButton(ft.CupertinoIcons.XMARK, icon_color=INK, tooltip=t("close"),
                       on_click=lambda e: app.page.pop_dialog())],
        vertical_alignment=ft.CrossAxisAlignment.START,
    )
    return ft.BottomSheet(
        bgcolor="#F4F7F3", show_drag_handle=True, scrollable=True,
        content=ft.Container(
            ft.Column([heading, ft.Column(body, spacing=0), ft.Container(height=8), open_map],
                      spacing=8, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.only(left=20, right=12, bottom=28),
        ),
    )


def fire_row(app: App, group: dict) -> ft.Control:
    """One line of the list: the place, when it was seen and how big it is. Tap for details."""
    t, fire = app.t, group["fire"]
    when = app.when(detected_at(fire))
    if group.get("industrial"):
        icon = ft.Icon(ft.Icons.FACTORY_OUTLINED, color=FACTORY, size=21)
        badge, line = icon_badge(icon, "#E2E8F0"), f"{t('fires.factory_row')} · {when}"
    else:
        mark = fire_mark_of(group)
        icon = ft.Icon(ft.CupertinoIcons.FLAME_FILL, color=mark["color"], size=21)
        badge = icon_badge(icon, ft.Colors.with_opacity(0.16, mark["color"]))
        size = t(f"fires.level.{mark['level']}")
        line = f"{when} · {size}"
    return card(
        ft.Row(
            [badge,
             ft.Column([left(fire_place(app, fire), size=16, weight=ft.FontWeight.W_600),
                        left(line, size=14, color=MUTED)], spacing=2, expand=True),
             ft.Icon(ft.CupertinoIcons.CHEVRON_RIGHT, color=FAINT, size=16)],
            spacing=14,
        ),
        on_click=lambda e: app.page.show_dialog(fire_sheet(app, group)),
        ink=True,
        padding=ft.Padding.only(left=14, right=12, top=12, bottom=12),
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


GEORGIA_CENTRE = fm.MapLatitudeLongitude(42.2, 43.4)
GEORGIA_ZOOM = 5.75  # all of Georgia fits the map box
SATELLITE_LINE = "#9CC9FF"
INDUSTRIAL_GREY = "#9CA3AF"
# Free satellite photos of the Earth with country borders and place names on top (Esri)
IMAGERY_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
LABELS_URL = ("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/"
              "World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}")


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
        self.height = geo.MAP_HEIGHT + 110  # taller than Georgia alone, so the world fits when zoomed out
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
        # Stops before the zoom buttons, so a long label (Georgian) wraps instead of running under them
        caption = ft.Container(
            self.caption, left=10, right=62, top=10, bgcolor=ft.Colors.with_opacity(0.45, "#000000"),
            border_radius=8, padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        )
        self.tip = ft.Container(visible=False, left=10, right=62, bottom=26)
        # Credit line on the map's bottom edge (the map's own one moves up on phones with a gesture bar)
        credit = ft.Container(
            ft.Text("Imagery © Esri, Maxar, Earthstar · Fires: NASA FIRMS", size=9,
                    color=ft.Colors.with_opacity(0.9, CARD), font_family=FONT),
            right=0, bottom=0, bgcolor=ft.Colors.with_opacity(0.4, "#000000"),
            border_radius=ft.BorderRadius.only(top_left=6),
            padding=ft.Padding.symmetric(horizontal=6, vertical=2),
        )
        self.control = ft.Container(
            ft.Stack([self.map, caption, buttons, credit, self.tip], expand=True),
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
            place = fire_place(app, fire)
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
    """The Fires tab: one line that answers "are there fires?", the satellite map, then the list."""

    def __init__(self, app: App):
        self.app = app
        t = app.t
        self.fire_map = FireMap(app)  # satellite map: Georgia first, the whole world when zoomed out
        self.summary = display("", size=26 if app.lang == "en" else 20, weight=ft.FontWeight.W_600,
                               text_align=ft.TextAlign.LEFT)
        self.world_line = text("", size=13, color=MUTED, text_align=ft.TextAlign.LEFT)
        self.updated = text("", size=12, color=FAINT, text_align=ft.TextAlign.LEFT)
        self.status = text("", size=14.5, color=MUTED, text_align=ft.TextAlign.LEFT)
        self.list = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.empty = card(
            ft.Column([text(t("fires.empty_title"), size=16, weight=ft.FontWeight.W_700, text_align=ft.TextAlign.LEFT),
                       text(t("fires.empty"), size=14, color=MUTED, text_align=ft.TextAlign.LEFT)], spacing=4),
            bgcolor="#F0FAF4", visible=False,
        )
        self.refresh = ft.IconButton(
            ft.CupertinoIcons.ARROW_CLOCKWISE, icon_color=MUTED, icon_size=20, tooltip=t("fires.check_again"),
            on_click=lambda e: app.page.run_task(app.load_fires),
        )
        page_title = title(t("fires.title"), app.lang)
        page_title.text_align = ft.TextAlign.LEFT
        self.control = ft.Column(
            [
                ft.Row([ft.Container(page_title, expand=True), self.refresh]),
                ft.Column([self.summary, self.world_line, self.status], spacing=2),
                card(
                    ft.Column([self.fire_map.control,
                               ft.Container(map_legend(app), padding=ft.Padding.symmetric(horizontal=10, vertical=10))],
                              spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    padding=0, bgcolor=MAP_BG, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                ),
                self.updated,
                self.empty,
                self.list,
            ],
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def render(self):
        app, t, fires = self.app, self.app.t, self.app.fires
        groups = real_fires(fires["groups"])
        status = fires["status"]
        self.refresh.disabled = status in ("loading", "checking")
        self.fire_map.render()
        newest = lambda gs: sorted(gs, key=lambda g: detected_at(g["fire"]), reverse=True)  # noqa: E731
        self.list.controls = [fire_row(app, g) for g in newest(groups) + newest(industrial_spots(fires["groups"]))]

        checked = fires.get("checked")
        self.updated.value = t("fires.source", days=FIRE_DAYS) + (f" · {checked:%H:%M}" if checked else "")
        world = [g for g in app.world["groups"] if not g["industrial"]]
        self.world_line.visible = app.world["status"] == "done"
        self.world_line.value = t("fires.world_line", count=f"{len(world):,}")

        # The answer in one line: red when there are fires, green when there are none
        known = status == "done" or groups
        self.summary.visible = bool(known)
        if groups:
            key = "fires.summary_one" if len(groups) == 1 else "fires.summary_many"
            self.summary.value, self.summary.color = t(key, count=len(groups), days=FIRE_DAYS), DANGER_COLORS["Very high"][0]
        else:
            self.summary.value, self.summary.color = t("fires.summary_none", days=FIRE_DAYS), DANGER_COLORS["Very low"][0]
        self.empty.visible = status == "done" and not self.list.controls
        messages = {
            "loading": t("fires.getting"),
            "nasa_error": t("fires.nasa_error"),
            "lookup_error": t("fires.lookup_error"),
            "checking": t("fires.checking", count=fires["total"]),
        }
        self.status.value = messages.get(status, "")
        self.status.visible = bool(self.status.value)
