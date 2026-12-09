# Heat-Seeker on the web, with ad spaces for rent

## Why

People should be able to open Heat-Seeker in a browser, on a phone or a computer. A few ad spaces next to the app could pay for hosting later. For now each space just offers itself for rent; renting doesn't have to work yet.

## Goals

- Run the same app (same screens, data, formulas) in a browser on phones and computers.
- **Computer (wide window):** the phone-sized app in the middle, with an ad column on each side.
- **Phone (narrow window):** a thin ad banner pinned just above the tab bar, on every tabbed screen. (Picked by the owner, option B.)
- An empty ad space says it is for rent and opens a "Rent this space" sheet with a request form that doesn't send anything yet.
- Run it locally with one command, and make it ready to deploy to a Python host.

## Non-goals

- No payments, ad booking or ad network for now.
- No ads in the desktop app or the APK; they stay as they are.
- No deployment to a live host in this round, because that needs an account in the owner's name.

## Anti-goals (a failure even if it works)

- An ad that covers or pushes down the fire danger answer, or that could be mistaken for a warning: ads never use the danger colours, and every ad is labelled "Ad".
- Showing the FIRMS key to visitors.
- Many visitors together breaking NASA FIRMS's limit or OpenStreetMap's 1-request-a-second rule.

## Constraints

- Flet 1.1.4. NASA FIRMS sends no CORS header and the key must stay secret, so the app runs as a **Python server** (Flet's server-side web mode), not as a static Pyodide site. Open-Meteo and OpenStreetMap are fine either way.
- The browser has no notifications, so in web mode the onboarding has two steps (it skips Warnings), and Settings hides the two warning switches. Saved settings already live in the browser's storage.
- The anti-slop rules from the redesign still apply: no blur, no gradients, no decorative pills, touch targets ≥ 44 px.

## Approaches

1. **Ads drawn by the Flet app itself (picked).** One Python server and one codebase. The page lays out the ad columns or banner from the window width and redraws on resize.
2. **A plain HTML page with the app in an iframe and the ads in HTML around it.** It's easier to plug a real ad network into later, but it means two things to host, and iframes cause trouble with storage, focus and phone scrolling.
3. **A static Pyodide build.** Ruled out because FIRMS blocks browser requests and the key would be public.

## The design

- **`Application/web.py`** starts the server: `ft.run(main, view=WEB_BROWSER, host, port)`. The port comes from `$PORT` (hosts set it) and defaults to 8550. `FIRMS_KEY` comes from the host's environment or `.env`.
- **Layout** (web only), from `page.width`:
  - **≥ 1100 px:** the app frame is 430 px wide in the middle, with a 300 px ad column on each side holding a 300×600 space.
  - **900–1099 px:** the same, with 160×600 columns.
  - **< 900 px:** the app fills the width (up to 480), with a 56 px-high banner space (320×50 creative) directly above the tab bar. It's hidden on the full-screen simulation and during onboarding and loading. Screens get that much extra bottom padding so nothing hides behind it.
- **The ad spaces come from `Application/ads.json`:** each space has an id, a size, and an optional image and link. With no image, it shows the "for rent" placeholder: a hairline box with a small "Ad" label, "Your ad here", the size, and a "Rent this space" button. With an image, the image is shown and tapping it opens the link.
- **The "Rent this space" sheet** says who sees the space (people in Georgia checking fire danger) and which space and size it is. It has fields for name, business, email and message. Pressing Send shows "Renting opens soon, nothing was sent". English and Georgian.
- **Shared cache on the server:** visitors share one in-memory cache of FIRMS answers (10 minutes) and one book of place names, so 100 visitors cost about the same requests as one.
- **Deploy files:** a `Dockerfile` plus README steps for Render or Fly.io, with the FIRMS key set as a secret on the host.

## Left to the builder

- The exact wording of the placeholder and the sheet, the hairline and label styles (from the existing theme), and the resize debounce.
- How the shared cache plugs into the fetch functions, as long as tests pin its expiry and sharing.

## Revision: a website layout on computers (same day)

The owner's feedback on the first build: "you just took a phone app and placed it in a browser". On a computer, the web version no longer shows a phone-sized column:
- **Top bar:** logo, the tabs Today, Forecast and Fires as links, the place and Settings. There's no bottom tab bar.
- **Screens use the width (at most 1240 px):** Today's cards two by two, the Forecast gauge beside the week, and the Fires map (560 px tall) beside the list. The simulation stays at its own size, centred.
- **Ads:** narrow gutters at the window edges with standard skyscrapers, 160 × 600 from 1280 px and 120 × 600 from 900 px. They stay put while the screens scroll.
- **Phones** (under 900 px) keep the phone layout with the banner above the tabs.
- Resizing redraws the cards once the window stops changing size.
