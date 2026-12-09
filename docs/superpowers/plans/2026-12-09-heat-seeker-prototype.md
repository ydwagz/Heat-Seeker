# Heat Seeker Redesign Prototype Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A clickable phone prototype of the redesigned Heat Seeker, published as a private web page, with no change to `Application/`.

**Architecture:** One HTML page with inline CSS and JS. State lives in one `S` object; each screen is a `render<Screen>()` function returning an HTML string, and `go(screen)` re-renders the phone. App pictures are shipped beside the page as files. A side panel holds the prototype-only controls (calm or dangerous day, English or Georgian, restart first launch) and an overview of every screen.

**Tech Stack:** HTML, CSS, vanilla JS. Fonts from Google Fonts (Barlow Condensed, Inter, Noto Sans Georgian). Published with the claude-artifacts `publish_files` tool.

**Spec:** `docs/superpowers/specs/2026-12-09-heat-seeker-redesign-design.md`

## Global Constraints

- Phone frame 390 × 844; the page itself works down to 360 px wide with no sideways scroll.
- Palette exactly as in the spec's Constraints; danger colours from `DANGER_COLORS` (six classes: Very low `#1E7A46/#E3F3E8`, Low `#2F8A3E/#E5F3E2`, Moderate `#A87C00/#FDF3C4`, High `#D9630B/#FFE8D2`, Very high `#C62828/#FDE0DE`, Extreme `#8E1414/#F9D0CD`).
- Icons: the app's PNGs plus simple inline SVG line icons in the Cupertino style. No emoji anywhere.
- Anti-slop: no gradients on buttons, no `backdrop-filter`, no decorative pills on static text, no cartoon people, no accent bars, no tracked-capital eyebrows.
- Every danger shown as a word as well as a colour. Touch targets ≥ 44 px. `prefers-reduced-motion` stops all loops.
- The "Call 112" button never dials; it shows "In the real app this calls 112."
- Source lives in `docs/design/prototype/`; nothing under `Application/` changes.

## Review Focus

- Georgian on Today and first launch: long words must wrap, never overflow the phone frame or clip buttons.
- Calm day: no fires, very low danger. Every screen must read calm (green verdict, "No fires spotted", calm actions), with no leftover red.
- Switching day or language while a sheet or the simulation is open must re-render that view, not reset to Today.
- Reduced motion: the pulse, the forest loop, the count-up and the stagger all show their final state.
- Narrow window (360 px): the side panel stacks under the phone and nothing scrolls sideways.

---

### Task 1: Page shell, data and phone frame

**Files:**
- Create: `docs/design/prototype/index.html`
- Create: `docs/design/prototype/img/` (copies of `Application/assets/brand/heat_seeker_mark.png`, `weather/weather_{sun,cloud,rain,night}.png`, `forest/{sun_icon,broken_glass_icon,cigarette_icon}.png`)

**Interfaces:**
- Produces: `S = {day:'danger'|'calm', lang:'en'|'ka', screen, tab, sheet, onboard}`, `DAYS[day]` (weather, level, fwi, sim results per case, week[7], fires[]), `T(key)` strings for `en` and `ka`, `go(screen)`, `openSheet(name)`, `closeSheet()`, `render()`.

- [ ] Write the shell: tokens on `:root` (light and dark page ground; the phone keeps app colours), the phone frame, the side panel with the day, language and restart controls, and an empty overview strip.
- [ ] Fill `DAYS.danger` with the app's test-mode values (38°, 15% humidity, 25 km/h W, Extreme, FWI 54, simulation results 21/50/38 of 100, 5 fires near Kutaisi, Sagarejo, Aspindza, Gulripshi, Lagodekhi plus Kveda Sakara factory heat) and `DAYS.calm` (10°, 84%, 14 km/h NW, Very low, rain, 0/0/2 of 100, no fires).
- [ ] Verify in the browser pane: the page loads with no console errors, and `document.documentElement.scrollWidth <= innerWidth` at 360 px.

### Task 2: First launch and loading

- [ ] Language step (two large buttons), "What Heat Seeker does" step (three points with the app's pictures), and Warnings step (two switches, time 08:00 and "7°" editable in place), with a three-dot progress indicator, Back and Next.
- [ ] Loading screen: brand mark, a plain progress line, and the six-step danger strip filling in over ~1.6 s, then Today.
- [ ] Verify: going through all three steps in both languages ends on Today, and the Georgian step 2 has no clipped text (check every element's `scrollWidth <= clientWidth`).

### Task 3: Today hub and the "What you can do" sheet

- [ ] Green band (mark, location chip, gear), the verdict card coloured by level, the six-step scale with a sliding marker, the "What you can do" button and the live dot line.
- [ ] Three doors: mini 10 × 5 forest with a burn loop; Georgia thumbnail with pulsing dots and the nearest-fire line; the week as seven coloured bars with the worst day named.
- [ ] "For you: heat" card and the compact weather strip; doors rise in with a stagger on first show.
- [ ] Action sheet: six per-level lists, the Call 112 button and its prototype note, and the mission line.
- [ ] Verify: on a calm day the verdict is green "Very low" and the fires door says "No fires spotted in Georgia this week"; on a dangerous day it is "Extreme" in `#8E1414`.

### Task 4: Fire simulation screen

- [ ] Three-case segmented control with the app's pictures, a 10 × 10 forest that burns step by step with wind toward the east, a wind arrow, a Replay button, the plain result with a count-up, and the case explanation.
- [ ] Verify: each case shows its own result number, and Replay restarts the burn.

### Task 5: Forecast tab

- [ ] Large six-segment gauge with the needle easing in, the level word, "Why it's high today" with three plain reasons, the FWI footnote with an "i" sheet, the 7-day list with today framed and the worst day named, and the heat check with a working calculation (Heat Index as in `core/heat_index.py`).
- [ ] Verify: the heat check for 35 °C and 60 % gives the same "feels like" value as the app's formula.

### Task 6: Fires tab, fire details and Settings

- [ ] Summary line, a drawn Georgia map with pulsing tappable dots, a grey factory square and one satellite on a dashed orbit, the plain legend, and the list. A dot or a row opens the details sheet; the factory gets the "Probably factory heat" text.
- [ ] Settings sheet: language, unit, the two notifications and data sources. Changing the language here re-renders the app.
- [ ] Verify: on a calm day the Fires tab shows the green "No fires" state with an empty-list message, not a blank list.

### Task 7: Overview, review and publish

- [ ] Overview strip: a small live-rendered thumbnail of each screen that jumps to it when clicked.
- [ ] Run the anti-slop checklist and the Review Focus list in the browser pane; take a screenshot of each screen and fix what fails.
- [ ] Publish with `publish_files` (index.html plus img/*) as "Heat Seeker Redesign", icon "flame".
