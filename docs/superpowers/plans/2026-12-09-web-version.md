# Heat-Seeker Web Version Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve Heat-Seeker in a browser (phone and PC) from a Python server, with ad spaces for rent beside the app on wide screens and above the tabs on narrow ones.

**Architecture:** Flet's server-side web mode (`ft.run(view=WEB_BROWSER)`) runs the existing `main()` for each visitor. A web-only layout wraps `Views.root` in ad columns or adds a banner above the tab bar. The ad spaces come from `ads.json`. A process-wide cache shares FIRMS answers and place names between visitors.

**Tech Stack:** Python 3.12, Flet 1.1.4, pytest.

**Spec:** `docs/superpowers/specs/2026-12-09-web-version-design.md`

## Global Constraints

- Ads appear only when `page.web` is true. The desktop app and the APK don't change.
- Breakpoints: `>= 1100` px gives a 300×600 space each side; `900–1099` gives 160×600; `< 900` gives a 56 px banner above the tabs. The app frame is 430 px wide on wide screens.
- Every ad space carries an "Ad" label. Ads never use the `DANGER_COLORS` hues.
- The banner is hidden on SIMULATION, during onboarding and during loading.
- Every new text has English and Georgian in `translations.py` (`test_translations.py` enforces it).
- FIRMS answers are cached for 600 s and shared process-wide. Nominatim requests are spaced ≥ 1 s process-wide.
- No blur, no gradients, no decorative pills, touch targets ≥ 44 px.

## Review Focus

1. Resizing a PC window across 900 / 1100 px: the layout switches without losing the current tab or scroll. Covered by `layout_for` tests and a manual check.
2. Two visitors loading fires at once: one FIRMS request, not two. Test: `test_timed_cache_fetches_once_for_parallel_callers`.
3. A FIRMS error isn't cached, so the next visitor retries. Test: `test_timed_cache_does_not_keep_errors`.
4. A missing or broken `ads.json` falls back to all-placeholder spaces instead of crashing. Test: `test_load_ads_falls_back_on_broken_file`.
5. The phone banner never covers the last card. Screen bottom padding grows by the banner height. Manual check at 390 px.

---

### Task 1: Shared server cache

**Files:** Create `Application/core/shared.py`; modify `Application/core/nasa_firms.py`; tests in `tests/test_shared.py` and `tests/test_nasa_firms.py`.

**Interfaces:**
- `TimedCache(ttl_s: float, clock=time.monotonic)` with `.get(key, fetch: Callable[[], T]) -> T`. It fetches once per key while fresh, parallel callers wait on one fetch, and exceptions aren't stored.
- `RequestGate(gap_s: float, clock=time.monotonic)` with `.wait()`, which sleeps (via `time.sleep`) only for what's left of `gap_s` since the last call.
- `nasa_firms.fetch_fires(...)` keeps its signature, goes through `FIRMS_CACHE = TimedCache(600)` and returns fresh dict copies.
- `nasa_firms.look_up_address` calls `NOMINATIM_GATE.wait()` first. `look_up_cells(spots, lang, book)` checks `SHARED_PLACES` (a process-wide `PlaceBook`) before asking.

- [ ] Tests:
  - `test_timed_cache_fetches_once_while_fresh` (fake clock: 2 gets → 1 fetch; after ttl → 2)
  - `test_timed_cache_does_not_keep_errors`
  - `test_timed_cache_fetches_once_for_parallel_callers` (8 threads, a slow fetch, 1 call)
  - `test_gate_sleeps_only_the_rest_of_the_gap` (fake clock + sleeps list: first call no sleep; a call 0.3 s later sleeps 0.7)
  - update `test_look_up_cells...`: the second visitor's book is filled from `SHARED_PLACES` with no request
- [ ] Implement, then run `env/bin/python -m pytest -q`. Expected: all pass.

### Task 2: Ad spaces and web layout

**Files:** Create `Application/ads.json`, `Application/ui/ads.py`; modify `ui/views.py`, `ui/navigation.py` (`screen(..., bottom_extra=0)`), `app.py` (`build`, `page.on_resize`); tests in `tests/test_ads.py`.

**Interfaces:**
- `load_ads(path) -> dict[str, dict]`: the keys are space ids (`left`, `right`, `banner`), and each value has `{"image": str|None, "link": str|None}`. A missing or broken file gives `{}`, which means all placeholders.
- `layout_for(width: float) -> Layout`, where `Layout = ("wide", 300) | ("wide", 160) | ("narrow", 0)`.
- `ad_space(app, slot: str, width: int, height: int) -> ft.Control`: the placeholder (hairline box, "Ad" label, "Your ad here", the size, a "Rent this space" button) or the image with its link.
- `Views(app, layout)`. For narrow web, the banner is a `Container` at `bottom=NAV_HEIGHT` (inside SafeArea), and the screens get `bottom_extra=BANNER_HEIGHT` (56). `show_screen` hides it on SIMULATION. For wide, `App.build` adds `Row([rail, Container(views.root, width=430), rail])`, centred.
- `App.on_resize`: rebuild only when `layout_for(width)` changes, keeping `self.screen`.

- [ ] Tests:
  - `test_layout_for_breakpoints` (1280 → wide 300, 1100 → wide 300, 1000 → wide 160, 899 → narrow, 390 → narrow)
  - `test_load_ads_reads_slots`
  - `test_load_ads_falls_back_on_broken_file`
- [ ] Implement, run the tests, then check in the browser at 390, 1000 and 1280 px.

### Task 3: Rent this space sheet

**Files:** `ui/ads.py` (`rent_sheet(app, slot, size) -> ft.BottomSheet`), `translations.py` (`ads.*` keys).

- [ ] The sheet has: a title; who sees the space; which space and size; Name, Business, Email and Message fields; and a Send button. Send replaces the button with "Renting opens soon. Nothing was sent." in `MUTED`. `test_translations.py` covers the keys.

### Task 4: Web start and web-only settings

**Files:** Create `Application/web.py`; modify `ui/onboarding.py` (when `page.web`, steps 1 → 2 → finish, and the bar shows 2 steps) and `ui/sheets.py` (hide the warning rows when `page.web`).

- [ ] `web.py` runs `ft.run(main, view=ft.AppView.WEB_BROWSER, host=os.getenv("HOST","0.0.0.0"), port=int(os.getenv("PORT","8550")), assets_dir="assets")`. Check: it opens at `http://localhost:8550`, and onboarding shows "1 of 2".

### Task 5: Deploy files and README

**Files:** Create `Dockerfile` and `.dockerignore` (leaves `.env`, `env/`, `build/` out); modify `README.md` (a "Web version" section: run locally, ad spaces and `ads.json`, deploy to Render/Fly with `FIRMS_KEY` as a secret, the Open-Meteo commercial-use note).
- [ ] `env/bin/python -m pytest -q` passes, and the README renders.
