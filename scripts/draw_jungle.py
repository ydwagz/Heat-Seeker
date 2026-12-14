"""Draw the jungle leaves behind the screens: Application/assets/jungle/*.png.

Run once after changing ui/leaves.py:  env/bin/python scripts/draw_jungle.py
"""

import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "Application"
sys.path.insert(0, str(APP))

from ui.leaves import BAND, corner  # noqa: E402

OUT = APP / "assets" / "jungle"
OUT.mkdir(parents=True, exist_ok=True)
corner(900, 900).save(OUT / "top_right.png", optimize=True)
corner(900, 900, mirror=True).save(OUT / "bottom_left.png", optimize=True)
corner(600, 600, tones=BAND).save(OUT / "band.png", optimize=True)  # in the green header band
print("saved", *sorted(p.name for p in OUT.iterdir()))
