# Heat Seeker Flet Rebuild Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the real Flet app's screens to match the approved prototype (Today hub, Forecast, Fires, simulation screen, three-step first launch, loading strip), keeping every data source, formula and notification rule as it is.

**Architecture:** The data layer in `app.py` stays. Plain-language logic that doesn't need Flet (actions per level, reasons, worst day, distances) goes in a new `core/briefing.py` with tests. Each screen gets its own module under `ui/`; `ui/views.py` wires them into three tabs plus a full-screen simulation view. The old Home, Fire Risk and survey modules are replaced.

**Tech Stack:** Python 3.12, Flet 1.1.4, flet-map 1.1.4, pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-heat-seeker-redesign-design.md`, and the approved prototype `docs/design/prototype/index.html` for exact copy and layout.

## Global Constraints

- Palette, fonts and `DANGER_COLORS` exactly as in `ui/theme.py`. Six danger classes everywhere.
- Anti-slop: no blur or gradient on the tab bar or screen edges, no decorative pills on static text, no emoji.
- Every danger shown as a word as well as a colour. Touch targets at least 44 px.
- Every new string exists in `en` and `ka` with the same `{fields}` (enforced by `tests/test_translations.py`).
- The temperature unit leaves first launch (defaults to °C) and stays in Settings.
- Data sources, FWI, Heat Index, the 300-forest simulation, notification scheduling: unchanged.
- No git in this folder: a full copy of `Application/` is at `../Heat-Seeker-backup-2026-12-09`.

## Review Focus

- Weather fails to load: Today must show a plain "can't get the weather" verdict, not a blank card or a crash.
- Fires still loading or NASA unreachable: the Fires door and tab must say so in words, not show "0 fires".
- Georgian: long level words ("ძალიან მაღალი") and door texts must wrap, never clip, at 360 px.
- Language change from Settings rebuilds every screen, including the simulation screen if it is open.
- Calm day (Testing values with rain, no fires): no leftover red anywhere.

---

### Task 1: Plain-language logic (`core/briefing.py`)

**Files:** Create `Application/core/briefing.py`, `tests/test_briefing.py`.

**Produces:**
- `ACTIONS: dict[str, list[tuple[str, str]]]`: level → list of (icon name, translation key), keys `act.<level>.<n>`.
- `dry_days(days: list[dict]) -> int`: days in a row up to today (the first `forecast` day) whose `rain` < 1 mm.
- `worst_day(week: list[dict]) -> int`: index of the highest `fwi.fwi`, first one on ties.
- `distance_km(lat1, lon1, lat2, lon2) -> float`: haversine.
- `nearest_km(lat, lon, groups) -> float | None`: nearest group by `fire.latitude/longitude`.
- `sim_level(avg_percent: float) -> str`: one of the six classes (<1 Very low, <5 Low, <20 Moderate, <35 High, <50 Very high, else Extreme).

- [ ] Tests: `dry_days` with 12 dry days then rain → 12; `worst_day` picks the max; `distance_km(Tbilisi, Sagarejo)` ≈ 45 ± 3; `nearest_km` with no groups → None; `sim_level` boundaries; every level in `DANGER_COLORS` has 3–4 actions.
- [ ] Implement, run `env/bin/python -m pytest tests/test_briefing.py -q`.

### Task 2: Strings

- [ ] Add every new key in `translations.py` for `en` and `ka`, copied from the prototype's `STR`, `ACTS`, `CASES`, `SIMMEAN`, sheet and Forecast texts. Run `tests/test_translations.py`.

### Task 3: Navigation, band and tabs

**Files:** Modify `ui/navigation.py`, `ui/theme.py`, `ui/views.py`.

- [ ] Tabs `TODAY, FORECAST, FIRES = 0, 1, 2` and `SIMULATION = 3` in `theme.py`.
- [ ] `BottomNav`: solid white bar with a top hairline, labels "Today / Forecast / Fires" with the house, calendar and map icons.
- [ ] Remove the blurred screen edges.
- [ ] `Views`: three tab screens plus the simulation screen, which hides the band and tabs and has its own back arrow.

### Task 4: Today hub and the actions sheet (`ui/today.py`)

- [ ] Verdict card coloured by level (animated colour), caption, level word sized by length, meaning sentence, six-step scale with a marker that slides in, "What you can do" button, live dot that pulses.
- [ ] Doors: mini 10 × 5 forest that loops a burn with the real wind, mini map of Georgia (canvas, outline from `georgia_outline.json`) with fire dots, seven week bars with the worst day named. Each opens its screen.
- [ ] Heat card and the compact weather strip. Doors rise in one after another on first show.
- [ ] `actions_sheet(app)`: list for today's level, "See smoke or fire?" with a Call 112 button (`url="tel:112"`), mission line.
- [ ] Waiting and error states for weather and fires.

### Task 5: Simulation, Forecast and Fires

- [ ] `ui/simulation.py`: back arrow, three case buttons with pictures, 10 × 10 forest that plays once on open with the live prediction's wind and danger, wind line, "Play again", result with count-up, meaning line, case text.
- [ ] `ui/forecast.py`: big gauge, "Why the danger is … today" with three reasons (dry days, wind and direction, humidity), FWI footnote with the "i" sheet listing the six ranges, 7-day list (`week_row`), worst day, "How hot does it feel?" check.
- [ ] `ui/fires.py`: summary line in colour plus the world line, taller map with the plain legend, list rows with size words, details bottom sheet with distance from the chosen place and Google Maps button; factory heat sheet text.

### Task 6: First launch, loading and Settings

- [ ] `ui/onboarding.py` replaces `ui/survey.py`: language, "What Heat-Seeker does" (three points), warnings with switches, time and degrees; progress bars "Step n of 3"; Back and Start. Unit no longer asked.
- [ ] `ui/loading.py`: the six danger colours fill in as the steps finish, plain step lines.
- [ ] Settings sheet: notification texts renamed (Morning message, Big temperature change).

### Task 7: Check

- [ ] `env/bin/python -m pytest -q` passes.
- [ ] Run the app in web mode with `Testing.TESTING = True` (danger day) and with a calm setup, screenshot every screen in English and Georgian at 390 and 360 px, fix what fails, then set `TESTING` back to `False`.
