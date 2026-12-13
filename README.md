# skippy-tv

A sci-fi "starship bridge" home screen for Android TV, Fire TV and Hisense VIDAA TVs. Version 2.0 adds
**Skippy Central**: one screen for a Plex library, a YouTube account and live TV, plus a **House** screen
with the camera, solar power, lights, doors and who is using the electricity, all from Home Assistant.

![License](https://img.shields.io/badge/license-MIT-blue) ![Version](https://img.shields.io/badge/version-2.0.0-5ce1ff) ![Python](https://img.shields.io/badge/python-3.12-3776AB) ![Status](https://img.shields.io/badge/status-active-green)

![Skippy Central on the NVIDIA Shield](docs/screenshots/demo-central.gif)

<sub>Skippy Central on the living-room NVIDIA Shield (1080p capture, shortened GIF): home with continue watching,
the background turning into the trailer after a few seconds on a title, the all-movies grid on one screen, the
series highlights, YouTube rows with upload dates, the hold-OK menu, search across Plex and YouTube, the cover-size
setting with a live preview, the House screen and the screensaver. The camera picture is blurred in all published
media. 68-second MP4 (5 MB): <a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-central-1080p.mp4">download / play</a>;
the uncut 3-minute session is attached to the <a href="https://github.com/cascodigital/skippy-tv/releases/tag/v2.0.0">v2.0.0 release</a>.</sub>

## Overview

Stock TV launchers show ads and app rows; they know nothing about the house or what you were watching.
skippy-tv replaces the home screen. Since 2.0 the living-room box boots into **Skippy Central**, a launcher that
browses the Plex library and the YouTube account the way the official apps do (continue watching, next episodes,
new arrivals, Watch later, subscriptions, history) and hands playback to the official app with one OK. A second
screen, **House**, shows only the house. The original home (now called the **classic home**) is still shipped and
is what the Fire TV and the VIDAA set use. A status line written by "Skippy", an AI persona from the
*Expeditionary Force* novels, runs through all of it. Everything house-specific lives in one file, `house.json`.

## Is this for you? Read this first

Skippy Central is **built around Plex and YouTube**. It is not a generic launcher:

- **Plex is the core.** Movies, series, continue watching, next episodes, posters, logos and trailers all come
  from your Plex Media Server. Without Plex the Home, Movies and Series tabs are empty.
- **YouTube is read with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and the cookies of a logged-in browser.**
  There is no official API for Watch later, subscriptions or history, so this is unofficial: YouTube can break it
  on any day, cookies expire and must be exported again, and the cookies file is full access to that Google
  account (it stays on the server, `chmod 600`, never in the repo). YouTube Premium is what we use; playback
  always happens in the official YouTube app, so ads are YouTube's business, not this project's.
- **Live TV is one deep link.** The "GLOBO AO VIVO" tab opens the live channel of Globoplay (Brazil). Change the
  link for your broadcaster or drop the tab.
- **The House screen needs Home Assistant** and the entities of your house (`casa` block in `house.json`).
- **Playback is never done here.** Central is a browser and a launcher; OK opens the item in the Plex, YouTube or
  Globoplay app. Your progress lives in Plex and in your Google account, so it follows you to every other device.
- **Tested on one device**: NVIDIA Shield TV (Android TV 11). The UI and all the lines are in Brazilian Portuguese.

If you do not use Plex and YouTube, the classic home (below) is still the better fit: it needs only Home
Assistant and works on Fire TV and VIDAA too.

## What is new in 2.0

Short version (details in [CHANGELOG.md](CHANGELOG.md)): Skippy Central becomes the Shield's system home; Movies
and Series get a submenu and an all-titles grid that fits on one screen; YouTube rows with fuzzy upload dates;
one search for Plex and YouTube; muted trailers in the background; a hold-OK menu (mark watched, trailer, open
series); a House screen; a screensaver made of the library's artwork; on-screen settings (screensaver delay, cover
size with a live preview, trailer delay); and a launcher that recovers by itself when the box boots before the
network.

## Skippy Central (2.0)

- **System home of the Shield.** Home always lands on Central. Coming back from Plex or YouTube with Home keeps
  your place; Home while already in Central goes to the top of Início. Back never leaves Central (Back inside the
  Plex and YouTube apps is trapped by those apps; Home is the way out).
- **Tabs**: INÍCIO (continue watching, Watch later, new in Plex, series in progress), FILMES, SÉRIES, YOUTUBE,
  GLOBO AO VIVO, ⚙ APPS and ⌕ BUSCAR, plus ⌂ CASA in the corner.
