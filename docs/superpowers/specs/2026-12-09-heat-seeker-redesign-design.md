# Heat Seeker redesign: clickable prototype

Date: 2026-12-09
Status: draft, awaiting approval

## Intent and why

Heat Seeker is not a weather app. It exists to warn people in Georgia about wildfire danger and to get them to help protect forests. The current app hides that message.

The owner gave the app to family members. They stared at the first screen for a long time, scrolled to the bottom of Home, and stopped. They never found the Fire Risk tab, the Fires map, the forest simulation or the 7-day outlook until they were told. The first-launch survey confused them. The owner's words: the app "seems to be dead, most stuff isn't understandable".

What the owner loves and wants kept: the green colours, the icons, and the idea behind the app.

This redesign is a **clickable prototype only**. The real Flet app is not touched. Once the owner approves the prototype, a separate piece of work will rebuild the Flet screens to match it.

## Who it's for

Ordinary people in Georgia: family members, hikers, people with a dacha or a village garden. Not weather enthusiasts. Many will read Georgian. Some are older and not confident with apps. They open it for a few seconds, so the screen has to answer them in that time.

## Goals

1. **One clear answer first.** In about two seconds, the first screen says how dangerous fire is today, in plain words, and what to do about it.
2. **Nothing is hidden.** Every feature is reachable from the first screen, and the first screen shows a real preview of each one, so people can see there is more.
3. **Plain language everywhere.** No unexplained "FWI", "EFFIS", "VIIRS", "MW" or bare percentages. Technical terms can appear as a secondary detail, never as the main label.
4. **It feels alive.** Live data reads as live, and motion carries meaning: the danger level settles in, fires pulse, the forest moves. Motion never just decorates.
5. **First launch explains before it asks.** A new user learns what the app is for before being asked about settings.
6. **It still feels like Heat Seeker.** The same palette, icons, fonts and "fire lookout" character.

## Non-goals

