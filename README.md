# Heat-Seeker

**Version 2.0 "Lookout"** — named after the fire lookout towers where rangers watch forests for smoke. Heat-Seeker now keeps watch the same way, over Georgia and the whole world, with the satellites as its lookouts.

A Python-based application that combines a **Heat Risk Checker** and a **Fire Spread Simulator** to analyze weather conditions and simulate how wildfires spread.

It is built with [Flet](https://flet.dev), so the same code runs as a **Windows desktop app** and as an **Android app (APK)**. It uses live weather for any place in Georgia, predicts how a forest fire would behave in that weather, shows fires that NASA satellites have spotted in Georgia over the last 5 days and the large fires around the world over the last 48 hours, and where those satellites are right now, in **English and Georgian**.

---

## Screenshots (v1.7)

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/survey-language.png" width="230" alt="First launch, step 1: language and unit"><br><b>First launch</b>: language and unit</td>
    <td align="center"><img src="docs/screenshots/survey-notifications.png" width="230" alt="First launch, step 2: notification times"><br><b>First launch</b>: notifications</td>
    <td align="center"><img src="docs/screenshots/home.png" width="230" alt="Home screen with live weather"><br><b>Home</b> (live weather)</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/home-hot-test.png" width="230" alt="Home screen on a hot day"><br><b>Home</b> on a hot, dry day*</td>
    <td align="center"><img src="docs/screenshots/fire-risk.png" width="230" alt="Fire Risk screen"><br><b>Fire Risk</b>*</td>
    <td align="center"><img src="docs/screenshots/forest.png" width="230" alt="Fire simulation window"><br><b>Fire simulation</b>*</td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/fires-map.png" width="230" alt="Fires map with a fire's info box"><br><b>Fires</b>: tap a dot*</td>
    <td align="center"><img src="docs/screenshots/fires-list.png" width="230" alt="Fires map and list"><br><b>Fires</b>: map and list*</td>
    <td align="center"><img src="docs/screenshots/settings.png" width="230" alt="Settings sheet"><br><b>Settings</b></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/home-full.png" width="230" alt="The whole Home screen"><br><b>Home</b>, whole screen</td>
    <td align="center"><img src="docs/screenshots/home-georgian.png" width="230" alt="The whole Home screen in Georgian"><br><b>Georgian</b></td>
  </tr>
</table>

\* Taken in test mode (see [Test mode](#test-mode)) with made-up weather (38 °C, 15% humidity, 25 km/h wind) and sample fires, to show what the app looks like when the danger is high. The amber **Test data** tag marks these.

---

## Features

### First launch
- **A two-step welcome survey**, each step on its own page: choose the **language** (English or Georgian) and the **temperature unit** (°C or °F), then switch the two **notifications** on or off and pick **the time each one arrives** (8:00 by default). Everything can be changed later in Settings.

### Home
- **Live weather** for Tbilisi or any town in Georgia (Open-Meteo): a big temperature, a weather picture that follows the sky, and humidity, wind (with direction) and cloud cover as icons and numbers.
- **Today's fire danger** as a small gauge next to the temperature, from the Fire Weather Index, on one colour scale: green = low, yellow = moderate, orange = high, red = extreme. Tapping it opens Fire Risk.
- **Heat risk** as a coloured pill (Safe, Caution, Extreme caution, Danger, Extreme danger) with the "feels like" temperature, from the Heat Index formula.
- **If a fire starts today**: how much of a forest would burn with today's weather in three cases, *heat alone*, *broken glass* (it can focus sunlight onto dry leaves, so only by day) and *cigarette butts* (thrown into dry grass, by day or night), each worked out on 300 simulated forests.
- **Start fire simulation** opens a window with a 10×10 forest and animates a fire spreading with the real wind direction and strength; an X closes it when the fire is out.
- **Next 7 days**: one row per day with the date, weather picture, top temperature and fire danger, today framed, and the riskiest day named underneath.
- **Change place**: search any town or village in Georgia, or pick one of 8 cities.

### Fire Risk
- **A large fire danger gauge** with the danger in one word, the weather behind it as icons and numbers, and an **i** button with the explanation and today's advice.
- **Check any temperature**: the heat risk for any temperature and humidity.

### Fires
- **A satellite map of the Earth** (real photos with borders and place names) that opens on Georgia. Pinch with two fingers or use **+ / −** to zoom; drag to move; the **⌖** button jumps back to Georgia. It is a native map, so zooming and moving are smooth.
- **Fires around the world**: zoomed out, the map shows the **large fires everywhere** from the last 48 hours (NASA FIRMS, ~70,000 detections), with the same rules as in Georgia: nearby detections are one fire, the dot's colour and size follow its heat and spread, and small and medium fires outside Georgia are left out.
- **The fire-spotting satellites** (NOAA-21, NOAA-20, Suomi NPP, Aqua and Terra) where they are right now, with the rest of their orbit as a dashed line, from their published orbits (CelesTrak). They move along every few seconds.
- **Fires as dots** (NASA VIIRS NOAA-21, last 5 days, checked against OpenStreetMap so only fires inside Georgia are shown). Each dot is **yellow, orange or red and larger** for a hotter, wider fire, paler once it is over a day old, with a soft pulse. **Tapping a dot** shows a small box with the fire's size, place, time and fire power.
- **A big count of active fires** and **a list** with place and time; tapping a fire shows its details and a Google Maps link.
- **Likely industrial heat**: in Georgia, a hot spot within 2 km of a known heat-producing site (19 sites, such as the Zestaponi Ferroalloy Factory, the Rustavi plants and the Gardabani power stations) that was also seen on another day in the last 15 days. Elsewhere, where there is no list of sites, a small fixed hot spot (at most 8 detections a day in the same 1 km) seen again on another day, like a gas flare or a plant. Shown in grey, not counted as a fire.

### Notifications (Android)
- **Morning weather message** every day at the chosen time: the temperature and wind for that hour, and what the day is good for (*good for camping*, *good for the beach*, *too dangerous to go outside*, …).
- **Temperature change warning** when it gets warmer or colder than at the same time the day before by the number of degrees you choose (7° unless changed), between 9:00 and 21:00.
- Both use the app's language and unit, show the app icon on the left and the day's weather picture on the right, and arrive even when the app is closed. Permission is asked once at the end of the first-launch survey, and again at each start until it is allowed.

### Everywhere
- **English and Georgian**, °C and °F, remembered between launches. Place names from search and OpenStreetMap come in the chosen language.
- **One loading screen** with a progress bar and a short line saying what is happening.
- **Fits any phone width**: the gauge, the map and the forest size themselves to the screen. When a screen goes on below the edge, it glides a little the first time it opens and shows a "More below" pill.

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

The "feels like" temperature on Home is this Heat Index converted back to °C or °F.

### "If a fire starts today": the forest simulation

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
- **Georgia:** every fire in the last 5 days. Each detection is checked against OpenStreetMap, so only fires inside Georgia count.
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

**305 checks** in `tests/`:

| File | What it checks |
|---|---|
| `test_fwi.py` | FWI against the published test data (Van Wagner & Pickett 1985), EFFIS class boundaries, rain and drought behaviour |
| `test_heat.py` | Heat Index against 9 values from the NOAA heat index chart, and the heat risk levels |
| `test_fire_sim.py` | wind direction, fire spreading only to neighbours, fires always burning out, a higher FWI burning more |
| `test_fire_marks.py` | dot colour and size from heat, spread and age |
| `test_nasa_firms.py` | distances, the industrial-site check, `days_seen`, and the Georgia filter (with the network faked) |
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

**1. Clone the repository**

```bash
git clone https://github.com/ydwagz/Heat-Seeker.git
```

**2. Create a virtual environment**

```bash
py -m venv env
```

**3. Activate the virtual environment**

```bash
env\Scripts\activate
```

**4. Install the required dependencies**

```bash
pip install requests python-dotenv flet truststore
```

**5. Save the installed dependencies (optional)**

```bash
pip freeze > requirements.txt
```

**6. Install dependencies from the requirements file (when available)**

```bash
pip install -r requirements.txt
```

`os` and `csv` are part of Python's standard library, so they do not need to be installed separately.

**7. Add your NASA FIRMS key**

The Fires Happening screen needs a free NASA FIRMS map key ([request one here](https://firms.modaps.eosdis.nasa.gov/api/map_key/)). Create a file called `.env` in the `Application` folder with:

```bash
FIRMS_KEY=your_key_here
```

`.env` is listed in `.gitignore`, so the key is never committed.

---

## Running the App

### On the computer

```bash
cd Application
```

```bash
python main.py
```

The app opens in a phone-sized window. Use the Python from the virtual environment (activate it first, or run `..\env\Scripts\python.exe main.py`); the system Python doesn't have Flet installed.

### On a phone, live from the computer

Install the **Flet** app from Google Play or the App Store, connect the phone and the computer to the same Wi-Fi, then run:

```bash
cd Application
```

```bash
flet run --android
```

Scan the QR code with the Flet app. Changes to the code reload on the phone as soon as they are saved. (Use `--ios` for an iPhone.)

### As an Android app (APK)

Double-click **`scriptsuild_apk.bat`**, or run it from a terminal. It runs `flet build apk`, keeps all the build tools (Flutter, Java, Android SDK, about 8–10 GB) in `E:\FletTools` instead of drive C:, and works behind antivirus HTTPS scanning. The first build downloads those tools and takes 15–30 minutes; later builds take a few minutes.

```bash
scriptsuild_apk.bat --arch arm64-v8a
```

builds a smaller APK (about 60 MB) for 64-bit phones, which is nearly every Android phone from the last 6–7 years. The APK is saved in `Application\build\apk\`. Copy it to the phone, open it and allow "Install unknown apps". The app's name, version, icon, splash screen and startup screen are set in `Application\pyproject.toml`.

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
SEEN_BEFORE = [...]  # earlier detections, for testing the "Likely industrial heat" label
```

While test mode is on, a **Test data** tag is shown next to the logo, so test values are never mistaken for real ones.

---

## Project Structure

```
Heat-Seeker/
├── scripts/build_apk.bat      Builds the Android APK (tools kept on E:)
├── docs/screenshots/          Screenshots used in this README
├── tests/                     Automated checks (python -m pytest tests)
└── Application/
    ├── main.py                Starts the app (window, theme, first launch)
    ├── app.py                 The app's state: settings, data loading, notifications, navigation
    ├── translations.py        All interface and notification text in English and Georgian
    ├── Testing.py             Test mode values
    ├── pyproject.toml         Android build settings (name, version, icon, splash)
    ├── .env                   FIRMS_KEY (not committed)
    ├── ui/                    One file per screen, plus the pieces they share
    │   ├── home.py            Home: weather, danger gauge, fire cases, next 7 days
    │   ├── fire_risk.py       Fire Risk: big gauge, fire simulation window, heat calculator
    │   ├── fires.py           Fires: satellite map, world fires, satellites, fire list
    │   ├── survey.py          The first-launch survey
    │   ├── sheets.py          Place search and Settings
    │   ├── navigation.py      Header, glass tab bar, scrolling hints
    │   ├── views.py           Builds all screens in the chosen language
    │   ├── loading.py         The loading screen
    │   ├── dial.py            The fire danger gauge
    │   ├── forest.py          The simulation forest grid
    │   ├── pickers.py         Time and temperature-change pickers
    │   ├── widgets.py         Text styles, cards, pills, buttons
    │   ├── geo.py             Georgia's outline and the map box size
    │   └── theme.py           Colours, fonts and sizes
    ├── core/                  The science and data, no screen code
    │   ├── heat.py            Heat Index, live weather, forecast and place search (Open-Meteo)
    │   ├── fwi.py             Fire Weather Index and danger classes
    │   ├── fire_sim.py        Forest fire simulation and the 300-forest prediction
    │   ├── fire_marks.py      Colour and size of the fire dots on the map
    │   ├── nasa_firms.py      NASA FIRMS fires, Georgia filter, industrial heat check
    │   ├── world_fires.py     Large fires around the world, same rules as in Georgia
    │   ├── orbits.py          Where the fire-spotting satellites are now (from TLE orbits)
    │   ├── morning.py         What the morning message says the day is good for
    │   └── alerts.py          Which days get a temperature change warning
    ├── Data/                  Georgia's border, industrial sites, saved satellite orbits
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