- **Movies and Series submenu**: DESTAQUES (rows: next episodes, in progress, new; for movies: continue, recently
  added, top rated) · TODOS/TODAS · NÃO VISTOS/NÃO COMEÇADAS · the top genres. Everything except DESTAQUES opens a
  **grid that fits the whole filter on one screen** (the largest 2:3 poster that fits; it only scrolls if the
  library is too big even at the smallest size).
- **"In progress"** comes from Plex's own Continue Watching first, so a series whose watched episodes were deleted
  from disk still shows up.
- **Hero area**: clearLogo or title, year, runtime, rating, genres, summary, progress. After N seconds on a movie or
  series (default 10, configurable) the background becomes the **muted trailer**, taken from the extras of Plex's
  metadata service.
- **YouTube**: Recommended, Watch later, New from subscriptions, History, Liked, then up to 10 playlists of the
  account, refreshed every 15 min in the background. Each video shows its duration and a fuzzy upload date
  (TODAY, YESTERDAY, 5 DAYS AGO, 12 YEARS AGO; the last 7 days are highlighted), read from the video page once and
  cached on disk.
- **Search**: an on-screen keyboard (or any keyboard). Plex results appear as you type; YouTube results follow a moment later.
- **Hold OK** on any item: play/continue, open the series, full-screen trailer with sound, mark watched or
  unwatched in Plex (series as a whole too), more from the same YouTube channel.
- **⚙ APPS**: Central's own settings (screensaver delay 1-60 min or off, written to Android's settings; cover size
  Auto/Small/Medium/Large with real posters at the exact size and "N per row · M rows"; trailer delay 5-30 s or
  off), the official apps (Plex, YouTube, Globoplay), House, Android settings and every installed app.
- **Screensaver** (`DreamService`): the library's artwork with a slow Ken Burns zoom, the title logo, clock and
  date.
- **Boot without network**: "CONECTANDO AO SKIPPY…" and a retry every 3 s instead of the WebView error page.

| Início | All movies on one screen |
|---|---|
| ![Central home](docs/screenshots/central-home.jpg) | ![All movies grid](docs/screenshots/central-grid.jpg) |

| Series highlights | Muted trailer in the background |
|---|---|
| ![Series](docs/screenshots/central-series.jpg) | ![Trailer](docs/screenshots/central-trailer.jpg) |

| YouTube with upload dates | Hold OK: item menu |
|---|---|
| ![YouTube](docs/screenshots/central-youtube.jpg) | ![Menu](docs/screenshots/central-menu.jpg) |

| Search: Plex and YouTube together | Settings: cover size with a live preview |
|---|---|
| ![Search](docs/screenshots/central-search.jpg) | ![Settings](docs/screenshots/central-settings.jpg) |

## House screen (2.0)

