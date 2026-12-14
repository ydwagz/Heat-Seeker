# Heat-Seeker

**Version 2.1 "Lookout"**. Fire lookout towers are where rangers watch forests for smoke. Heat-Seeker keeps the same kind of watch over Georgia, with NASA's satellites as its lookouts.

Heat-Seeker warns people in Georgia about wildfire danger and helps them keep forests from burning. It answers one question first: how likely is a forest fire today, here, and what should I do about it? Everything else is one tap away: why the danger is what it is, the week ahead, the fires satellites have spotted, and a simulation of what a dropped cigarette would do to a forest in today's weather.

It is built with [Flet](https://flet.dev), so the same Python code runs as a desktop app on Windows or Linux and as an Android app. It uses live weather for any place in Georgia and works in **English and Georgian**.

Version 2.1 is a redesign. Version 2.0 opened on a weather screen, and people who tried it looked at the first screen, scrolled once and never found the rest. Now the first screen says the danger in one word, and every card on it opens the screen behind it.

---

## Screenshots

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/today.png" width="230" alt="Today screen on a day of extreme fire danger"><br><b>Today</b>: the answer first*</td>
    <td align="center"><img src="docs/screenshots/today-doors.png" width="230" alt="Today screen, the cards below the danger"><br><b>Today</b>: cards that open each screen*</td>
    <td align="center"><img src="docs/screenshots/today-bottom.png" width="230" alt="Today screen, the week, heat and weather"><br><b>Today</b>: week, heat and weather*</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/actions.png" width="230" alt="What you can do sheet with a Call 112 button"><br><b>What you can do</b>*</td>
    <td align="center"><img src="docs/screenshots/simulation.png" width="230" alt="Forest fire simulation"><br><b>What a fire would do here</b>*</td>
    <td align="center"><img src="docs/screenshots/today-calm.png" width="230" alt="Today screen on a cold, rainy day"><br><b>Today</b> on a calm day*</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/forecast.png" width="230" alt="Forecast screen with the danger gauge"><br><b>Forecast</b>*</td>
    <td align="center"><img src="docs/screenshots/forecast-why.png" width="230" alt="Forecast screen, the reasons for the danger"><br><b>Forecast</b>: why*</td>
    <td align="center"><img src="docs/screenshots/fires.png" width="230" alt="Fires screen with the satellite map"><br><b>Fires</b>*</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/fires-tap.png" width="230" alt="Fires map with a fire's info box"><br><b>Fires</b>: tap a dot*</td>
    <td align="center"><img src="docs/screenshots/fire-details.png" width="230" alt="Details of one fire"><br><b>Fires</b>: one fire*</td>
    <td align="center"><img src="docs/screenshots/today-georgian.png" width="230" alt="Today screen in Georgian"><br><b>Georgian</b>*</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/onboarding-language.png" width="230" alt="First launch, step 1: language"><br><b>First launch</b>: 1 of 3</td>
    <td align="center"><img src="docs/screenshots/onboarding-what.png" width="230" alt="First launch, step 2: what the app does"><br><b>First launch</b>: 2 of 3</td>
    <td align="center"><img src="docs/screenshots/onboarding-warnings.png" width="230" alt="First launch, step 3: warnings"><br><b>First launch</b>: 3 of 3</td>
  </tr>
</table>

\* Taken in test mode (see [Test mode](#test-mode)) with made-up weather and sample fires. The dangerous day is 38 °C, 15% humidity and a 25 km/h wind; the calm day is 10 °C, 84% humidity and rain. The amber **Test data** tag marks these. The older screenshots (v1.7) are kept in [`docs/screenshots/v1.7`](docs/screenshots/v1.7).

---

## Features

### First launch
Three short steps, with a bar showing where you are:
1. **Language.** English or Georgian, asked in both languages.
2. **What Heat-Seeker does**, in three lines with a picture each: it tells you how likely a forest fire is today, it shows the fires satellites have spotted in Georgia, and it shows what a fire would do in today's weather.
3. **Warnings.** The morning message and the big temperature change warning, each with a switch and its time or number of degrees. On Android, permission for notifications is asked when you press Start.

The app uses °C, which is what Georgia uses. °F can be picked in Settings.

### Today
- **Fire danger today** in one big word, on its colour: Very low, Low, Moderate, High, Very high or Extreme. Under it, one sentence on what that means and a six-colour scale with a marker on today's level. The danger is always written as a word as well as shown as a colour.
- **What you can do**: a sheet with three or four things to do at today's level, such as "Don't park on dry grass", a red **Call 112** button for when you see smoke or fire, and one line on why it matters.
- **What a fire would do here**: a small forest where a dropped cigarette catches and spreads with today's wind and danger, again and again. Under it: how many of 100 trees would burn. On a day when no fire can start, the cigarette just lies there.
- **Fires near you**: a small map of Georgia with the fires of the last 5 days, and how far the nearest one is.
- **The week ahead**: seven bars in the danger colours, and the worst day by name, or "Low fire danger all week".
- **For you: heat**: how hot it feels, from the Heat Index, with advice for people.
- **The weather** now: temperature, humidity, wind with its direction, and cloud.

Each card opens its own screen: the forest opens the simulation, the map opens Fires, the week opens Forecast.

### What a fire would do here
A full-screen 10×10 forest. Pick a cause: **Heat alone**, **Broken glass** (it focuses sunlight onto dry leaves, so only by day) or **Cigarette** (day or night). The fire spreads step by step with today's wind, then the result counts up: the average share of trees that burn over 300 simulated forests, how many forests catch at all, and the worst one. **Play again** runs a new forest.

### Forecast
- **The danger gauge** with today's level in one word.
- **Why the danger is what it is**, in three plain reasons: how many days it has been dry, how strong the wind is and which way a fire would run, and how hot and dry the air is.
- An **ⓘ** button explains the Fire Weather Index and the value behind each level.
- **The next 7 days**: one row per day with the date, weather picture, top temperature and danger, and the worst day named underneath.
- **Heat check**: how hot any temperature and humidity would feel.

### Fires
- **One line that answers first**: "5 fires in Georgia in the last 5 days" in red, or "No fires in Georgia in the last 5 days" in green.
- **A satellite map** (real photos with borders and place names) that opens on Georgia. Pinch or use **+ / −** to zoom, drag to move, **⌖** to jump back to Georgia.
- **Fires as dots**, yellow, orange or red and larger for a hotter, wider fire, paler once over a day old, with a soft pulse. Tapping a dot shows its size, place, time and fire power.
- **Fires around the world**: zoomed out, the large fires everywhere from the last 48 hours.
- **The fire-spotting satellites** (NOAA-21, NOAA-20, Suomi NPP, Aqua and Terra) where they are right now, with the rest of their orbit as a dashed line.
- **A list** of the fires, newest first, with place, time and size. Tapping one opens its details: when it was seen, how big it is, how far it is from your town, its fire power and a Google Maps button.
- **Factory heat, not a fire**: a hot spot within 2 km of one of 19 known industrial sites in Georgia (such as the Zestaponi Ferroalloy Factory) that was also seen on another day in the last 15 days is shown in grey and not counted as a fire.

### Notifications (Android)
- **Morning message** every day at the chosen time: the temperature and wind for that hour, and what the day is good for (*good for camping*, *good for the beach*, *too dangerous to go outside*, …).
- **Big temperature change** when it gets warmer or colder than at the same time the day before by the number of degrees you choose (7° unless changed), between 9:00 and 21:00.
- Both use the app's language and unit, show the app icon and the day's weather picture, and arrive even when the app is closed.
- **Pulled open, they show a weather card**: the place, the temperature, the day's highest and lowest, the sky, the fire danger as a word on its colour, and the advice or the warning. Under the card there are three buttons, **Today**, **Forecast** and **Fires**, which open the app on that screen.

<p align="center"><img src="docs/screenshots/notification-card.png" width="420" alt="The weather card in the morning message"> <img src="docs/screenshots/notification-card-ka.png" width="420" alt="The weather card in Georgian, on a hot day"></p>

Android only lets an app fill in its own standard notification layout, so the card is a picture. `ui/notify_card.py` draws it with [Pillow](https://python-pillow.org) from the app's fonts and weather pictures when the messages are planned.

### Everywhere
- **Settings** (the gear): language, °C or °F, and the two warnings.
- **Change place**: search any town or village in Georgia, or pick one of 8 cities.
- **Loading**: the six danger colours light up one by one while the weather and fires load, then the cards rise in.
- **A jungle around the screens**: palm fronds, monstera and banana leaves reach in from the corners behind the cards and into the green header. They are pale sage, so text over them stays easy to read. They're drawn in Python (`ui/leaves.py`), not photos; to change them, edit that file and run `env/bin/python scripts/draw_jungle.py`.
- **Fits any phone width**, checked at 360 px in both languages. When a screen goes on below the edge, a "More below" button says so.

---

## How It Works: the Formulas

### Fire danger: the Canadian Fire Weather Index

The danger rating is the **Canadian Forest Fire Weather Index (FWI) System** ([Van Wagner, 1987](https://cfs.nrcan.gc.ca/publications?id=19927)), the system used by Canada and by [EFFIS](https://forest-fire.emergency.copernicus.eu/), the European Forest Fire Information System, which covers Georgia. It is implemented in [`Application/core/fwi.py`](Application/core/fwi.py).

From each day's **noon temperature, humidity, wind and 24-hour rain** it tracks how dry the forest is:

| Code | What it measures | Reacts within |
|---|---|---|
| FFMC | Fine Fuel Moisture Code: dryness of litter and fine fuels | hours |
| DMC | Duff Moisture Code: dryness of the loose organic layer | weeks |
| DC | Drought Code: dryness of deep organic layers | months |
| ISI | Initial Spread Index: how fast a fire would spread (FFMC + wind) | |
| BUI | Buildup Index: how much fuel is available (DMC + DC) | |
| **FWI** | **Fire Weather Index: overall fire danger (ISI + BUI)** | |

Because DMC and DC remember weeks of weather, the app downloads the **last ~2 months** of noon weather plus the **7-day forecast** from Open-Meteo and runs the index day by day. The FWI is then grouped into the **EFFIS danger classes**:

| FWI | Danger | Colour in the app |
|---|---|---|
| below 5.2 | Very low | green |
| 5.2 – 11.2 | Low | green |
| 11.2 – 21.3 | Moderate | yellow |
| 21.3 – 38 | High | orange |
| 38 – 50 | Very high | red |
| 50 and above | Extreme | dark red |

The implementation reproduces the **published test values** of the FWI System (Van Wagner & Pickett, 1985) exactly, for all six numbers (see [Testing](#testing)).

### Heat risk: the Heat Index

How hot it *feels* combines temperature and humidity: sweat cannot cool the body when the air is already wet. [`core/heat.py`](Application/core/heat.py) uses the US National Weather Service formula. With T the temperature in °F and RH the relative humidity in %:

- First the simple estimate: **HI = 0.5 × (T + 61 + (T − 68) × 1.2 + RH × 0.094)**
- If that is 80 °F or more, the **Rothfusz regression** is used instead:
  **HI = −42.379 + 2.04901523·T + 10.14333127·RH − 0.22475541·T·RH − 0.00683783·T² − 0.05481717·RH² + 0.00122874·T²·RH + 0.00085282·T·RH² − 0.00000199·T²·RH²**

| Heat Index | Level shown |
|---|---|
| below 80 °F (27 °C) | Safe |
| 80 – 90 °F | Caution |
| 90 – 103 °F | Extreme caution |
| 103 – 125 °F | Danger |
| 125 °F (52 °C) and above | Extreme danger |

The "feels like" temperature on Today's heat card, and in the heat check on Forecast, is this Heat Index converted back to °C or °F.

### "What a fire would do here": the forest simulation

[`core/fire_sim.py`](Application/core/fire_sim.py) runs **300 simulated 10×10 forests** for each case and shows the average share of trees that burn. It turns the real fire danger into a picture: the percentages illustrate the danger level, they are not a forecast of a real fire.

- **Heat of the day:** danger d = FWI ÷ 50, kept between 0 and 1 (FWI 50 is where EFFIS "Extreme" starts).
- **Wind:** strength w = wind speed ÷ 30 km/h (0 to 1); the fire leans the way the wind blows.
- **Sun:** s = 1 − cloud cover, and 0 at night.
- **Spreading**, each step, from a burning tree to each neighbouring tree: downwind **0.4 + 0.5·w**, upwind **0.4 − 0.3·w**, sideways **0.4**, all multiplied by **0.3 + 0.7·d**. A cigarette butt (in the dry litter around it) next to a fire catches with chance **0.95**, whatever the weather.
- **Starting**, over 24 steps:
  - *Heat alone:* any tree can catch by itself with chance **0.0005·d⁴**.
  - *Broken glass* (6 pieces in the forest): sets a neighbouring tree alight with chance **0.04·s·d²**, so only in sunshine.
  - *Cigarette butts* (6 in the forest): catch with chance **0.03·d²**, day or night.

### Fires on the map

Fires come from **NASA FIRMS**, the VIIRS instrument on the NOAA-21 satellite (375 m pixels), in [`core/nasa_firms.py`](Application/core/nasa_firms.py) and [`core/world_fires.py`](Application/core/world_fires.py).

- **One fire, not many dots:** detections in the same ~1 km cell (0.01°) are one fire; the app keeps the newest and counts the rest.
- **Georgia:** every fire in the last 5 days. NASA answers for a rectangle around Georgia, so it also returns fires in Russia, Armenia, Azerbaijan and Turkey. The app sorts them in three steps:
  1. A fire more than 8 km outside Georgia's outline is dropped straight away, with no internet needed. The outline is simplified, so 8 km is the safety margin.
  2. A fire more than 8 km inside the outline goes on the map at once, labelled "Finding the place…" until OpenStreetMap names it.
  3. A fire within 8 km of the border is shown only once OpenStreetMap says it is in Georgia, as before.

  OpenStreetMap allows one request a second, so the names it returns are saved, one set per language, and the next launch needs no request for a fire it has already named. On five October days with 27 fire spots, this cut the lookups from 27 to 5, and to 0 on the next launch.
- **The rest of the world:** the last 48 hours (about 70,000 detections), same rules, but only **large** fires are kept.
- **Size and colour of a dot** ([`core/fire_marks.py`](Application/core/fire_marks.py)):
  - **red (large):** strongest heat ≥ 40 MW, or 6+ detections;
  - **orange (medium):** ≥ 10 MW, or 3+ detections;
  - **yellow (small):** anything less.
  - Over a day old: one step calmer and paler.
  - Diameter = 10 + 2.6·log₂(1 + MW) + 2.5·log₂(detections) px, up to 26 px.
- **Likely industrial heat** (grey, not counted as a fire): satellites cannot tell a steel plant from a fire.
  - *In Georgia:* within 2 km of one of 19 known heat-producing sites and seen on another day in the last 15 days ([validated](#validation-of-the-industrial-heat-filter)).
  - *Elsewhere:* a small fixed hot spot (at most 8 detections a day in the same 1 km) seen on 2 days, like a gas flare or a plant.

### The satellites

[`core/orbits.py`](Application/core/orbits.py) shows where **NOAA-21, NOAA-20, Suomi NPP, Aqua and Terra** are right now, from their published orbits (TLEs from [CelesTrak](https://celestrak.org)). Their position uses **Kepler's equation** (M = E − e·sin E) for the point along the orbit, plus the slow turning of the orbit caused by Earth's flattening (J2: these satellites are *sun-synchronous*, so their orbit turns once a year with the Sun). Checked against SGP4, the standard method for TLEs, the positions agree within **13 km over 24 hours**.

### Notifications

- **Morning message** ([`core/morning.py`](Application/core/morning.py)): the forecast for the chosen hour, and what the day is good for. The rules are checked in this order:
  1. storm or wind ≥ 50 km/h: too dangerous to go outside;
  2. Heat Index "Danger" or worse: dangerous heat;
  3. snow;
  4. rain ≥ 5 mm: take an umbrella;
  5. fire danger High or worse: no campfires.
  6. On dry (< 1 mm), calm (< 30 km/h) days:
     - ≥ 27 °C: beach;
     - ≥ 15 °C with a morning of ≥ 10 °C: camping;
     - ≥ 12 °C: a walk.
  7. Below 5 °C: dress warmly.
- **Temperature change alert** ([`core/alerts.py`](Application/core/alerts.py)): each hour of the forecast is compared with **the same hour the day before**, so the normal warming of every morning never counts. A day gets one alert, at the first hour between 9:00 and 21:00 that is the chosen number of degrees (7 °C unless changed) warmer or colder.

---

## Testing

The tests use [pytest](https://pytest.org) and need no internet or API key:

```bash
pip install -r requirements-dev.txt
```

```bash
python -m pytest tests
```

**506 checks** in `tests/`:

| File | What it checks |
|---|---|
| `test_fwi.py` | FWI against the published test data (Van Wagner & Pickett 1985), EFFIS class boundaries, rain and drought behaviour |
| `test_heat.py` | Heat Index against 9 values from the NOAA heat index chart, and the heat risk levels |
| `test_fire_sim.py` | wind direction, fire spreading only to neighbours, fires always burning out, a higher FWI burning more |
| `test_fire_marks.py` | dot colour and size from heat, spread and age |
| `test_nasa_firms.py` | distances, the industrial-site check, `days_seen`, the border check against Georgia's outline, saved place names, and the one-request-a-second lookups (with the network faked) |
| `test_notify_card.py` | the notification card (size, round corners, file size, Georgian and long texts, a forecast day with or without its range) and the jungle leaves |
| `test_shared.py` | the web version's shared cache: one request for many visitors, no kept errors, a second between OpenStreetMap requests |
| `test_ads.py` | which layout each browser width gets, the ad gutters leaving the width to the screens, and reading `ads.json` (a broken file means "Your ad here" everywhere) |
| `test_briefing.py` | what Today says: the actions for each danger level, days since rain, the worst day of the week, the distance to the nearest fire, and the simulation's level |
| `test_world.py` | worldwide grouping, small fires left out abroad, the industrial rule abroad, satellite orbits (altitude, sun-synchronous reach, period) |
| `test_day_icons.py` | which weather picture each forecast day gets, and that a trace of rain doesn't count as a rainy day |
| `test_morning.py` | the advice in the morning message and that each has a text in both languages |
| `test_alerts.py` | temperature change alerts: a normal day never alerts, a cold front and a heat wave do, once a day, never at night, the chosen threshold |
| `test_translations.py` | every text exists in English and Georgian and fills in the same values |

---

## Validation of the Industrial Heat Filter

[`validation/validate_industrial_filter.py`](validation/validate_industrial_filter.py) applies the app's rule to one month of real NASA FIRMS data (14 Oct – 12 Nov 2026) and checks the result against satellite imagery. Full write-up: **[validation/REPORT.md](validation/REPORT.md)**.

- **17** satellite detections inside Georgia; **8 (47%)** were heat from three industrial plants (Zestaponi ferroalloy ×4, Rustavi cement ×2, Kaspi cement ×2) and were all reclassified.
- **All 8** industrial detections were made **at night**, against 22% of the fires. The rule never looks at the time of day, so this is independent support.
- On satellite images, **3 of 3** reclassified places are industrial plants and **4 of 4** of the strongest detections kept as fires are on farmland.

![Detections per week and per site](validation/results/chart.png)

---

## How to Set It Up

You need Python 3.12 or newer. The commands are shown for Windows and for Linux or macOS.

**1. Clone the repository**

```bash
git clone https://github.com/ydwagz/Heat-Seeker.git
```

**2. Create a virtual environment** in the `Heat-Seeker` folder

Windows:

```bash
py -m venv env
```

Linux or macOS:

```bash
python3 -m venv env
```

**3. Install the dependencies**

Windows:

```bash
env\Scripts\pip install -r requirements.txt
```

Linux or macOS:

```bash
env/bin/pip install -r requirements.txt
```

**4. Add your NASA FIRMS key**

The Fires screen needs a free NASA FIRMS map key ([request one here](https://firms.modaps.eosdis.nasa.gov/api/map_key/)). One key allows 5,000 requests every 10 minutes, and the app uses a handful per launch, so one key is plenty. Create a file called `.env` in the `Application` folder with:

```bash
FIRMS_KEY=your_key_here
```

`.env` is listed in `.gitignore`, so the key is never committed.

---

## Running the App

### On the computer

Windows:

```bash
cd Application
```

```bash
..\env\Scripts\python.exe main.py
```

Linux or macOS:

```bash
cd Application
```

```bash
../env/bin/python main.py
```

The app opens in a phone-sized window. Use the Python from the virtual environment; the system Python doesn't have Flet installed.

**VS Code from Flathub (Linux).** The Flatpak version of VS Code runs its terminal in a sealed-off box with its own Python, so `env/bin/python` gives "No such file or directory" there, and the Flet window can't open from inside it. Run the app from your system terminal instead, or make VS Code's terminal open on your system by adding this to its `settings.json`:

```json
"terminal.integrated.profiles.linux": {
    "bash (system)": {
        "path": "/usr/bin/flatpak-spawn",
        "args": ["--host", "--env=TERM=xterm-256color", "bash"]
    }
},
"terminal.integrated.defaultProfile.linux": "bash (system)"
```

VS Code's ▶ Run button still runs inside the box, so start the app from the terminal.

### On a phone, live from the computer

Install the **Flet** app from Google Play or the App Store, connect the phone and the computer to the same Wi-Fi, then run:

```bash
cd Application
```

```bash
flet run --android
```

Scan the QR code with the Flet app. Changes to the code reload on the phone as soon as they are saved. (Use `--ios` for an iPhone.)

### In a browser (web version)

The same app runs as a website, on phones and computers. Python runs on the server and the browser only draws the screens, so the FIRMS key never reaches visitors:

```bash
cd Application
```

```bash
../env/bin/python web.py
```

Then open <http://localhost:8550>. On Windows use `..\env\Scripts\python.exe web.py`. Other phones and computers on the same Wi-Fi can open `http://<this computer's IP>:8550`.

What's different from the app:
- **A website layout on a computer.** In a window 900 px or wider, a green bar runs across the top with the logo, the tabs (Today, Forecast, Fires), the place and Settings. The screens use the width: Today's cards sit two by two, the Forecast gauge sits beside the week, and the Fires map sits beside the list. A narrow ad gutter at each edge holds a 160 × 600 space (120 × 600 under 1280 px) and stays put while the page scrolls. The screens stop growing at 1240 px, so very wide monitors don't stretch them.
- **The phone layout on a phone.** Under 900 px, it looks like the app, with one thin ad banner just above the tabs. It's hidden on the full-screen simulation. Every ad space is marked **Ad**, and ads never use the fire danger colours.
- **Renting a space.** An empty space shows "Your ad here" and a **Rent this space** button. It opens a request form, which doesn't send anything yet ("Renting opens soon"). To show a real ad, put the picture in `Application/assets/ads/` and fill in `Application/ads.json`, then restart the server:

  ```json
  "left": {"image": "/ads/bakery.png", "link": "https://example.ge"}
  ```

- **No notifications.** A browser can't show them, so first launch has two steps instead of three, and Settings hides the two warnings.
- **Visitors share the data.** NASA's fire data is fetched once every 10 minutes for everyone, and place names are looked up once for everyone, at most one a second (`core/shared.py`). A hundred visitors cost about the same requests as one.

**Putting it online.** The `Dockerfile` in the main folder builds the web version for any host that runs containers, such as [Render](https://render.com) or [Fly.io](https://fly.io). Create a web service from this repository, and set `FIRMS_KEY` as a secret environment variable there. `.env` is deliberately left out of the container. The host sets `PORT` itself. To try the container locally:

```bash
docker build -t heat-seeker-web .
```

```bash
docker run -p 8550:8550 -e FIRMS_KEY=your_key_here heat-seeker-web
```

Before showing paid ads, check the data providers' terms. Open-Meteo's free API is for non-commercial use only, and a site that earns money from ads needs one of its paid API plans. NASA FIRMS and OpenStreetMap ask for fair use, which the shared cache takes care of.

### As an Android app (APK)

The build downloads Flutter, Java and the Android SDK the first time (about 8–10 GB) and takes 15–30 minutes; later builds take a few minutes.

On **Windows**, double-click **`scripts\build_apk.bat`**, or run it from a terminal. It keeps the build tools in `E:\FletTools` instead of drive C: and works behind antivirus HTTPS scanning.

On **Linux or macOS**, Flutter needs `git`. On Ubuntu or Zorin, install it once with `sudo apt install git`, then run:

```bash
scripts/build_apk.sh
```

Both scripts pass extra options on to `flet build`. For example, `--arch arm64-v8a` builds a smaller APK (about 60 MB) for 64-bit phones, which is nearly every Android phone from the last 6–7 years:

```bash
scripts/build_apk.sh --arch arm64-v8a
```

The APK is saved in `Application/build/apk/`. Copy it to the phone, open it and allow "Install unknown apps".

The app's name, version, icon, splash screen and startup screen are set in `Application/pyproject.toml`. Android only installs an update whose `build_number` is higher than the installed one, so raise it by 1 for every APK you hand out. An APK built on a different computer is signed with a different key, and Android refuses to install it over the old app: uninstall the old one first.

The `.env` file with the FIRMS key is packed into the APK so the Fires screen works on the phone. Anyone who unpacks the APK can read the key, so don't publish the APK anywhere public.

---

## Test Mode

`Application/Testing.py` lets you try the app with made-up data instead of live data:

```python
TESTING = True   # False = live weather and live NASA fires
TEMPERATURE_C = 38
HUMIDITY = 15
WIND_SPEED_KMH = 25
WIND_FROM = "W"
SKY = "clear"    # clear, cloudy, fog, rain, snow, storm
FIRES = [
    (42.272, 42.625, 2, 14.0, "Kutaisi", "Imereti"),  # latitude, longitude, hours ago, fire power (MW), place, region
    ...
]
SEEN_BEFORE = [...]  # earlier detections, for testing the factory heat label
```

While test mode is on, a **Test data** tag is shown next to the logo, so test values are never mistaken for real ones. Set `TESTING` back to `False` before building an APK.

---

## Project Structure

```
Heat-Seeker/
├── scripts/
│   ├── build_apk.bat          Builds the Android APK on Windows (tools kept on E:)
│   ├── build_apk.sh           Builds the Android APK on Linux or macOS
│   └── draw_jungle.py         Draws the leaf pictures in Application/assets/jungle/
├── docs/
│   ├── screenshots/           Screenshots used in this README (v1.7/ holds the old ones)
│   ├── design/prototype/      The clickable HTML prototype of the 2.1 redesign
│   └── superpowers/plans/     The plan the redesign was built from
├── Dockerfile                 The web version as a container, for hosting it online
├── requirements-web.txt       What the web version needs on a server
├── tests/                     Automated checks (python -m pytest tests)
├── validation/                The industrial heat filter checked against a month of real data
└── Application/
    ├── main.py                Starts the app (window, theme, first launch)
    ├── web.py                 Starts the web version (python web.py, then localhost:8550)
    ├── ads.json               Which ad each web ad space shows (empty: "Your ad here")
    ├── app.py                 The app's state: settings, data loading, notifications, navigation
    ├── translations.py        All interface and notification text in English and Georgian
    ├── Testing.py             Test mode values
    ├── pyproject.toml         Android build settings (name, version, build number, icon, splash)
    ├── .env                   FIRMS_KEY (not committed)
    ├── ui/                    One file per screen, plus the pieces they share
    │   ├── today.py           Today: the danger, what you can do, and the cards to each screen
    │   ├── forecast.py        Forecast: the gauge, the reasons, the 7 days, the heat check
    │   ├── simulation.py      What a fire would do here: the full-screen forest
    │   ├── fires.py           Fires: satellite map, world fires, satellites, the list and details
    │   ├── onboarding.py      The three first-launch steps
    │   ├── sheets.py          Place search and Settings
    │   ├── navigation.py      Header, tab bar, "More below" hints
    │   ├── views.py           Builds all screens in the chosen language
    │   ├── ads.py             The web version's ad spaces, the phone banner and the rent form
    │   ├── notify_card.py     The weather card picture in notifications (Pillow)
    │   ├── leaves.py          The jungle leaves, drawn with Pillow
    │   ├── web_layout.py      The web version on a computer: top bar, wide screens, ad gutters
    │   ├── loading.py         The loading screen with the danger colours
    │   ├── home.py            Day names, weather pictures and the rows of the 7-day list
    │   ├── dial.py            The fire danger gauge
    │   ├── forest.py          The forest grid drawing
    │   ├── pickers.py         Time and temperature-change pickers
    │   ├── widgets.py         Text styles, cards, buttons
    │   ├── geo.py             Georgia's outline and the map box size
    │   └── theme.py           Colours, fonts and sizes
    ├── core/                  The science and data, no screen code
    │   ├── heat.py            Heat Index, live weather, forecast and place search (Open-Meteo)
    │   ├── fwi.py             Fire Weather Index and danger classes
    │   ├── fire_sim.py        Forest fire simulation and the 300-forest prediction
    │   ├── briefing.py        What Today says: actions per level, dry days, worst day, nearest fire
    │   ├── fire_marks.py      Colour and size of the fire dots on the map
    │   ├── shared.py          Web version: one cache and request spacing for all visitors
    │   ├── nasa_firms.py      NASA FIRMS fires, the border check, saved place names, factory heat
    │   ├── world_fires.py     Large fires around the world, same rules as in Georgia
    │   ├── orbits.py          Where the fire-spotting satellites are now (from TLE orbits)
    │   ├── morning.py         What the morning message says the day is good for
    │   └── alerts.py          Which days get a temperature change warning
    ├── data/                  Georgia's border, industrial sites, saved satellite orbits
    ├── android_res/           Notification pictures (app icon silhouette, weather)
    └── assets/                Icons, images, splash screen and fonts
```

---

## Data Sources and Credits

| What | Source |
|---|---|
| Weather and place search | [Open-Meteo](https://open-meteo.com) forecast and geocoding APIs |
| Fires | [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov), VIIRS NOAA-21 near-real-time data |
| Place names for fires | [Nominatim](https://nominatim.openstreetmap.org) (OpenStreetMap) |
| Georgia's outline, industrial sites | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL |
| Satellite map | Esri World Imagery and World Boundaries and Places (Esri, Maxar, Earthstar Geographics) |
| Satellite orbits | [CelesTrak](https://celestrak.org) |
| Fonts | [Inter](https://rsms.me/inter/) and [Noto Sans Georgian](https://github.com/notofonts/georgian), SIL Open Font License |

---

# Original Code (Without the App)

## Heat Risk Checker

```python
import requests

def heat_risk_checker(T: float, RH: float):
    temp_c = T
    temp_f = temp_c * 9/5 + 32

    c_1 = -42.379
    c_2 = 2.04901523
    c_3 = 10.14333127
    c_4 = -0.22475541
    c_5 = -0.00683783
    c_6 = -0.05481717
    c_7 = 0.00122874
    c_8 = 0.00085282
    c_9 = -0.00000199

    hi = 0.5 * (temp_f + 61 + (temp_f - 68) * 1.2 + RH * 0.094)

    if hi >= 80:
        hi = c_1 + c_2 * temp_f + c_3 * RH  + c_4 * temp_f * (RH) + c_5 * temp_f**2 + c_6 * (RH)**2 + c_7 * temp_f**2 * (RH) + c_8 * temp_f * (RH)**2 + c_9 * temp_f**2 * (RH)**2  
        

    hi_c  = (hi - 32) / 9*5 

    if hi < 80:
        print("Safe")
    elif hi < 90:
        print('Caution')
    elif hi < 103:
        print("Extreme Caution")
    elif hi < 125:
        print("Danger")
    else:
        print("Extreme Danger")

    return f"F: {hi} \nC: {hi_c}"

response = requests.get("https://api.open-meteo.com/v1/forecast?latitude=41.72&longitude=44.79&current=temperature_2m,relative_humidity_2m")
data = response.json()  
current = data["current"]

print(f'time: {current["time"]}')
print(f'Temperature: {current["temperature_2m"]} C')
print(f'Humidity: {current["relative_humidity_2m"]} %')

idx = heat_risk_checker(current["temperature_2m"], current["relative_humidity_2m"])
print(idx)
```

### How It Works

It gets Georgia's temperature and humidity from an API, then calculates the Heat Index using a formula.

**Code by Luca Godadze.**

**API Used:**

https://api.open-meteo.com/v1/forecast?latitude=41.72&longitude=44.79&current=temperature_2m,relative_humidity_2m

---

## Fire Spread Simulator

```python
import random
import time

grid = []
Left_Trees = 0
grid_size = 10

for _ in range(grid_size):
    grid.append(["🌲"] * grid_size)
    
grid[4][4] = "🔥"

def get_neighbors(grid, row, col):
    neighbors = []
    up = row - 1, col
    down = row + 1, col
    left = row, col - 1
    right = row, col + 1

    candidates = [up, down, left, right]

    for r, c in candidates:
        if 0 <= r < len(grid) and 0 <= c < len(grid):
            neighbors.append((r, c))
            

    return neighbors

def spread(grid, wind):
    opposite = {"east": "west", "west": "east", "north": "south", "south": "north"}
    to_ignite = []
    to_burn_out = []
    
    for r in range(len(grid)):
        for c in range(len(grid)):

            if grid[r][c] == "🔥":
                to_burn_out.append((r, c))
                
                for nr, nc in get_neighbors(grid, r, c):
                    if grid[nr][nc] == "🌲":
                        if nc > c:
                            direction = "east"
                        elif nc < c:
                            direction = "west"
                        elif nr < r:
                            direction = "north"
                        else:
                            direction = "south"

                        if direction == wind:
                            chance = 0.9
                        elif direction == opposite[wind]:
                            chance = 0.1
                        else:
                            chance = 0.4

                        if random.random() < chance:
                            to_ignite.append((nr, nc)) 
                        

    for r, c in to_burn_out:                     
        grid[r][c] = "⚫" 
    for r, c in to_ignite:              
        grid[r][c] = "🔥"  

def has_fire(grid):
    global Left_Trees
    
    for r in range(len(grid)):
        for c in range(len(grid)):
            if grid[r][c] == "🔥":
                return True   
    for r in range(len(grid)):
        for c in range(len(grid)):     
            if grid[r][c] == "🌲":
                Left_Trees += 1
    
    return False  

def print_grid(grid):
    time.sleep(0.2)
    for row in grid:
        print("  ".join(row))
    print("------------------")

has_fire(grid)

while has_fire(grid):
    print_grid(grid)
    spread(grid, "south")
print_grid(grid)

print(f"{Left_Trees} Trees Survived")
```

### How It Works

It creates a 10x10 grid of trees, with a fire in the middle. The fire checks its neighboring trees. Each neighboring tree has a percentage chance of catching fire depending on the wind direction. After each round, the original fire goes out and becomes a burned-out cell. The program then counts and prints how many trees survived.

**Code by Luca Godadze.**

---

## NASA FIRMS

```python
import csv
import os
import time

import requests
import truststore
from dotenv import load_dotenv

truststore.inject_into_ssl()
load_dotenv()

FIRMS_KEY = os.getenv("FIRMS_KEY")
FIRMS_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
SOURCE = "VIIRS_NOAA21_NRT"
DAYS = 5
GEORGIA_BBOX = "39.9,41.0,46.8,43.6"
COUNTRY_CODE = "ge"

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "HeatSeeker-student-project"

def fetch_fires(bbox: str = GEORGIA_BBOX, days: int = DAYS) -> list[dict]:
    response = requests.get(f"{FIRMS_URL}/{FIRMS_KEY}/{SOURCE}/{bbox}/{days}", timeout=60)
    response.raise_for_status()
    if not response.text.startswith("latitude"):
        # FIRMS answers errors (bad key, bad area) with plain text and status 200
        raise RuntimeError(f"FIRMS refused the request: {response.text.strip()[:200]}")
    return list(csv.DictReader(response.text.splitlines()))

def look_up_address(lat: str, lon: str) -> dict:
    response = requests.get(
        NOMINATIM_URL,
        params={"lat": lat, "lon": lon, "format": "json", "accept-language": "en"},
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("address", {})

def fires_in_georgia(fires: list[dict]) -> list[dict]:
    addresses = {}
    kept = []
    for fire in fires:
        cell = (round(float(fire["latitude"]), 2), round(float(fire["longitude"]), 2))
        if cell not in addresses:
            addresses[cell] = look_up_address(fire["latitude"], fire["longitude"])
            time.sleep(1)  # Nominatim allows at most 1 request per second
        address = addresses[cell]
        if address.get("country_code") == COUNTRY_CODE:
            kept.append({**fire, "address": address})
    return kept

def place_name(address: dict) -> str:
    settlement = next(
        (address[k] for k in ("village", "town", "city", "hamlet", "municipality", "county") if k in address),
        None,
    )
    region = address.get("state")
    return ", ".join(part for part in (settlement, region) if part) or "Georgia"

def detection_time(fire: dict) -> str:
    hhmm = fire["acq_time"].zfill(4)
    return f"{fire['acq_date']} {hhmm[:2]}:{hhmm[2:]} UTC"

def main():
    if not FIRMS_KEY:
        raise SystemExit("FIRMS_KEY is missing. Add it to Application/.env.")

    fires = fetch_fires()
    georgia = fires_in_georgia(fires)
    skipped = len(fires) - len(georgia)

    print(f"{len(georgia)} fires detected in Georgia in the last {DAYS} days.")
    if skipped:
        print(f"Skipped {skipped} detections just across the border.")

    for fire in sorted(georgia, key=detection_time, reverse=True):
        lat, lon = fire["latitude"], fire["longitude"]
        print()
        print(f"{detection_time(fire)}  {place_name(fire['address'])}")
        print(f"  https://www.google.com/maps?q={lat},{lon}")

if __name__ == "__main__":
    main()

```

## How It Works
The code retrieves data from the NASA FIRMS API (https://firms.modaps.eosdis.nasa.gov/api/). The API provides satellite observations from the VIIRS NOAA-21 NRT source, which detects thermal anomalies and potential fires worldwide. The request uses a bounding box to identify detections around Georgia (Sakartvelo): `GEORGIA_BBOX = "39.9,41.0,46.8,43.6"`.

Because Georgia's borders do not form a rectangle, the code applies additional geographical filtering to keep detections within the country's territory. It then uses location information and Google Maps links to show where the detected hotspots are located. 

For testing purposes, I gave the code a false alarm, and it returned a Google Maps location for the detected fire:

<img width="751" height="673" alt="image" src="https://github.com/user-attachments/assets/04109baf-28f9-487a-85ff-57d6bc970120" />
<img width="414" height="425" alt="image" src="https://github.com/user-attachments/assets/b78581a0-3b3e-4fd8-8dca-c5776a331511" />

**APIs Used:**

Nominatim: https://nominatim.openstreetmap.org/reverse

Google Maps: https://www.google.com/maps

NASA FIRMS: https://firms.modaps.eosdis.nasa.gov/api/area/csv

## Smart Fire Monitoring & Prevention

The application integrates NASA's FIRMS (Fire Information for Resource Management System) API with Google Maps to monitor wildfire activity across Georgia (Sakartvelo).

The system uses satellite data from VIIRS NOAA-21 NRT, which detects thermal anomalies and potential fire hotspots around the world. NASA FIRMS provides access to these satellite observations, including near-real-time fire data.

The system defines a geographical bounding box around Georgia using the following coordinates:

```python
GEORGIA_BBOX = "39.9,41.0,46.8,43.6"
```

Since Georgia's geographical shape does not follow a simple rectangle, additional geographical filtering is applied to ensure that monitoring focuses specifically on the country's territory.

The collected NASA FIRMS data is integrated with Google Maps, allowing users to visualize detected fire hotspots and identify their geographical locations on an interactive map.

### Weather-Based Fire Risk Assessment

In addition to satellite monitoring, the application presents weather conditions that can significantly influence wildfire risk.

For example, under the following illustrative conditions in Tbilisi:

- Temperature: 35°C
- Relative humidity: 18%
- Weather: Hot and dry

The application displays the following illustrative fire-risk indicators:

| Risk Scenario | Indicator | Explanation |
|---|---:|---|
| General forest fire risk | 55% | High temperatures and low humidity create favorable conditions for vegetation to dry out and become more susceptible to ignition. |
| Glass waste scenario | 75% | Discarded glass can, under specific conditions, concentrate sunlight and potentially contribute to ignition. The risk depends on the type and shape of the glass, its position, sunlight, and surrounding dry vegetation. |
| Cigarette butt scenario | 85% | A discarded cigarette butt can ignite dry grass, leaves, and other combustible materials, especially during hot and dry weather. |

> These percentages are conceptual risk indicators for the demonstration. They are intended to illustrate how environmental conditions and human behavior can influence fire danger, rather than represent scientifically validated probabilities.

### CSR – Creating Awareness and Preventing Wildfires

Beyond technology and monitoring, this project has an important Corporate Social Responsibility (CSR) purpose. Our goal is not simply to detect fires after they start, but to help prevent them by educating and engaging the public.

Through the application, we want to raise awareness about two often-overlooked sources of potential fire danger.

#### Glass Waste in Forests

Leaving glass bottles and broken glass in forests is not harmless. Under certain environmental conditions, glass can contribute to fire ignition. Visitors should take all glass waste with them and dispose of it properly.

#### Discarded Cigarette Butts

A cigarette butt thrown into dry grass or forest vegetation can become a source of ignition. We want to encourage smokers to never discard cigarette butts in nature and always use appropriate disposal bins.

### Our Mission

To combine satellite technology, geographical intelligence, weather information, and public awareness into one integrated wildfire monitoring and prevention platform.

**Detect fires. Understand risks. Change behavior. Protect Georgia's forests.**

---


To install it on Mobile:

visit: https://drive.google.com/file/d/1QK-Zcp7IKydbNx78m3hiC5qPTk70SGQD/view?usp=drive_link


---

# AI Assistance

The application's design was created with AI assistance (Claude Code Opus 5.5).

The application icon was created with ChatGPT by OpenAI.
