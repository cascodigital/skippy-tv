# How it works

Which piece does what, and where the code is. Measurements and device quirks are in [ARCHITECTURE.md](ARCHITECTURE.md).

```
Jellyfin (Items, Resume, NextUp, Sessions, images) ┐   jf.py: library, play, sessions, trailers, pause telemetry
YouTube (yt-dlp + browser cookies) ────────────────┤   hub.py: YouTube rows, search, upload dates
Glances (server CPU, memory, temperature) ─────────┤
Home Assistant REST (/api/states, lights) ─────────┼─► skippy-cards (Python, Docker, :8099) ──► /feed.json, /c/*.png, /api/quip, /api/midia,
                                                   │                                              /tempo + /api/tempo, /energia + /api/energia, /img
go2rtc (/api/frame.jpeg snapshot) ─────────────────┘          │                                   │
                                                               │ /ponte, /api/lights, POST /api/light
                                                               ▼                                   ▼
                                              Bridge panel (WebView over a SurfaceView)   Launcher (Home.java + assets/home.html)
skippy-cards /hub + /api/hub/lib|show|play|yt|search|trailer, POST /api/hub/mark ──► Hub.java (Central, the system home since 2.0)
skippy-cards /pausa + /api/hub/pausa ──► Pausa.java (accessibility overlay over the paused Jellyfin player)
skippy-cards /casa ──► Page.java (House)      /dream ──► Dream.java
go2rtc /api/stream.ts?src=<stream>&video=h264 ──► LiveCam.java (TS demux → MediaCodec → SurfaceView)
```

- **Skippy Central** (`cards/jf.py`, `cards/hub.py`, `cards/hub.html`, `channel-app/…/Hub.java`): the server
  keeps a 90 s cache of the Jellyfin library (`/Items` for movies, series and episodes, `/UserItems/Resume`,
  `/Shows/NextUp`, latest additions) and serves posters, backdrops and logos through the allow-listed `/img`
  proxy (a 32-hex item id and one of four image kinds; cached a day on the box), so the API key never reaches the
  TV. A background thread reads the YouTube rows with yt-dlp every 15 min and fills upload dates from each video
  page once (cached in `data/yt-dates.json`). The page is one WebView laid out at 1920x1080; `Hub.java` is the
  `HOME` activity and exposes a small bridge (`view`, `launch`, `ver`, `apps`, `casa`, screensaver settings).
  Movies and episodes: the page launches `org.jellyfin.androidtv`, then calls `/api/hub/play`; the server waits
  (up to 12 s) for that box's Jellyfin session to appear in `/Sessions` (matched by IP), sends it `PlayNow` with
  the start position and, if it started more than 30 s early, a `Seek` 4 s later. YouTube opens with
  `ACTION_VIEW` on `youtube.com/watch` in the YouTube app. Trailers (`/api/hub/trailer`, cached 3 h): the item's
  `RemoteTrailers` YouTube links, else a YouTube search, resolved with yt-dlp to a 720p video-only MP4, played
  muted in a `<video>` behind the hero; there is no pre-warming loop.
- **Pause telemetry** (`cards/pausa.html`, `jf.pausa()`, `channel-app/…/Pausa.java`): see
  [Pause telemetry](SCREENS.md#pause-telemetry). `/api/hub/pausa?leve=1` answers only `{"p": true|false}` for the
  requesting IP's Jellyfin session; without `leve` it returns the whole panel (streams, play method, transcode
  info, Glances stats and the "facts" lines from `_fatos()`, cached per item).
- **House** (`cards/casa.html`, `GET /api/casa`): one JSON with every house value the screen needs, read from
  Home Assistant and cached 4 s. It runs in `Page.java` with `keep=true` (it stays alive under the
  camera/weather/energy pages and pauses its timers when hidden).
- **skippy-cards** (`cards/`) is a small Python HTTP server in Docker. It renders the cards in a background thread
  (a cold render takes several seconds because of the library images and the camera snapshot) and always answers
  `/feed.json` from cache. It checks motion, the door and the lights every 20 s and re-renders when one changes,
  otherwise every 4 min. The Home Assistant token and the Jellyfin API key never leave the server; library images
  go through the allow-listed `/img` proxy. `docker-compose.yml` caps the container at 1.5 CPUs (yt-dlp for
  trailers used to heat the small ARM server).