Only the house, no media: the patio camera (a new frame every 3 s, the whole background tinted by it; OK opens the
low-latency live view), an animated **energy flow** sun → house ↔ grid with today, yesterday, month and the
billing-cycle balance (OK opens the energy page), outdoor and indoor climate with tomorrow's rain (OK opens the
weather page), the four light groups (OK toggles, same allow-list as the Bridge panel), doors and air
conditioners, the top four consumers right now, a row of summary chips ("3 doors open", "2 lights on", "rain
tomorrow") and Skippy lines that talk only about the house. Back returns to Central; Back on the camera, weather
or energy page returns to House. The "person on the patio" badge only shows when the sensor changed in the last
3 minutes (the Tapo person detection sticks `on` for days).

| House screen | Screensaver |
|---|---|
| ![House](docs/screenshots/casa.jpg) | ![Screensaver](docs/screenshots/screensaver.jpg) |

## Classic home (1.x, still shipped)

The original launcher: animated wallpaper, live HUD cards, round Plex widget, dock. The Fire TV and the VIDAA set
use it; on the Shield it is no longer the home (Central is), but every page it opens (camera, weather, energy) is
shared with the House screen.

![Classic home demo on the NVIDIA Shield](docs/screenshots/demo.gif)

<sub>Classic home on the Shield (1.x, 1080p, shortened GIF). Full 56-second recording (MP4, 10 MB):
<a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-shield-1080p.mp4">download / play</a>.</sub>

### Features

- Replaces the system home on Android TV (`set-home-activity`); on Fire TV, where Amazon blocks that, a watcher
  service brings the launcher back about 5 s after the Home button.
- Shows a looping animated wallpaper (rendered locally to MP4) behind a WebView UI with HUD cards, a round Plex
  widget and a dock built from whichever supported apps are installed.
- Renders HUD cards server-side (Python, Docker): climate, camera snapshot with motion state, solar energy (or
  lights, per room), Plex continue-watching and new arrivals. Two cards are live on the home: the camera tile
  swaps in a new frame every 5 s with a crossfade, and the solar card is an animated SVG reactor (the arc fills
  to the current kW, a comet runs along it while the panel produces, numbers count up).
- "Cinema mode": focusing a Plex card cross-fades the whole background into that title's art, with a slow zoom.
- Each card opens its own full-screen page: the camera card opens the live camera, the climate card opens a weather
  page (now, animated rain radar, next 24 h with rain chance, 6 days), the solar card opens an energy page (live
  reactor, today's generation curve with the peak, the last 7 days against the average).
- Plays the go2rtc camera with about 1 s latency on weak boxes through a hand-written MPEG-TS demuxer feeding
  `MediaCodec` (hardware decode).
- Toggles and dims an allow-list of Home Assistant light groups from the D-pad on the "Bridge" panel; tokens stay
  on the server.
- Picks context-aware one-liners from the house state (camera motion, wind, sunset, solar output, the Plex week,
  new arrivals, time of day, dates) and knows which room is asking. Every line has a topic; the picker draws a
  topic first and never repeats the topic of the last two lines, so one busy sensor cannot take over the screen.
- Serves the same home as a web page on Hisense VIDAA TVs, with a bridge that takes over VIDAA's home screen and
  launches native apps ([docs/VIDAA.md](docs/VIDAA.md)). The bridge can also take over only when the TV is
  switched on (`VIGIA=boot`), which turns a VIDAA set into a 4K photo frame that still works as a normal smart TV.
- Includes `tools/discover_ha.py`, a read-only Home Assistant scan that drafts `house.json`.


### Screenshots (classic home)

![NVIDIA Shield home, 4K](docs/screenshots/shield-home.jpg)
<sub>NVIDIA Shield (4K capture, downscaled): the status line, the HUD cards (climate, the live camera, the solar
reactor, continue watching), the round Plex widget (here: the week, 25 episodes and 2 films) and the dock with the
three apps that are actually used, big, plus the Bridge and Settings.</sub>

| Solar reactor card in focus | Cinema mode: the background becomes the focused title |
|---|---|
| ![Energy card](docs/screenshots/shield-energy-card.jpg) | ![Cinema mode](docs/screenshots/shield-cinema.jpg) |

| Climate card → weather page (rain radar, 24 h, 6 days) | Solar card → energy page (reactor, today, 7 days) |
|---|---|
| ![Weather page](docs/screenshots/shield-weather.jpg) | ![Energy page](docs/screenshots/shield-energy.jpg) |

![Fire TV home](docs/screenshots/firetv-home.jpg)
<sub>The same launcher on the bedroom Fire TV Stick 4K, with bedroom-specific lines.</sub>

| The Bridge: live camera + lights | Camera full screen |
|---|---|
| ![Bridge panel](docs/screenshots/bridge.jpg) | ![Camera](docs/screenshots/shield-camera-fullscreen.jpg) |

| Fire TV: all apps | App banners |
|---|---|
| ![All apps](docs/screenshots/firetv-all-apps.jpg) | ![Banners](docs/screenshots/banners.png) |

| Konami code on the Bridge: "Protocolo Elder" | Left x3 on the camera: "Modo Mira" (aim mode) | Konami code on the home: hyperspace |
|---|---|---|
| ![Protocolo Elder](docs/screenshots/egg-elder.jpg) | ![Modo Mira](docs/screenshots/egg-mira.jpg) | ![Hyperspace](docs/screenshots/egg-hyperspace.jpg) |

### Kitchen: a Hisense VIDAA set as a 4K photo frame

![Hisense kitchen photo frame, 4K](docs/screenshots/vidaa-kitchen-4k.jpg)
<sub>Hisense 55" in the kitchen (3840x2160 capture, downscaled). The family photo album is the background, one
photo a minute with an "old TV static" cut between them; portrait photos are shown whole over a blurred copy of
themselves. The caption reads the place from the album folder and the date from the file name ("8 years ago";
on the same day of a past year it turns gold). The street camera is a picture-in-picture (blurred here), and the
house data sits in one card: clock, solar output, house load, solar balance, credits on the power bill, outdoor
and living-room temperature, and today's solar curve against yesterday's.</sub>

How it works, in one paragraph: VIDAA pages are capped at 1080p, so the page does not run on the TV. A Chromium
on the Docker host renders it at 3840x2160, ffmpeg films that screen with the Intel iGPU (VAAPI) and serves it as
live HLS, and the TV only plays the video, which goes to the hardware video plane at native 4K. The renderer runs
only while the TV is watching. The bridge opens it once each time the TV is switched on (`VIGIA=boot`, see
[docs/VIDAA.md](docs/VIDAA.md)); the Home button then gives the normal smart TV back. The panel itself is not in
this repo: it is wired to this house's solar inverter, power meter and photo archive.

The UI is laid out at 1920x1080 and scaled by the box; the Shield renders it at native 3840x2160 and the static
wallpaper is rendered at 4K. The demo is a 1080p capture to keep it small.

## How it works

```
Plex (library, hubs, metadata extras) ────┐
YouTube (yt-dlp + browser cookies) ───────┤   hub.py: /hub, /api/hub/plex|show|yt|search|trailer, POST /api/hub/mark
Plex (continue watching, recently added) ─┤
Home Assistant REST (/api/states, lights) ┼─► skippy-cards (Python, Docker, :8099) ──► /feed.json, /c/*.png, /api/quip, /api/plex,
                                          │                                              /tempo + /api/tempo, /energia + /api/energia
go2rtc (/api/frame.jpeg snapshot) ────────┘          │                                   │
                                                      │ /ponte, /api/lights, POST /api/light
                                                      ▼                                   ▼
                                     Bridge panel (WebView over a SurfaceView)   Launcher (Home.java + assets/home.html)
skippy-cards /hub ──► Hub.java (Central, the system home since 2.0)      /casa ──► Page.java (House)      /dream ──► Dream.java
go2rtc /api/stream.ts?src=<stream>&video=h264 ──► LiveCam.java (TS demux → MediaCodec → SurfaceView)
```

- **Skippy Central** (`cards/hub.py`, `cards/hub.html`, `channel-app/…/Hub.java`): the server keeps a 90 s
  cache of the Plex library (`/library/sections/*/all`, `/hubs/continueWatching/items`, recently added) and
  serves posters, art and clearLogos through the allow-listed `/plex/img` proxy (cached a day on the box). A
  background thread reads the YouTube rows with yt-dlp every 15 min and fills upload dates
  from each video page once (cached in `data/yt-dates.json`). The page is one WebView laid out at 1920x1080;
  `Hub.java` is the `HOME` activity, exposes a small bridge (`view`, `launch`, `apps`, `casa`, screensaver
  settings) and opens items with `ACTION_VIEW` on `watch.plex.tv` / `youtube.com/watch` links owned by the
  official apps. Trailers: the title's `plex://` guid → `metadata.provider.plex.tv/library/metadata/<id>/extras` →
  the 720p part → its public MP4 redirect, played muted in a `<video>` behind the hero.
- **House** (`cards/casa.html`, `GET /api/casa`): one JSON with every house value the screen needs, read from
  Home Assistant and cached 4 s. It runs in `Page.java` with `keep=true` (it stays alive under the
  camera/weather/energy pages and pauses its timers when hidden).
- **skippy-cards** (`cards/`) is a small Python HTTP server in Docker. It renders the cards in a background thread
  (a cold render takes about 16 s because of Plex transcodes and the camera snapshot) and always answers
  `/feed.json` from cache. It checks motion, the door and the lights every 20 s and re-renders when one changes,
  otherwise every 4 min. Home Assistant and Plex tokens never leave the server; Plex posters go through an
  allow-listed proxy (`/plex/img`).
- **Status line** (`cards/quips.py`): the server rebuilds its view of the house (all Home Assistant states, one
  hour of camera motion history, Plex sessions, the clock) at most every 15 s (context cache in `cards/app.py`).
  `GET /api/quip` returns `{text, mood}` with mood `normal` (cyan), `alerta` (alert, red) or `rara` (rare, gold).
  The Bridge panel ("TRANSMISSÃO", transmission) fetches a new line every 20 s and the launcher home every 30 s.
  Priorities: live motion at the gate (ignored on windy days, when a palm tree triggers the camera dozens of times
  an hour), dated lines (11:11, 13:37, Christmas, Friday the 13th), a door left open after 11 pm, Plex playing,
  late night, then sky (sunset, wind, UV, clouds), solar output, the Plex week, lights, climate and personality
  lines, plus a 1-in-120 "legendary" line. Below the alert level the picker draws a topic first, skipping the
  topics of the last two lines. Lines are in Brazilian
  Portuguese.
- **Rooms**: the server maps the requesting IP to a room using `devices[]` in `house.json`, so lines and cards
  differ per TV.
- **Android app** (`channel-app/`, package `dev.skippy.channel`) is plain Java built without Gradle:
  `aapt2` → `javac` → `d8` → `zipalign` → `apksigner`. `build.sh` generates `Config.java` and fills
  `assets/home.html` from `house.json`.
- **Live camera**: WebRTC/MSE inside the WebView used about 115 % CPU on the Shield; `MediaPlayer` with MPEG-TS
  buffered about 7 s. `LiveCam` demuxes go2rtc's MPEG-TS and renders frames as soon as `MediaCodec` returns them:
  about 1 s end to end (the camera's own delay), 7-20 % CPU. After 3 failures the page falls back to go2rtc's
  WebRTC player.
- **Fire TV**: Fire OS refuses every way of replacing its home (accessibility service, `set-home-activity`,
  disabling the Amazon launcher), so `Watch.java` polls `UsageStatsManager` every 400 ms and starts the launcher
  when the Amazon home comes forward; Android 7 blocks background starts for 5 s after Home.

Every measurement and device quirk is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Repository layout

```
.
├── house.example.json  template for house.json (schema: docs/HOUSE.md); house.json itself is git-ignored
├── AGENTS.md           runbook for an AI coding agent rebuilding this for another house
├── tools/discover_ha.py  drafts a house.json from any Home Assistant (read-only)
├── deploy-cards.sh     ships the cards server to the Docker host and smoke-tests it
├── gen.py              static 4K wallpaper + 640x360 app banners (Simple Icons → cyan glow HUD frame)
├── anim.py             animated wallpaper: raw RGB frames on stdout → ffmpeg (parallax stars, nebula, radar)
├── build-iconpack.sh   "Skippy Icon Pack" APK (ADW icon-pack format, no code) for Projectivy Launcher
├── cards/              skippy-cards server (Docker)
│   ├── app.py          /feed.json, /c/*.png, /ponte, /tempo, /energia, /api/lights, POST /api/light, /api/quip,
│   │                   /api/plex, /api/tempo, /api/energia, /hub, /casa, /api/casa, /dream, /health
│   ├── hub.py          Central data: Plex library + shows, YouTube rows/search/dates (yt-dlp), trailers, mark watched
│   ├── hub.html        Skippy Central UI (tabs, submenu, grid, search, item menu, settings)
│   ├── casa.html       House screen: camera, energy flow, climate, lights, doors, A/C, top consumers
│   ├── dream.html      screensaver page (library artwork, Ken Burns)
│   ├── tempo.html      weather page: now, RainViewer radar over Esri dark tiles, next 24 h, 6 days
│   ├── energia.html    energy page: live reactor, today's curve, last 7 days
│   ├── quips.py        status-line logic: reads the house and picks a line
│   ├── plexw.py        Plex widget data: now playing, continue, next episode, new arrivals, the week
│   └── ponte.html      Bridge panel UI (D-pad driven)
├── channel-app/        Android app dev.skippy.channel (plain Java, no Gradle)
│   ├── src/…/Hub.java      Skippy Central: the system home on the Shield since 2.0 (WebView + bridge)
│   ├── src/…/Dream.java    screensaver (DreamService showing /dream)
│   ├── src/…/Home.java     the classic launcher: looping video wallpaper + assets/home.html in a WebView
│   ├── src/…/Watch.java    Fire TV: brings the launcher back when the Amazon home shows up
│   ├── src/…/Ponte.java    Bridge panel: transparent WebView over a SurfaceView
│   ├── src/…/Page.java     full-screen WebView for /tempo, /energia and /casa (House keeps running underneath)
│   ├── src/…/LiveCam.java  MPEG-TS demuxer → MediaCodec (low-latency live camera)
│   ├── src/…/Sync.java     pulls the feed → Watch Next + preview channel (Projectivy option, Android 8+)
│   └── src/…/Main.java     card click trampoline (Projectivy rewrites the card intent package)
├── vidaa/              Hisense VIDAA: web home, nginx, MQTT bridge, deploy script (docs/VIDAA.md)
├── fonts/              Orbitron, Rajdhani (SIL OFL)
└── logos/              Simple Icons SVGs and a few drawn ones
```

## Requirements

- A Linux machine on the same LAN as the TVs with `python3` (3.12), `ffmpeg`, `adb`, `ssh` and `curl`.
- Python packages `pillow numpy scipy cairosvg` in `./venv` (cairosvg needs the system `libcairo2`).
- Android build tools without Android Studio, in `$ANDROID_BUILD_DIR` (default `$HOME/android-build`):
  `jdk-*/` (JDK 21), `android-14/` (build-tools 34: `aapt2`, `d8`, `zipalign`, `apksigner`,
  `core-lambda-stubs.jar`) and `android-34/android.jar`.
- An APK signing keystore outside the repo (`KEYSTORE`, `KEYSTORE_PASS_FILE`).
- An always-on Docker host (with `docker compose`) reachable over SSH; it runs skippy-cards on port 8099.
- Home Assistant with a long-lived access token. Optional: Plex Media Server (token), go2rtc with an H.264 stream.
- For Skippy Central: Plex (practically required), a YouTube account logged in on a desktop browser (to export its
  cookies), and the Plex, YouTube and (optionally) Globoplay apps on the box. `yt-dlp` is installed in the image.

Tested devices:

| Device | Status | How it is themed |
|---|---|---|
| NVIDIA Shield TV 1st gen (2015, Tegra X1), Android TV 11, 4K | used daily | **Skippy Central** is the real system home since 2.0 (instant Home button); classic home and Projectivy + icon pack still possible |
| Amazon Fire TV Stick 4K 1st gen (AFTMM), Fire OS 6 / Android 7.1 | used daily | Same launcher; Amazon does not allow replacing its home, so the watcher brings it back about 5 s after Home |
| Hisense 55A60QUV, VIDAA (not Android), 4K | tested | Same home as a web page behind a tile; a bridge on the Docker host replaces VIDAA's home 3-5 s after Home. Guide: [docs/VIDAA.md](docs/VIDAA.md) |
| Other Android TV / Google TV 7.1+ (Chromecast with Google TV, Mi Box…) | untested | Same APK (`minSdkVersion` 25); the dock uses whichever of its apps are installed |

## Quick start

1. Describe the house. Copy the template and fill in the `<placeholders>` (schema in [docs/HOUSE.md](docs/HOUSE.md)),
   or draft it from Home Assistant:

   ```bash
   cp house.example.json house.json
   # or: HASS_URL=http://<ha-host>:8123 HASS_TOKEN=<token> python3 tools/discover_ha.py > house.json
   ```

2. Render the wallpapers and banners into `dist/out/` (git-ignored):

   ```bash
   python3 -m venv venv && venv/bin/pip install pillow numpy scipy cairosvg
   venv/bin/python -I gen.py $PWD "BRIDGE 01  ·  SALA  ·  NODE <tv-ip>"     # dist/out/wallpaper.jpg + banner-*.png
   HUD_NODE='BRIDGE 01  ·  SALA  ·  NODE <tv-ip>' venv/bin/python -I anim.py $PWD | \
     ffmpeg -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
     -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p dist/out/wallpaper-anim.mp4
   HUD_NODE='BRIDGE 02  ·  QUARTO  ·  NODE <fire-tv-ip>' venv/bin/python -I anim.py $PWD | \
     ffmpeg -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - \
     -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p dist/out/wallpaper-anim-quarto.mp4
   ```

   The MP4 paths must match `devices[].wallpaper` in `house.json`.

3. Deploy the cards server. Create `<remote-dir>/.env` on the Docker host from `cards/.env.example`
   (`chmod 600`), then:

   ```bash
   ./deploy-cards.sh <ssh-host> <remote-dir>      # copies code + house.json, rebuilds, prints the card list
   ```

4. Build and install the APK, then make it the home screen:

   ```bash
   export ANDROID_BUILD_DIR=$HOME/android-build KEYSTORE=/path/to/skippy.keystore KEYSTORE_PASS_FILE=/path/to/skippy-keystore.pass
   channel-app/build.sh                                       # dist/skippy-channel.apk
   adb connect <tv-ip>:5555
   adb -s <tv-ip>:5555 install -r dist/skippy-channel.apk
   adb -s <tv-ip>:5555 shell dumpsys deviceidle whitelist +dev.skippy.channel     # Doze would cut its network
   adb -s <tv-ip>:5555 shell cmd package set-home-activity dev.skippy.channel/.HomeAlias   # Android TV
   adb -s <tv-ip>:5555 shell am start -n dev.skippy.channel/.Home                 # opens the launcher on the TV
   ```

5. Skippy Central (Android TV, Plex + YouTube). Export the cookies of a browser logged in to YouTube in Netscape
   format (any "cookies.txt" exporter), keep only the `youtube.com` and `google.com` lines, and put the file at
   `<remote-dir>/data/yt-cookies.txt` (`chmod 600`). Then make Central the home and allow it to change the
   screensaver settings:

   ```bash
   adb -s <tv-ip>:5555 shell cmd package set-home-activity dev.skippy.channel/.HomeAlias    # HomeAlias → Hub since 2.0
   adb -s <tv-ip>:5555 shell pm disable-user --user 0 com.google.android.tvlauncher         # optional: it has HOME priority 2 and wins
   adb -s <tv-ip>:5555 shell pm grant dev.skippy.channel android.permission.WRITE_SECURE_SETTINGS
   adb -s <tv-ip>:5555 shell appops set dev.skippy.channel WRITE_SETTINGS allow
   adb -s <tv-ip>:5555 shell settings put secure screensaver_components dev.skippy.channel/.Dream
   curl -s http://<docker-host-ip>:8099/api/hub/yt | head -c 300                         # "ok": true when the cookies work
   ```

   Re-enabling the stock launcher (`pm enable com.google.android.tvlauncher`) gives the original Android TV home
   back. The two grants are lost on a clean reinstall of the app.

## Configuration

Server secrets, in `.env` next to `docker-compose.yml` on the Docker host (template: `cards/.env.example`):

| Variable / key | Required | Default | Description |
|---|---|---|---|
| `HASS_TOKEN` | yes | - | Home Assistant long-lived access token |
| `PLEX_TOKEN` | yes (may be empty) | - | `PlexOnlineToken`; leave empty without Plex |
| `PLEX_MID` | no | `plex.machine_id` | Plex server `machineIdentifier` override |
| `HASS_URL`, `PLEX_URL`, `PUBLIC_URL`, `GO2RTC_URL` | no | values from `house.json` | Override the matching `house.json` URLs |
| `YT_COOKIES` | for YouTube | `/data/yt-cookies.txt` | Netscape cookies file of the YouTube account (Central) |
| `YT_DATES` | no | `/data/yt-dates.json` | Cache of video upload dates (Central) |
| `HOUSE_JSON` | no | `/app/house.json` | Path of the house file inside the container (also read by `channel-app/build.sh`, default `./house.json`) |

House description, `house.json` (template: `house.example.json`; full schema: [docs/HOUSE.md](docs/HOUSE.md)):

| Variable / key | Required | Default | Description |
|---|---|---|---|
| `server.public_url` | yes | - | `http://<docker-host-ip>:8099`, how the TVs reach skippy-cards; baked into the APK |
| `hass.url` | yes | - | Home Assistant URL as seen from the Docker host |
| `plex.url`, `plex.machine_id` | no | - | Plex server and its `machineIdentifier` (`curl <plex>:32400/identity`) |
| `camera.go2rtc`, `camera.stream` | no | - | go2rtc base URL and stream name (H.264 for the live view) |
| `camera.label`, `camera.title` | with camera | - | HUD and card texts |
| `camera.motion_entity` | with camera | - | `binary_sensor` that fires on motion |
| `camera.windy_per_hour` | no | `15` | Above this many motion events per hour, motion is no longer treated as an alert |
| `door.entity`, `door.room` | no | - | Door contact sensor and the room name used in lines |
| `climate.*` | yes | - | Indoor/outdoor temperature and humidity sensors, `weather.*` entity, `is_night` sensor |
| `lights[]` | yes | - | Light groups shown on the Bridge panel; this list is the server's allow-list |
| `devices[]` | yes | - | One entry per TV: `ip`, `room`, HUD texts, `media_player`, `wallpaper`, `fire_tv`, optional `vidaa` block |
| `extras.laptop_open` | no | - | Optional `input_boolean` used by one line |
| `casa.*` | for the House screen | - | House power and grid sensors, person sensor, `doors[]`, `ac[]` (plug power or `climate.*`), `loads[]` (power sensors ranked as "who is using it") |

Build and asset scripts:

| Variable / key | Required | Default | Description |
|---|---|---|---|
| `ANDROID_BUILD_DIR` | no | `$HOME/android-build` | Toolchain folder used by `channel-app/build.sh` and `build-iconpack.sh` |
| `KEYSTORE`, `KEYSTORE_PASS_FILE` | yes in practice | a personal path under `$HOME` | APK signing keystore and a file with its password; keep both outside the repo |
| `HUD_NODE` | no | `BRIDGE 01  ·  SALA  ·  NODE <tv-ip>` | HUD text baked into the wallpaper by `anim.py` and `gen.py` (`gen.py` also accepts it as the second argument) |
| `SCALE` | no | `1` | `anim.py` render scale; `2` renders 3840x2160 for the VIDAA video plane |

## Usage

Deploy and device commands:

```bash
./deploy-cards.sh <ssh-host> <remote-dir>                       # redeploy the server after any change in cards/
./build-iconpack.sh                                              # dist/skippy-iconpack.apk (Projectivy option)
adb -s <fire-tv-ip>:5555 shell appops set dev.skippy.channel GET_USAGE_STATS allow   # Fire TV: Home watcher
vidaa/deploy.sh [tv-ip]                                          # VIDAA web home + bridge (docs/VIDAA.md)
curl -s http://<docker-host-ip>:8099/api/quip                    # current status line as JSON
```

Remote control in Skippy Central: arrows move, OK opens the item in its app (a series opens its seasons), **hold OK**
for the item menu, Down from a tab enters its submenu, Back goes up one level and never leaves Central, Home from
any app returns to Central where you were. The ≡ button is taken by the Shield's own menu (measured: the system
swallows `KEYCODE_MENU` before the app), so the item menu is on hold-OK. Settings are in ⚙ APPS → "Ajustes da
Central"; each OK steps to the next value.

```bash
curl -s http://<docker-host-ip>:8099/api/hub/plex | head -c 300    # library as Central sees it
curl -s "http://<docker-host-ip>:8099/api/hub/search?q=futurama"   # YouTube search
curl -s http://<docker-host-ip>:8099/api/casa                       # everything the House screen shows
```

Remote control on the Bridge panel: Up/Down move between lights, OK toggles, the living-room dimmer is a separate
bar (Left/Right, 10 % steps), Left on any light goes to the camera, OK on the camera opens it full screen, Back
leaves.

Hidden screens (screen only; nothing in the house is touched):

| Where | Keys | What happens |
|---|---|---|
| Home screen | Up Up Down Down Left Right Left Right | Hyperspace jump animation, then back to the home |
| Bridge panel | Up Up Down Down Left Right Left Right | "Protocolo Elder" (Elder protocol): red alarm and a fake takeover message |
| Bridge panel, focus on the camera | Left Left Left, fast | "Modo Mira" (aim mode): full-screen camera with a reticle labelling made-up targets; Back leaves |
| Bridge panel | no key for 3 min | Idle message; the next key gets a reply |

Without a remote: `http://<docker-host-ip>:8099/ponte?egg=elder` or `?egg=mira` in a browser.

Adapting it to another house with an AI coding agent that has a shell and `adb` on the LAN: point it at
[AGENTS.md](AGENTS.md) (the runbook: what to ask, what to discover, build and deploy order, pass criteria),
[docs/HOUSE.md](docs/HOUSE.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), for example:

> Read https://github.com/cascodigital/skippy-tv, starting with `AGENTS.md`, then `docs/HOUSE.md`.
> Build the same home screen for my TV box (model: ___, room: ___). My Home Assistant is at ___ (I will give you
> a token). Run `tools/discover_ha.py` to draft my `house.json`, then ask me which lights I want and which one dims.
> Camera via go2rtc at ___ (or none). Plex at ___ (or none). Docker host: ___. Never commit tokens, never touch a
> light without telling me, and show me a TV screenshot after every visual step.

## Limitations

- Built for a private home LAN: the cards server has no authentication. Anyone on the LAN can read the feed and
  toggle the allow-listed lights (`POST /api/light`, anything else returns 403). Do not expose port 8099 to the
  internet.
- Skippy Central depends on Plex and on yt-dlp reading YouTube with browser cookies. YouTube changes break yt-dlp
  from time to time (update the image) and the cookies expire (export them again). When they fail, the YouTube tab
  says so and keeps the last good rows.
- Plex items open through `watch.plex.tv` links, which need the title's slug: a few titles without one (some local
  concerts, old releases) only open the Plex app. Plex Companion (port 32500) is not used; it is off on the Shield.
- `POST /api/hub/mark` marks items watched in Plex with no authentication, like the light endpoint: LAN only.
- The Shield's WebView reports a CSS viewport of about 1640 px for the 1920 px page: anything anchored with `right:`
  lands in the wrong place, so every Central/House element uses fixed `left` and widths.
- Fire TV cannot have its home replaced; the Amazon home shows for about 5 s after each Home press.
- VIDAA pages are capped at 1080p (only the `<video>` background reaches 4K) and VIDAA's own home flashes for
  about 1 s before the bridge takes over. The 4K photo frame is live video: about 4 s behind and 15 fps, so
  fades and slow zooms show as steps (hence the static cut).
- The status lines, UI labels and several light/room ids (`sala`, `quarto`, `cozinha`, `rua`) are Brazilian
  Portuguese and specific to this house; with other ids those lines never fire.
- Only the NVIDIA Shield (1st gen), the Fire TV Stick 4K (1st gen) and one Hisense VIDAA set have been tested.
- `adb shell dumpsys deviceidle whitelist` does not survive a clean reinstall of the app.
- The cards image copies its files (no bind mount): every server change needs `deploy-cards.sh`.

## Support

Skippy TV is free and MIT-licensed, and always will be. If it made your TV feel like a starship bridge, you can buy me a coffee —
entirely optional, nothing is gated.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/cascodigital)

## License

MIT — see [LICENSE](LICENSE).

Fonts: Orbitron and Rajdhani (SIL Open Font License). Logos: [Simple Icons](https://simpleicons.org) (CC0); brands
belong to their owners. Optional launcher on the Shield: Projectivy Launcher.