- Changing the Flet code, the data sources, the formulas (FWI, Heat Index, the 300-forest simulation) or the notification logic.
- New features that need new data. The prototype uses only what the app already knows: weather, FWI danger class, heat index, the simulation results, the 7-day forecast, NASA FIRMS fires, satellite positions and location search.
- A new brand, logo or colour identity.
- Tablet or desktop layouts. Phone only (390 × 844, as the app's window).

## Anti-goals

The redesign fails, even if it looks polished, if:

- It still reads as a weather app. A big temperature must not be the first thing seen.
- It looks generic or AI-made: purple-blue gradients, glassmorphism, floating blobs, emoji used as icons, sparkle icons, vague copy ("Stay safe out there! 🌿"), stock dashboards of identical cards.
- Motion is decorative: things bouncing or shimmering for no reason.
- It scares people without telling them what to do. Every danger level has a concrete action.
- It can't be built in Flet. Every component and animation must map to something Flet does (containers, implicit animations of opacity, scale, offset and size, Canvas drawing, the existing map control, bottom sheets, navigation bar).

## Constraints

- **Palette (keep):** lookout green band `#1F4D3A`, sage page `#EDF1EC`, white cards `#FFFFFF`, sage panel `#E3EAE2`, line `#D3DDD2`, pine `#2B6A4C`, mint `#DCEBDF`, ink `#18211C`, muted `#4A5650`, faint `#6A756F`, flame `#DC2626`, flame tint `#FEE2E2`, the six-step danger scale (Very low, Low, Moderate, High, Very high, Extreme) with the colours of `DANGER_COLORS` in `Application/ui/theme.py`, as in the current gauge, and the tree shades. Everywhere the danger appears (verdict, scale, actions, week, map) it uses these six classes, never a merged set.
- **Fonts (keep):** Barlow Condensed (Medium, SemiBold, Bold) for headlines and big numbers, Inter for text, Noto Sans Georgian for Georgian. All bundled in `Application/assets/fonts`.
- **Icons (keep):** Cupertino icons (the app's current set) and the app's own pictures in `Application/assets/weather`, `assets/forest` and `assets/brand`.
- **Languages:** English and Georgian. Georgian words run longer, so no layout may rely on short English labels fitting on one line.
- **Units:** °C and °F.
- **Accessibility:** text readable outdoors (contrast at least 4.5:1 for body text), touch targets at least 44 px, danger never shown by colour alone (always a word too), and motion reduced when the system asks for reduced motion.

## Approaches considered

### Structure (the owner picked option 1)

1. **Home as a hub, keep the tabs. (Picked.)** Home opens on today's danger and an action, then a short stack of "doors" that preview the deeper features and open them. The three tabs stay, renamed by purpose. This is the smallest structural change, the easiest to rebuild in Flet, and keeps a stable place for each feature for returning users. Its weakness is that it still relies on tapping, so the doors carry real previews to invite it.
2. **One guided daily story.** Home becomes a single long scroll that reads as a briefing, with no tabs. This is the best fit for first-time users, but long for daily users, and the map is buried.
3. **Swipeable daily cards.** Full-screen cards like a stories feed. This feels the most alive, but hides depth (map browsing, lists) and is the hardest to build well in Flet.

### Medium

1. **Clickable HTML prototype published as a private web page. (Chosen.)** It shows the real flow, taps, and motion, which matters because "it feels dead" is a central complaint. It's pixel-exact, uses the real fonts and icons, and the owner can open it in a browser.
2. **Canva.** Canva's tools generate designs from a text brief with Canva's own AI, which tends toward the generic look this redesign must avoid. It gives little layout control and no motion. Dropped. The owner said the medium doesn't matter as long as they can see it.
3. **Static screen boards.** Easy to compare side by side but can't show motion or flow. Folded into option 1 as an overview: the prototype page also shows every screen side by side.

## The design

### Navigation

Three tabs in the bottom bar, renamed by purpose. They're larger, with labels always visible, so they don't read as a footer:

| Tab | Was | What it holds |
|---|---|---|
| **Today** | Home | The answer, the action, and doors to everything else |
| **Forecast** | Fire Risk | Why today is dangerous, the next 7 days, the heat check |
| **Fires** | Fires | The live map, the count and the list |

The location chip and the settings button stay in the green band at the top of every tab.

### Screen 1: first launch (replaces the survey)

Three short steps, each one screen, with a progress indicator:

1. **Language.** Two large buttons: "English" and "ქართული". Nothing else, because every later word depends on it.
2. **What Heat Seeker does.** Three short points, each with an existing icon or picture:
   - "Tells you how likely a forest fire is today, and what to do."
   - "Shows fires that satellites have spotted in Georgia."
   - "Shows what a fire would do to a forest in today's weather."

   One button: "Next".
3. **Warnings.** The two notifications, explained by what they're for:
   - "Morning message: each morning, the weather and a tip for the day, with a fire warning when the danger is high. Arrives at 08:00." (This matches what `core/morning.py` sends today, so the notification logic stays a non-goal.)
   - "Big temperature change: when it gets 7° warmer or colder than yesterday."

   Each has an on/off switch, and the time or degrees can be changed in place. Button: "Start".

The temperature unit leaves the survey. It defaults to °C (Georgia uses °C) and stays changeable in Settings.

### Screen 2: loading

The same green screen and brand mark. The progress line says what's happening in plain words ("Checking today's weather…", "Working out fire danger…"). The danger scale fills in as a strip while loading, so the screen leads into what comes next.

### Screen 3: Today (the hub)

From top to bottom:

1. **Green band:** brand mark, location chip ("Tbilisi ▾"), settings gear.
2. **The verdict.** The most important block on the screen. A wide card whose colour follows the danger level (mint for very low, through to a dark-red tint for extreme). Inside:
   - small caption: "Fire danger today"
   - the level in big Barlow Condensed: "HIGH"
   - one plain sentence on what it means, for example "Dry grass and leaves can catch from a single spark."
   - a thin 6-step danger scale under it, with a marker at today's level, so the word has context
   - a button: "What you can do →" (opens Screen 4)
   - a live line: a small pulsing dot, "Live · updated 14:30"
3. **Doors**, each a full-width card with a real preview, a one-line title, and a chevron:
   - **"What a fire would do here"**: a mini 10 × 5 forest where a few trees flicker orange and burn to grey in a short loop, with "21 of 100 trees would burn". Opens Screen 5.
   - **"Fires near you"**: a small map thumbnail of Georgia with pulsing dots, "2 fires in Georgia this week, nearest 38 km away". With no fires: "No fires spotted in Georgia this week", with a calm green state. Opens the Fires tab.
   - **"The week ahead"**: seven small coloured bars, one per day, with the worst day named: "Worst day: Thursday (Very high)". Opens the Forecast tab.
4. **For you: heat.** A smaller card about people rather than forests: "Feels like 36° · Extreme caution: stay out of the midday sun." This keeps the heat index but separates it from the fire message.
5. **Weather today.** A compact one-line strip: picture, 38°, 15% humidity, 25 km/h W wind, 10% cloud. It's the supporting detail, deliberately small.

A first-visit nudge stays: the "More below" pill, as in the current app.

### Screen 4: what you can do (bottom sheet from the verdict)

A short checklist for today's level, in plain words with icons:

- High example: "Don't light campfires or barbecues." · "Don't throw cigarette butts: put them out and take them with you." · "Take glass bottles home: broken glass can start a fire in the sun." · "See smoke? Call 112."
- A large "Call 112" button (in the prototype it shows what it would do; it never dials).
- A line linking the mission: "Most forest fires in Georgia are started by people. Every one you prevent saves a forest."

The lists come from the existing advice and case texts, extended per level. The builder writes six lists, one per danger level from Very low to Extreme (Very high and Extreme can share most lines), keeping the tone of the current `advice.*` strings.

### Screen 5: what a fire would do (full screen from the forest door)

- A segmented control for the three cases: **Heat alone · Broken glass · Cigarette**, each with its existing picture.
- A large 10 × 10 forest that plays the fire spreading once with the real wind direction (an arrow shows the wind). It can be replayed.
- A plain result: "In today's weather, **21 of 100 trees** burn on average. A fire starts in 68 of 100 forests." Then one line of meaning: "That's high. A careless spark today could cost a forest."
- The case explanation ("A cigarette butt thrown onto dry grass can smoulder…") stays, below.

### Screen 6: Forecast tab (was Fire Risk)

1. **Today's danger, explained.** The large gauge stays (the owner likes it), but under it the jargon is replaced by reasons: "Why it's high today", with three plain rows built from the existing data:
   - "Very dry: no rain for 12 days" (from the FWI series)
   - "Wind 25 km/h: a fire would spread fast, toward the east"
   - "Air humidity 15%: leaves and grass dry out quickly"

   "Fire Weather Index 34 · EFFIS" stays as a small faint footnote, with the "i" button.
2. **The next 7 days.** One row per day with the day name, weather picture, top temperature and a coloured danger word, today framed, and the worst day named.
3. **Check any temperature** (the heat calculator) stays at the bottom, renamed to explain itself: "How hot does it feel? Check any temperature."

### Screen 7: Fires tab

- **The map** keeps its current behaviour in the real app (satellite map, zoom, back to Georgia, satellites), now taller, with a plain legend: "● fire (bigger = stronger)", "■ factory heat, not a fire", "satellite". **In the prototype** (Claude's call): a drawn map of Georgia with tappable, pulsing fire dots, a factory-heat square and one satellite with a dashed orbit line. No live tiles, panning or world zoom, because the map's behaviour isn't changing and outside tile servers may not load on a private page. The prototype shows the new layout and legend around the map.
- **A summary line** above the map replaces the giant number: "2 fires in Georgia in the last 5 days" in the danger colour, or "No fires in Georgia in the last 5 days" in green, with "1,512 large fires worldwide in the last 2 days" as a second line.
- **The list** of fires with place and "Today 21:06", plus a size word ("Small fire").

### Screen 8: fire details (sheet from a map dot or list row)

Place, when it was seen, its size in words ("Medium fire, seen 3 times"), "Fire power 42 MW" as a faint detail, and an "Open in Google Maps" button. For industrial heat: "Probably factory heat, not a fire. Near Zestaponi Ferroalloy Factory, seen here on 6 days."

### Screen 9: Settings (sheet)

Language, temperature unit, the two notifications (with times), and data sources. The layout stays as now, with the notification controls added, since they currently live only in the survey.

### Two days, two moods

The prototype includes a switch, for the prototype only, between a **calm day** (very low danger, no fires, light rain) and a **dangerous day** (extreme danger, 38°, 15% humidity, fires near Kutaisi and Sagarejo). The owner can see how the whole app changes with the danger: verdict colour, sentence, actions, doors and map. The dangerous day uses the same made-up values as the app's existing test mode.

### Motion (each must be possible in Flet)

| What moves | Why | Flet way |
|---|---|---|
| The live dot pulses slowly | data is live | animate_opacity loop (as `pulse_forever` does now) |
| The danger marker slides into place on open, the verdict card colour fades in | draws the eye to the answer | animate_offset, animate (bgcolor) |
| The mini forest door loops a small burn | invites a tap and shows what's inside | Container colour changes on a timer |
| Fire dots pulse on map thumbnails and the map | fires are active | animate_scale and opacity loop (exists today) |
| Numbers count up once on first show ("21 of 100") | makes the result land | text updated over ~600 ms |
| Doors rise in one after another on first open | shows there are several | animate_offset and opacity with a stagger |
| Sheets slide up, tabs cross-fade | continuity | bottom sheet, AnimatedSwitcher |

With reduced motion, everything appears in its final state with no loops.

### Copy rules

Plain words a grandparent understands. Short sentences. Every danger statement is followed by what to do. Numbers come with a meaning ("21 of 100 trees", not "21%"). Technical sources appear only as faint footnotes. Georgian copy follows the same rules. The prototype includes Georgian for at least the Today screen and the first launch, to check lengths.

## What's decided, what's left to the builder

Decided with the owner:
- Keep the green palette, the icons and the concept.
- The main problems: it feels dead, it's hard to understand, features go unnoticed, it reads as a weather app.
- The family's behaviour: stared at the first screen, scrolled Home, never found the rest; the survey confused them.
- The structure: hub home, keep the tabs.
- The medium: anywhere they can see it.

Proposed by Claude, open to the owner's correction: the tab names (Today / Forecast / Fires), the verdict-first layout and its doors, splitting heat for people from fire for forests, moving the unit out of the survey, the 112 action, the calm and dangerous day switch, the motion list, and dropping Canva.

Also Claude's calls, after the builder review: six danger classes everywhere, the morning-message wording kept true to what the app sends, and a drawn map in the prototype.

Left to the builder: exact spacing and sizes within the palette and type, the six per-level action lists and the Georgian translations (keeping the existing strings' tone), the illustration of the mini map thumbnail, and how the prototype page frames the phone and the side-by-side overview.

## Deliverable

A single private web page (published artifact) with:
- a phone-sized clickable prototype starting at first launch, with working tabs, doors, sheets, the case switcher, and the calm/dangerous day switch
- an overview strip showing every screen side by side
- English and Georgian for Today and first launch

No file in `Application/` changes.
