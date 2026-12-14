"""Heat Seeker: heat and wildfire risk for Georgia. Start the app with `python main.py`."""

import flet as ft

try:  # morning notifications; the app works without them (e.g. an older install)
    import flet_notifications as ftn
except ImportError:
    ftn = None

from app import App, NOTIFY_ICON
from ui.theme import (
    APP_ICON,
    CANVAS,
    CARD,
    FONT,
    FONT_FILES,
    FOREST,
    INK,
    LINE,
    MUTED,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


async def center_window(page: ft.Page):
    try:
        await page.window.center()
    except Exception:
        pass  # centring is only cosmetic; never let it surface as an error


async def main(page: ft.Page):
    page.title = "Heat Seeker"
    page.padding = 0
    page.spacing = 0
    page.bgcolor = CANVAS
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(
        font_family=FONT,
        scaffold_bgcolor=CANVAS,
        color_scheme=ft.ColorScheme(
            primary=FOREST,
            on_primary=CARD,
            surface=CANVAS,
            on_surface=INK,
            on_surface_variant=MUTED,
            outline=LINE,
            outline_variant=LINE,
        ),
        system_overlay_style=ft.SystemOverlayStyle(
            status_bar_color=ft.Colors.TRANSPARENT,
            status_bar_icon_brightness=ft.Brightness.LIGHT,  # white clock and battery on the green band
            system_navigation_bar_color=CARD,
            system_navigation_bar_icon_brightness=ft.Brightness.DARK,
        ),
    )
    page.window.width = WINDOW_WIDTH
    page.window.height = WINDOW_HEIGHT
    page.window.resizable = False
    page.window.maximizable = False
    page.window.icon = str(APP_ICON)
    page.fonts = FONT_FILES
    page.update()  # apply the window size and fonts now, before waiting for the saved settings

    app = App(page)
    if ftn is not None and not page.web and page.platform in (
        ft.PagePlatform.ANDROID, ft.PagePlatform.ANDROID_TV, ft.PagePlatform.IOS,
    ):
        app.notifications = ftn.Notifications(android_default_icon=NOTIFY_ICON,
                                              on_action=app.on_notification_button)  # registers with the page; used for the 8:00 message
    await app.load_settings()  # saved language and unit, before anything is drawn
    if not app.onboarded:
        await app.run_onboarding()  # first launch: language, what the app does, and the warnings
    app.show_loader()
    app.loading_step(0.25, "loading.step.info")
    app.build()
    if page.platform and page.platform.is_desktop() and not page.web:
        page.run_task(center_window, page)  # phones and browsers have no window to move
    page.run_task(app.refresh_weather)
    page.run_task(app.refresh_forever)
    page.run_task(app.load_fires)
    page.run_task(app.ask_on_start)
    page.run_task(app.pulse_forever)
    page.run_task(app.bob_forever)
    page.run_task(app.orbit_forever)


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