- **Status line** (`cards/quips.py`): the server rebuilds its view of the house (all Home Assistant states, one
  hour of camera motion history, Jellyfin sessions, the clock) at most every 15 s (context cache in `cards/app.py`).
  `GET /api/quip` returns `{text, mood}` with mood `normal` (cyan), `alerta` (alert, red) or `rara` (rare, gold).
  The Bridge panel ("TRANSMISSÃO", transmission) fetches a new line every 20 s and the launcher home every 30 s.
  Priorities: live motion at the gate (ignored on windy days, when a palm tree triggers the camera dozens of times
  an hour), dated lines (11:11, 13:37, Christmas, Friday the 13th), a door left open after 11 pm, something playing in Jellyfin,
  late night, then sky (sunset, wind, UV, clouds), solar output, the viewing week, lights, climate and personality
  lines, plus a 1-in-120 "legendary" line. Below the alert level the picker draws a topic first, skipping the
  topics of the last two lines. Lines come in Brazilian
  Portuguese and English.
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

Every measurement and device quirk is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Repository layout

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
│   │                   /api/midia, /api/tempo, /api/energia, /hub, /api/hub/*, /img, /pausa, /casa, /api/casa,
│   │                   /dream, /health
│   ├── jf.py           Jellyfin client: library, show, continue/next up, play on the TV app, images, trailers,
│   │                   mark watched, the home widget, pause telemetry (pausa(), _fatos())
│   ├── en.py           English titles, summaries, genres, logos and posters (Sonarr, Radarr, Jellyfin)
│   ├── arr.py          requests: search, own quality profile, progress (Radarr, Sonarr)
│   ├── i18n.js         language of the other screens (follows Central's setting)
│   ├── hub.py          Central YouTube data: rows, saved positions, search, upload dates (yt-dlp)
│   ├── music.py        Music tab: Music Assistant, groupie proxy, cover cache, lyrics choice
│   ├── sendspin.js     Music Assistant player for the page (built by tools/sendspin/build.sh)
│   ├── hub.html        Skippy Central UI (tabs, submenu, grid, search, item menu, settings)
│   ├── pausa.html      pause telemetry band (SKIPPY // TELEMETRIA)
│   ├── casa.html       House screen: camera, energy flow, climate, lights, doors, A/C, top consumers
│   ├── dream.html      screensaver page (library artwork, Ken Burns; groupie's top artists if music was paused)
│   ├── tempo.html      weather page: now, RainViewer radar over Esri dark tiles, next 24 h, 6 days
│   ├── energia.html    energy page: live reactor, today's curve, last 7 days
│   ├── quips.py        status-line logic: reads the house and picks a line
│   └── ponte.html      Bridge panel UI (D-pad driven)
├── channel-app/        Android app dev.skippy.channel (plain Java, no Gradle)
│   ├── src/…/Hub.java      Skippy Central: the system home on the Shield since 2.0 (WebView + bridge)
│   ├── src/…/Pausa.java    pause telemetry: accessibility overlay over the paused Jellyfin player
│   ├── src/…/Dream.java    screensaver (DreamService showing /dream)
│   ├── src/…/Home.java     the classic launcher: looping video wallpaper + assets/home.html in a WebView
│   ├── src/…/Watch.java    Fire TV: brings the launcher back when the Amazon home shows up
│   ├── src/…/Ponte.java    Bridge panel: transparent WebView over a SurfaceView
│   ├── src/…/Page.java     full-screen WebView for /tempo, /energia and /casa (House keeps running underneath)
│   ├── src/…/LiveCam.java  MPEG-TS demuxer → MediaCodec (low-latency live camera)
│   ├── src/…/Sync.java     pulls the feed → Watch Next + preview channel (Projectivy option, Android 8+)
│   └── src/…/Main.java     card click trampoline (Projectivy rewrites the card intent package); plays jf: cards
├── vidaa/              Hisense VIDAA: web home, nginx, MQTT bridge, deploy script (docs/VIDAA.md)
├── fonts/              Orbitron, Rajdhani (SIL OFL)
└── logos/              Simple Icons SVGs and a few drawn ones
```
