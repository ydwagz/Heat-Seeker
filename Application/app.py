"""The app's state and behaviour: settings, data loading, notifications, navigation."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from datetime import time as clock

import flet as ft

try:  # morning notifications; the app works without them (e.g. an older install)
    import flet_notifications as ftn
except ImportError:
    ftn = None

from core.fire_sim import predict_spread
from core import fwi
from core.heat import fetch_current_weather, fetch_fire_weather
from core.alerts import SHIFT_C, daily_shifts, hourly_series
from core.morning import MORNING_HOUR, morning_advice
from core.nasa_firms import (
    COUNTRY_CODE,
    MIN_DAYS_SEEN,
    PlaceBook,
    cell_of,
    days_seen,
    fetch_fires,
    fetch_history,
    look_up_cells,
    nearby_site,
    where_is,
)
from core.orbits import fetch_tles, saved_tles
from core.world_fires import WORLD_DAYS, big_world_fires
import Testing
from translations import (
    CITY_NAMES,
    COMPASS,
    LANGUAGES,
    MONTHS,
    REGION_NAMES,
    translate,
)
from ui import forest
from ui import web_layout
from ui.ads import NARROW_MAX, layout_for, load_ads, web_frame
from ui.fires import detected_at
from ui.forest import GRID_SIZE
from ui.geo import GEORGIA, GEORGIA_TZ, fit_map, in_georgia
from ui.home import day_icon_name
from ui.loading import LoadingScreen
from ui.pickers import clock_text, hour_value, parse_clock, parse_shift
from ui.sheets import GEORGIAN_CITIES, settings_sheet
from ui.onboarding import Onboarding
from ui.theme import (BAND, CARD, DANGER_COLORS, FIRES, FORECAST, INK, PAGE_PADDING, SIMULATION, TODAY,
                      WINDOW_WIDTH)
from ui.views import Views
from ui.widgets import text, title, to_unit


WEATHER_REFRESH_SECONDS = 15 * 60  # Open-Meteo updates current weather every 15 minutes
NOTIFY_BUTTONS = {"today": TODAY, "forecast": FORECAST, "fires": FIRES}  # the buttons under a notification
NOTIFY_ICON = "ic_stat_heat_seeker"  # android_res/drawable-*/: the app icon as a white silhouette
MORNING_DAYS = 7  # morning messages written ahead: one per forecast day
MORNING_ID = 8000  # notification ids MORNING_ID .. MORNING_ID + 6
ALERT_ID = 8100  # temperature change alerts: ALERT_ID .. ALERT_ID + 4
ALERT_SLOTS = 5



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


class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.lang = "en"
        self.unit = "C"
        name, lat, lon, _ = GEORGIAN_CITIES[0]
        # Built-in cities are stored by English key so their name can be translated;
        # searched places keep the name they were found under.
        self.place = {"key": name, "name": None, "lat": lat, "lon": lon}
        self.screen = TODAY
        self.back_to = TODAY  # the tab the simulation screen goes back to

        self.weather: dict | None = None
        # Fire Weather Index per day: past days (for the moisture codes) + today + 6 forecast days
        self.fire_days: list[dict] | None = None
        self.weather_status = "loading"  # loading | ready | error
        self.prediction: dict | None = None
        self.prediction_status = "waiting"  # waiting | running | ready | error
        self.selected_case = "flammable"  # the simulation opens on the dropped cigarette, as on Today
        self.animating = False
        self.fires = {"status": "loading", "total": 0, "groups": {}}
        # fires status: loading | checking | done | nasa_error | lookup_error
        self.place_book = PlaceBook()  # fire place names looked up before, filled in load_settings

        self._predicting = False
        self._queued = False
        self._loading_fires = False
        self.views: "Views | None" = None
        # The web version: ad spaces from ads.json, and how the browser window is laid out
        self.ads = load_ads() if page.web else {}
        self.layout = layout_for(page.width) if page.web else None
        self.frame: ft.Control | None = None  # the app's own column in the browser
        self.resize_due, self.resize_waiting = 0.0, False
        if page.web:
            page.on_resize = self.on_resize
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
        try:
            self.place_book = PlaceBook(await asyncio.wait_for(self.prefs.get("place_names"), 3))
        except Exception:
            pass  # no saved names: they are looked up again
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

    async def run_onboarding(self):
        """First launch: the three short steps, before anything else is shown."""
        finished = asyncio.Event()
        onboarding = Onboarding(self, finished)
        # On the page itself, not the overlay: the time picker dialog must open on top of it
        self.page.controls.clear()
        self.page.add(self.framed(onboarding.control, with_ads=False))
        onboarding.shown = True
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
        width = self.page.width or WINDOW_WIDTH
        if self.page.web and self.layout[0] == "wide":
            # A browser on a computer: Today's cards sit two side by side (ui/web_layout.py)
            self.content_width = web_layout.column_width(width, self.layout[1])
            forest.SAMPLE_CELL = 26
            return
        if self.page.web:
            width = min(width, NARROW_MAX)  # a phone's browser: the phone layout, full width
        elif self.page.platform and self.page.platform.is_desktop():
            # The PC window is phone-sized, minus its borders; its reported width settles a moment later
            width = min(width, WINDOW_WIDTH - 16)
        width = min(width, 480)
        self.content_width = width - 2 * PAGE_PADDING
        fit_map(self.content_width - 26)
        # The forest window: 10 cells plus the window's own margins and padding
        forest.SAMPLE_CELL = max(18, min(26, int((width - 24 - 32 - 22) / GRID_SIZE)))

    def build(self):
        """(Re)create every screen in the current language and draw the saved data."""
        self.fit_to_screen()
        self.views = Views(self, layout=("wide" if self.layout[0] == "wide" else "banner") if self.page.web else "phone")
        self.page.controls.clear()
        self.page.add(self.framed(self.views.root))
        self.views.show_screen(self.screen)
        self.views.render_all()
        self.page.update()
        self.page.run_task(self.views.today.burn_forever)
        if self.screen == SIMULATION:
            self.page.run_task(self.views.sim.play)

    def framed(self, content: ft.Control, with_ads: bool = True) -> ft.Control:
        """In a browser, place the app in its column, with the ad columns on a wide screen."""
        if not self.page.web:
            return content
        if self.layout[0] == "wide" and with_ads:
            self.frame = None
            return content  # Views built the website layout, ads and all
        self.frame = web_frame(self, content, self.layout, with_ads)
        return self.frame

    def on_resize(self, e: ft.PageResizeEvent):
        """Browser window resized: switch between the side columns and the phone banner when the
        width crosses a breakpoint; on a phone layout, follow the new width."""
        layout = layout_for(e.width)
        if layout == self.layout:
            if layout[0] == "narrow" and self.frame is not None:
                self.frame.controls[0].width = min(e.width, NARROW_MAX)
                self.frame.update()
                return
            if layout[0] == "wide" and self.views is not None:
                # The cards are sized to the window: redraw once the resizing pauses
                self.resize_due = asyncio.get_running_loop().time() + 0.4
                if not self.resize_waiting:
                    self.resize_waiting = True
                    self.page.run_task(self._rebuild_after_resize)
            return
        self.layout = layout
        if self.views is not None:
            self.build()

    async def _rebuild_after_resize(self):
        loop = asyncio.get_running_loop()
        while loop.time() < self.resize_due:
            await asyncio.sleep(self.resize_due - loop.time())
        self.resize_waiting = False
        self.build()

    def go_to(self, index: int):
        if index == SIMULATION and self.screen != SIMULATION:
            self.back_to = self.screen
        self.screen = index
        self.views.show_screen(index)
        self.page.update()
        if index == SIMULATION:
            self.page.run_task(self.views.sim.play)

    def close_simulation(self):
        self.go_to(self.back_to)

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
        self.views.render_all()
        self.page.update()

    # --- Location -------------------------------------------------------------
    def pick_place(self, key: str | None, name: str | None, lat: float, lon: float):
        self.place = {"key": key, "name": name, "lat": lat, "lon": lon}
        self.go_to(TODAY)
        self.views.today.render_fires()  # distances to the fires are from the new place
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
        self.views.render_danger()
        self.loading_step(0.65, "loading.step.weather")
        self.page.update()
        if isinstance(series, Exception):  # live weather is shown, only the fire danger is missing
            self.fire_days, self.prediction = None, None
            self.prediction_status = "error"
            self.views.render_danger()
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
            self.page.run_task(self.views.today.reveal)  # the cards rise in as the loading screen fades
            self.peek(self.screen, delay=1.4)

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
        self.views.render_danger()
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
        self.views.render_danger()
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

    async def post(self, id: int, when: datetime, title: str, body: str, kind: str, picture: str,
                   card: bytes | None = None) -> bool:
        """Hand one notification to the phone; False if notifications are unavailable.

        On the left Android shows the app's sun-and-cloud as a white silhouette (NOTIFY_ICON);
        on the right the weather picture for that day (`picture`, e.g. "weather_rain.png").
        Both are Android resources bundled from android_res/ by the build. Pulled open, it shows
        the weather card (`card`, drawn by ui/notify_card.py), and under it three buttons that open
        Today, Forecast or Fires.
        """
        if card:
            style = ftn.AndroidBigPictureStyle(image=ftn.AndroidBytesBitmap(data=card), content_title=title,
                                               summary_text=body)
        else:
            style = ftn.AndroidBigTextStyle(text=body)  # the whole text, not cut off
        buttons = [ftn.NotificationAction(id=f"open_{tab}", title=self.t(f"tab.{tab}"))
                   for tab in NOTIFY_BUTTONS]
        try:
            await self.notifications.schedule(
                id,
                when=when,  # no time zone: that time on the phone's own clock
                title=title,
                body=body,
                actions=buttons,
                options=ftn.NotificationOptions(
                    android=ftn.AndroidOptions(
                        channel=self.channel(kind),
                        style=style,
                        color=BAND,
                        large_icon=ftn.AndroidDrawableBitmap(name="notify_" + picture.removesuffix(".png")),
                    ),
                ),
            )
            return True
        except Exception:
            return False

    def on_notification_button(self, e):
        """Today, Forecast or Fires pressed under a notification: open that screen. When the
        press started the app, the screens aren't built yet: build() opens it."""
        tab = (e.action_id or "").removeprefix("open_")
        if tab not in NOTIFY_BUTTONS:
            return
        index = NOTIFY_BUTTONS[tab]
        if self.views is None:
            self.screen = index
        else:
            self.go_to(index)

    def card_for(self, day: dict, temp: float, message: str) -> bytes | None:
        """The weather card in a notification, or None if it can't be drawn (no Pillow)."""
        try:
            from ui.notify_card import Card, draw_card
        except ImportError:
            return None
        t, unit = self.t, self.unit
        hours = [h for h in day.get("hours") or [] if h is not None]
        high = day.get("tmax") if day.get("tmax") is not None else (max(hours) if hours else None)
        low = min(hours) if hours else None
        picture = day_icon_name(day)
        level = day["fwi"].danger
        degrees = lambda c: f"{to_unit(c, unit):.0f}°"  # noqa: E731
        try:
            return draw_card(Card(
                place=self.city_name(),
                temp=f"{to_unit(temp, unit):.0f}",
                unit=f"°{unit}",
                picture=picture,
                condition=t(f"sky.{picture.removesuffix('.png')}"),
                temp_range=f"{degrees(high)} ~ {degrees(low)}" if high is not None and low is not None else "",
                danger_label=t("card.danger"),
                danger_word=t(f"danger.{level}"),
                danger_colors=DANGER_COLORS[level],
                message=message,
            ))
        except Exception:
            return None  # a card that can't be drawn never stops the message itself

    def morning_text(self, day: dict) -> tuple[str, str, float, str]:
        """Title and text of one morning's message, and for its card the temperature at that
        hour and the advice."""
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
        return t("morning.title", city=self.city_name()), body, temp, t(f"morning.advice.{advice}")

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
            title, body, temp, advice = self.morning_text(day)
            card = await asyncio.to_thread(self.card_for, day, temp, advice)
            if not await self.post(MORNING_ID + i, when, title, body, "morning", day_icon_name(day), card):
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
        days = {d["date"]: d for d in self.fire_days}
        shifts = daily_shifts(series, local_now, shift_c=self.alert_shift)
        for i, (when, shift) in enumerate((s["when"], s) for s in shifts[:ALERT_SLOTS]):
            title, body = self.alert_text(shift)
            day = days.get(f"{shift['date']:%Y-%m-%d}")
            picture = day_icon_name(day) if day else "weather_sun.png"
            card = await asyncio.to_thread(self.card_for, day, shift["temp"], body) if day else None
            if not await self.post(ALERT_ID + i, when, title, body, "alert", picture, card):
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
            if not self.views or self.screen != FIRES:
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
        cells: dict[tuple[float, float], list[dict]] = {}
        for fire in detections:
            cells.setdefault(cell_of(fire), []).append(fire)
        history: dict[str, list[dict]] = {}  # earlier detections around each industrial site
        book, lang = self.place_book, self.lang
        unnamed = set()  # shown already, its place name still coming
        to_ask = []  # (cell, lat, lon): OpenStreetMap still has to name it, or say if it's in Georgia
        for cell, fires in cells.items():
            first = fires[0]
            # Test fires carry their address; real ones may have been named on an earlier launch
            known = first["address"] if "address" in first else book.get(cell, lang)
            place = where_is(float(first["latitude"]), float(first["longitude"]), GEORGIA["outline"])
            if place == "outside":
                continue  # clearly in a neighbouring country: no need to ask
            if known is not None:
                if known.get("country_code") == COUNTRY_CODE:
                    await self._add_fires(cell, fires, known, detections, history)
            elif place == "inside":
                await self._add_fires(cell, fires, None, detections, history)  # on the map now, named later
                unnamed.add(cell)
                to_ask.append((cell, first["latitude"], first["longitude"]))
            else:
                to_ask.append((cell, first["latitude"], first["longitude"]))  # border zone: shown once confirmed
        self._render_fires()

        groups = self.fires["groups"]
        located = look_up_cells(to_ask, lang, book)
        while True:
            try:
                answer = await asyncio.to_thread(next, located, None)
            except Exception:
                for cell in unnamed:  # no name after all: shown as "Georgia"
                    for fire in cells[cell]:
                        fire["address"] = {}
                self.fires["status"] = "lookup_error"
                self._render_fires()
                await self._save_place_names()
                return
            if answer is None:
                break
            cell, address = answer
            in_georgia_now = address.get("country_code") == COUNTRY_CODE
            if cell in unnamed:
                unnamed.discard(cell)
                if in_georgia_now or "country_code" not in address:
                    for fire in cells[cell]:
                        fire["address"] = address
                else:
                    groups.pop(cell, None)  # the outline was wrong about this one
            elif in_georgia_now:
                await self._add_fires(cell, cells[cell], address, detections, history)
            self._render_fires()
        self.fires["status"] = "done"
        self.fires["checked"] = datetime.now(GEORGIA_TZ)
        self._render_fires()
        await self._save_place_names()

    async def _add_fires(self, cell, fires: list[dict], address: dict | None, detections: list[dict],
                         history: dict):
        """Put one cell's detections on the map and in the list as one fire. `address` None: the
        place name is still being looked up."""
        for fire in fires:
            fire["address"] = address
        newest = max(fires, key=detected_at)
        industrial = await self._industrial_heat(newest, detections, history)
        self.fires["groups"][cell] = {"fire": newest, "count": len(fires), "industrial": industrial,
                                      "frp_max": max(float(fire["frp"]) for fire in fires)}

    async def _save_place_names(self):
        if self.place_book.changed:
            await self.save_setting("place_names", self.place_book.dumps())
            self.place_book.changed = False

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
        self.views.today.render_fires()
        self.page.update()


    async def pulse_forever(self):
        """A thin ring in each dot's colour grows out of it and fades, every couple of seconds, on
        the map of whichever screen is open (Fires, or the small map on Today). Small and slow on
        purpose: it shows the fires are live, it doesn't make a field fire look like a disaster.
        On Today the "Live" dot breathes in the same rhythm."""
        grow = ft.Animation(duration=1600, curve=ft.AnimationCurve.EASE_OUT)
        reset = ft.Animation(duration=0)
        while True:
            views = self.views
            if views is None or self.screen not in (TODAY, FIRES):
                await asyncio.sleep(0.5)
                continue
            rings = views.fires.fire_map.rings if self.screen == FIRES else views.today.mini_map.rings
            dot = views.today.live_dot if self.screen == TODAY else None
            for ring in rings:
                ring.animate_scale = ring.animate_opacity = reset
                ring.scale, ring.opacity = 1.0, 0.7
            if dot is not None:
                dot.opacity = 1.0
            self.page.update()
            await asyncio.sleep(0.05)
            for ring in rings:
                ring.animate_scale = ring.animate_opacity = grow
                ring.scale, ring.opacity = 2.2, 0.0
            if dot is not None:
                dot.opacity = 0.25
            self.page.update()
            await asyncio.sleep(2.2)
