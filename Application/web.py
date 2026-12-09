"""Heat-Seeker in a browser: `python web.py`, then open http://localhost:8550.

The app runs here, on the server, and the browser only draws it, so the FIRMS key never leaves
the server. Every visitor gets their own session; they share NASA's fire data and place names
(see core/shared.py). Hosts set PORT; HOST defaults to every network interface.
"""

import os

import flet as ft

from main import main

if __name__ == "__main__":
    ft.run(
        main,
        view=ft.AppView.WEB_BROWSER,  # on a server (FLET_FORCE_WEB_SERVER=1) no browser is opened
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8550")),
        assets_dir="assets",
    )
