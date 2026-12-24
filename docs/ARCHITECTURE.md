# Architecture and field notes

Everything below was measured on the real devices (from 2026-10-25 on; dated where it matters), not assumed.

## Hosts

| Host | Role |
|---|---|
| `<docker-host>` (Orange Pi 5, Docker) | `skippy-cards` container, port 8099 (capped at 1.5 CPUs). Jellyfin server and Glances (61208) since 3.0. |
| `<go2rtc-host>` (small x86 PC) | `go2rtc` for the patio camera (Tapo C206 facing the gate), stream `rua`, API/UI on 1984. |
| `<ha-host>` | Home Assistant. |
| `<shield-ip>` | NVIDIA Shield, living room. |
| `<fire-tv-ip>` | Fire TV Stick 4K (AFTMM), bedroom. |

## Data flow

```
Jellyfin (/Items, /UserItems/Resume, /Shows/NextUp) ┐
Home Assistant (/api/states, /api/services/light) ──┼─► skippy-cards (:8099)    ──► /feed.json + /c/*.png
go2rtc (/api/frame.jpeg?src=rua) ───────────────────┘          │                       │
                                                                │ /ponte, /api/lights   │
                                                                ▼                       ▼
                                                    Ponte (WebView UI)      Sync.java (Shield) → Watch Next
                                                                            home.html (Fire TV launcher)
go2rtc /api/stream.ts?src=rua&video=h264 ──► LiveCam.java (TS demux → MediaCodec → SurfaceView)
```

- `skippy-cards` renders cards in a **background thread** every 4 min (a cold render took ~16 s with Plex:
  library images + camera snapshot) and always answers `/feed.json` from cache (~30 ms).
  A light action resets the timer so the lights card redraws right away.
- Card art: the library backdrop (Jellyfin since 3.0) graded to navy/cyan, the show's transparent **clearLogo**, episode line,
  cyan progress bar, cut-corner HUD frame with scanlines.
- Lights allow-list: `sala` = `light.luz_da_sala` (dimmable, `brightness_pct`), `quarto` = `light.luz_quarto`,
  `cozinha` = the three kitchen relays together, `rua` = `light.luzes_do_patio` (the patio group).

## Shield (Android TV 11) — Skippy launcher as the system home (since 2026-10-25)

The same `Home` activity used on the Fire TV, with the living-room video (`assets/wallpaper-sala.mp4`) and a dock built
from whichever apps are installed (`DOCK_ALL` in `home.html`). On Android TV the home can be replaced for real:
the app enables its `HomeAlias` (HOME category) and `cmd package set-home-activity dev.skippy.channel/.HomeAlias`
makes the Home button instant. Android 11 needs `<queries>`/`QUERY_ALL_PACKAGES` or the app list comes back empty.
Projectivy's accessibility service (it intercepts Home) must be off. Back to Projectivy:
`cmd package set-home-activity com.spocky.projengmenu/.ui.home.MainActivity` and re-enable its accessibility service.

### Library orbit
`jf.widget()` + `GET /api/midia` (cached 60 s; `/api/plex` is kept as an alias for older APKs and the VIDAA page):
now playing, continue watching (progress), next episode, recently added and the week (episodes, films, the show
you binged), all from Jellyfin since 3.0 (`cards/plexw.py` did this for Plex until 2.x). Images go through `/img`,
an allow-listed proxy (a 32-hex item id and `Primary|Backdrop|Logo|Thumb` only), so the Jellyfin API key never
reaches the TV. The launcher shows it as a round glass capsule with the poster in a progress ring and a slowly
orbiting dot; slides change every 9 s. With Projectivy the same data becomes a card (`card_lib`). Every item
carries `open`, a `jf:<id>:<seconds>` intent that `Main.java` plays (see "Jellyfin playback" below).

### Live cards, cinema mode and card pages (2026-12-10)

- The feed can carry `live` on a card: `{kind: 'cam', over, snap}` or `{kind: 'energy', over, now, today, yday, peak}`.
  `over` is the same card rendered with `bare=True` (HUD only, transparent where the live part goes); `img` stays the
  full static card for older clients (Fire TV, Projectivy). The home stacks a live layer under or over `over`:
  the go2rtc frame (`/api/frame.jpeg`) re-fetched every 5 s with a crossfade, only while the home is visible
  (`onPause` → `window.onAway`), or an SVG reactor whose arc, comet and numbers animate in CSS.
- The solar card replaces the lights card only for a room whose own launcher asks (`node == sala` and `home=1`);
  every other client keeps the lights card. Lights stay reachable on the Bridge panel.
- Cinema mode: library cards carry `art` (backdrop through `/img`); focusing one cross-fades two full-screen
  layers over the video wallpaper, with a slow Ken Burns zoom and a navy veil for legibility. The dock keeps the
  plain wallpaper on purpose.
- Card pages: a card may carry `go` (an intent the new home prefers over `intent`). `/tempo` and `/energia` are
  server pages opened in `Page.java`, a bare 1920x1080 WebView scaled to the screen. Home Assistant's
  `/api/history/period/<start>` stops at start + 24 h unless `end_time` is given (the 7-day chart showed one day).
  The radar centre comes from `house.json` → `climate.location`, never from the page (the repo is public).
- CPU on the Shield (app + WebView, of 400 %): 86-124 % without the CSS animations, 114-148 % with them; most of it
  is the video wallpaper. A shine sweeping the focused card was removed: it looked heavy and added nothing.
- Media for the README is captured in "demo mode": while `/data/demo_blur` exists the server blurs every camera
  frame it hands out (card image and the live tile via `/camblur.jpg`). Remove the file afterwards.

## Skippy Central (2.0, 2026-12-13) — the Shield's home

Measured on the Shield (Android TV 11), not assumed:

- **Home**: `HomeAlias` (category HOME) targets `.Hub`. `com.google.android.tvlauncher` has HOME priority 2 and wins
  over `set-home-activity` whenever it is enabled, so it is kept `disable-user`. `Hub` is `singleTask`; on
  `onNewIntent` with category HOME it calls `onHomePressed()` (go to the top of Início) unless an app was opened in
  the last 6 h (`away` flag, cleared in `onResume`), in which case the page keeps its place. Back never finishes it.
- **Back inside Jellyfin/YouTube** cannot be taken over (the apps keep it).
  Home is the way back, and it works because Central is the home.
- **Plex deep links (2.x, removed in 3.0)**: `ACTION_VIEW https://watch.plex.tv/<type>/<slug>` opened the detail
  page (one more OK played); Plex Companion (`:32500`) did not listen on this Shield, so there was no remote play.
  Jellyfin's Sessions API has it, which is one reason for the switch.
- **WebView viewport**: the page is laid out at 1920x1080 and the WebView is scaled to the screen, but the CSS
  viewport reports about 1640 px; anything placed with `right:` or `left:50%` lands wrong. Every element uses fixed
  `left` + width.
- **Keys**: the Shield swallows `KEYCODE_MENU` before the app (nothing reaches `dispatchKeyEvent`). Holding OK
  arrives in the WebView as a second `keydown` without a `keyup` in between and with `repeat=false`, so "hold" is
  detected as a repeated keydown or 600 ms, whichever comes first.
- **Trailers** (3.0): the local library has no trailer files. `jf.trailer()` takes the item's `RemoteTrailers`
  (YouTube links from TMDb) or, without one, `ytsearch1:"<original title> <year> filme|série trailer"`, and
  resolves it with yt-dlp to an MP4 **without audio**, at most 720p: YouTube no longer offers progressive MP4 with
  audio for most videos (measured 2026-12-20), and the hero plays muted anyway. The full-screen trailer with sound
  opens the same video in the YouTube app. Episodes use their series' trailer. Cached 3 h. 2.x took them from
  Plex's metadata service (`metadata.provider.plex.tv/library/metadata/<id>/extras`).
- **YouTube**: yt-dlp `extract_flat` on `/playlist?list=WL`, `/feed/subscriptions`, `/feed/history`,
  `/playlist?list=LL`, `/` and `/feed/playlists`, every 15 min. Flat entries carry no date at all
  (`upload_date`, `timestamp` and `release_timestamp` are `None`), so dates come from `"uploadDate"` in each watch
  page (12 in parallel: 336 videos in 49 s the first time, then only new ones). Search is `ytsearch24:`, with
  dates filled in the background.
- **Boot**: the Shield starts the home before Wi-Fi; `onReceivedError` on the main frame now shows a waiting
  screen and retries every 3 s (proved by stopping the container: back by itself ~3 s after `docker start`).
- **Screensaver**: `Dream.java` (`BIND_DREAM_SERVICE`) shows `/dream`. The delay is `system screen_off_timeout`
  (needs `appops … WRITE_SETTINGS allow`) and on/off is `secure screensaver_enabled` (needs
  `pm grant … WRITE_SECURE_SETTINGS`); both grants are lost on a clean reinstall.
  If the TV was on the now-playing screen in the last 60 s, `/dream` redirects to groupie's rest mode (`music.descanso`).
- **House** runs in `Page` with `keep=true` so it survives under Ponte/weather/energy, and calls
  `WebView.onPause/onResume` so its timers stop while hidden (the JS also checks `document.hidden`).

## Jellyfin playback (3.0, 2026-12-20)

Measured on the Shield with the official Jellyfin Android TV app (`org.jellyfin.androidtv`):

- **The app only listens while it is in the foreground.** With the app in the background its session disappears
  from the server's `/Sessions`, so it cannot be told to play. Central (`playJf` in `hub.html`) and the card
  trampoline (`Main.playJellyfin`, for `jf:<id>:<seconds>` intents) therefore launch the app first and then call
  `GET /api/hub/play?id=<item>&off=<s>`.
- `jf.play()` polls `/Sessions` every 0.4 s, up to 12 s, for a session that `SupportsRemoteControl`, whose client
  is "Jellyfin for Android…" and whose `RemoteEndPoint` is the IP that asked (that is how it finds the right box).
  The session typically shows up ~1.5 s after the launch. It then sends
  `POST /Sessions/<id>/Playing?playCommand=PlayNow&itemIds=<item>&startPositionTicks=<off × 10⁷>`.
- About 1 start in 6 ignored the start position and began at zero (measured), so for resumes over 30 s it checks
  the session 4 s later and sends `POST /Sessions/<id>/Playing/Seek` if the position is more than 30 s short.
- **Resume position**: the page's library is cached 90 s, so it can be behind. Before playing, the server reads the
  item's `PlaybackPositionTicks` and uses it when it is newer (later) than what the page sent. Playback starts 3 s
  before the saved point.
- Central reports the installed Jellyfin app version (`/api/hub/client`), so a missing app is visible on the server.
- **Trailers and heat**: resolving one trailer is yt-dlp plus deno (YouTube's JS challenges), about 2 cores for
  6-9 s. A server-side loop that pre-warmed trailers took the ARM board to 80-87 °C (normal: 64-66 °C). 3.0 drops
  the loop: the page asks for a trailer only after the focus has stayed 1.5 s on a title (scrolling a row fires
  nothing), and `docker-compose.yml` caps the container at `cpus: "1.5"`.

## Central 3.1 (2026-12-22)

### Row shapes

`LOOK` in `hub.html` maps a row to a shape and `STEP` holds each shape's column width: `cont` → slices, `ytcont` →
circles, `wl` and `subs` → list, `recent` → logos. Everything else keeps the poster or video card. To change a row's
look, change its entry in `LOOK`.

### Two languages

- Interface strings are written in place as `TX('pt', 'en')`. The language is the `lang` setting (`auto`, `pt`, `en`);
  `auto` uses the WebView's language. `?lang=en` forces it for one page load.
- `cards/en.py` attaches an `en` block to each item (title, summary, genres, episode names, logo, poster), and `loc()`
  in the page picks the text. Series come from Sonarr, movies from Radarr, images from Jellyfin's `RemoteImages`.
- A background sweep runs every 30 min, caches in `/data/en.json` (`EN_CACHE`) and refreshes each title weekly. Titles
  without a match stay in the library's language.
- The other screens (3.1.1) load `/i18n.js`, which reads Central's setting from `localStorage` (same app, same
  origin). A device that never opened Central stays in Portuguese. Fixed HTML text uses `data-en`; strings in scripts
  use `TX('pt', 'en')`; room and device names go through `NM()`, filled from `names_en` in `house.json`.
- Each line in `quips.py` is a `(Portuguese, English)` pair; `/api/quip?lang=en` picks the second. The history that
  avoids repeats is shared by both languages. `/api/hub/pausa?lang=en` does the same for the pause panel's facts.
- The classic home, its server-drawn cards and the VIDAA pages are Portuguese only.

### Continue watching when watched episodes are deleted

Jellyfin's Next Up is computed from watched episodes that still exist. Delete the watched file and the series drops
out of the row. `jf.after_deleted()` fixes that with a small register that your cleanup job writes **before** deleting,
at `/data/vistos-apagados.json` (`JF_WATCHED`). It holds the last watched episode of each series, and Central shows the
first later unwatched episode on disk:

```json
{"<Jellyfin series id>": {"s": 4, "e": 6, "ts": 1797880500, "title": "Series name"}}
```

`s` and `e` are season and episode, `ts` is when it was watched (Unix seconds) and `title` is only used in logs.
Entries older than 112 days are ignored. Without the file, nothing changes. The cleanup job itself is not part of this
repository.

### What made scrolling slow

Measured with `dumpsys gfxinfo dev.skippy.channel` over a fixed sequence of remote keys (95th percentile):

| Movement | New rows, first draft | 3.1 |
|---|---:|---:|
| Sideways | 200-250 ms | 14-17 ms |
| Down | 105 ms | about 26 ms |
| Up | 200 ms | about 27 ms |

What helped: moving the slices with transforms instead of animating their width; posters requested at the size they
are drawn; the background zoom paused while navigating (`body.nav`); hero changes held back during fast key presses.
With the page idle, only the trailer video draws. 3.0.0 itself was not measured.

### Accessibility service after `force-stop`

`am force-stop dev.skippy.channel`, and sometimes a reinstall, leaves the pause panel's service listed as crashed.
Writing the setting again is not enough. Delete it, turn accessibility off, wait, then set both:

```bash
adb shell settings delete secure enabled_accessibility_services
adb shell settings put secure accessibility_enabled 0
sleep 2
adb shell settings put secure enabled_accessibility_services dev.skippy.channel/dev.skippy.channel.Pausa
adb shell settings put secure accessibility_enabled 1
adb shell dumpsys accessibility | grep -E "Bound services|Crashed services"
```

This replaces the list of enabled services; add any others you use to the same line, separated by `:`.

## Pause telemetry (3.0, 2026-12-20)

`Pausa.java` (accessibility service, label "Skippy // Pausa") + `cards/pausa.html` + `jf.pausa()`.

- **Pause signal**: the Jellyfin app does **not** publish play/pause to Android's MediaSession (it stays at
  `state=0`, measured), but it reports to the server within ~2 s. So the service checks which app is in the
  foreground (`UsageStatsManager` events, the same technique as `Watch.java`; needs `GET_USAGE_STATS`) and, only
  while Jellyfin is in front, asks `GET /api/hub/pausa?leve=1` every 1.5 s. The light answer is just
  `{"p": true|false}` from `/Sessions` for the requesting IP.
- **Why accessibility**: the first version covered Jellyfin's audio/subtitle menu. An accessibility service with
  `flagRequestFilterKeyEvents` sees every remote key without consuming it (`onKeyEvent` returns `false`, Jellyfin
  receives everything): any key hides the panel at once, and it returns 5 s after the last key if still paused
  (`QUIETO`). `canRetrieveWindowContent` is `false`: it never
  reads the screen.
- **Window**: `TYPE_ACCESSIBILITY_OVERLAY` with `FLAG_NOT_FOCUSABLE | FLAG_NOT_TOUCHABLE`, a transparent 1920x1080
  WebView scaled to the screen. The page draws only a band in the middle (top 212 px, height 520 px): with the
  video paused, Jellyfin keeps its title at the top and its controls at the bottom, and the band repeats neither.
  The page is reloaded on every pause (fresh data, no timers running during playback) and refreshes itself every
  15 s while shown.
- **TV output**: the service passes the current `Display.Mode` (physical size and refresh rate) and the display's
  HDR capabilities as `?disp=3840x2160@23.976,HDR10,...`. The page calls the rate matched when `Hz / fps` is within
  0.004 of an integer (TAXA CASADA), otherwise SEM CASAR and a hint to enable Jellyfin's "Refresh rate switching".
- **Play method**: Jellyfin calls it "Transcode" even when it only re-wraps the streams. The page splits it using
  `TranscodingInfo.IsVideoDirect/IsAudioDirect`: Direct Play / Direct Stream; **Remux** (both copied; e.g. Dolby
  Vision or HDR10+ to a TV without them, reason `VideoRangeTypeNotSupported`, goes out as HDR10 with nothing
  converted); audio converted; video re-encoded (hardware type or CPU). `TranscodeReasons` are translated.
- **Server**: Glances API v4 (`/api/4/quicklook`, `/api/4/sensors`, `GLANCES_URL`), 2 s timeout; without Glances
  the server box just shows dashes.
- **"Skippy says"** rotates every 9 s: technical warnings first (re-encoding, rate not matched, server ≥ 80 °C),
  then `_fatos()` lines from the library (tagline; episode number and how many are still ahead in the season; studio;
  the director's and up to 8 actors' other movies/series in your library, best rated first; critic and community
  score). Cached per item (200 items).
- **Fire TV**: not supported. Fire OS never bound a third-party accessibility service in our tests (see the Fire TV
  section), and this panel depends on one.
- Enable: `settings put secure enabled_accessibility_services dev.skippy.channel/dev.skippy.channel.Pausa`,
  `settings put secure accessibility_enabled 1`, `appops set dev.skippy.channel GET_USAGE_STATS allow`.

## Shield with Projectivy (lighter option)

- Launcher: Projectivy 4.72 (Premium) with the animated MP4 as wallpaper and the Skippy icon pack.
- Cards above the dock: Projectivy only puts **Watch Next** above the dock, so `Sync.java` publishes the
  feed both to Watch Next and to a preview channel (the channel is hidden in Projectivy). In Projectivy's
  Watch Next settings every other app is unticked, so only Skippy cards show.
- **Card click**: Projectivy rewrites the intent's package to the card's owner app, so every card opens
  `dev.skippy.channel/.Main` with `S.go=<url>` + `S.pkg=<app>` and `Main` forwards it.
  Movie and episode cards carry `S.go=jf:<id>:<seconds>`: `Main` opens the Jellyfin app and asks the server to
  play that item in it (see "Jellyfin playback"). A series card plays its next episode.
- Applying things without touching the remote:
  - wallpaper: `am start -a android.intent.action.VIEW -t video/mp4 -d content://media/external/video/media/<id> -n com.spocky.projengmenu/.ui.launcherActivities.SetBackgroundActivity --grant-read-uri-permission`
  - icon pack: `am start -a tv.projectivy.APPLY_ICONPACK -n com.spocky.projengmenu/.ui.launcherActivities.ApplyIconPackActivity` + OK
- Projectivy settings that matter: Cards → *Custom icon color* = none (otherwise it tints the banners),
  *Color override* = none; program cards *Show label* off.

## Live camera: why a hand-made player

| Tried on the Shield | Result |
|---|---|
| go2rtc WebRTC/MSE inside the WebView | ~115 % CPU (software decode), freezes when RAM is short; MSE already broken since Chrome 154 |
| `MediaPlayer` + RTSP | native NuPlayer crash |
| `MediaPlayer` + HLS (go2rtc serves fMP4 HLS) | error `-1004` |
| `MediaPlayer` + MPEG-TS | works, but ~7 s of fixed buffering |
| **`LiveCam`: TS demux → `MediaCodec`, render immediately** | **~1 s (the camera's own delay), 7-20 % CPU** |

The camera's on-screen clock was compared with the real clock to measure latency; the camera clock itself
was verified against a go2rtc JPEG snapshot. After 3 failures `LiveCam` gives up and the page falls back to
go2rtc's WebRTC player in an iframe (go2rtc's websocket only accepts its own origin, hence the iframe).

Bridge UI: the WebView is transparent; the page cuts a hole matching the panel's clipped corners
(`clip-path` with `evenodd`) and tells the app where the video goes with `Skippy.video(x, y, w, h)`
(fractions of the screen; full screen = `0,0,1,1`). Leaving the panel finishes the activity, so go2rtc
drops to 0 consumers.

Remote control: ▲▼ move between lights, OK toggles, the living-room dimmer is a **separate bar** under its
card (◀▶, 10 % steps), ◀ on any light goes to the camera, OK on the camera = full screen, Back leaves.
(The first version had the dimmer on the card itself; ◀ then OK switched the light off by accident.)

## Fire TV Stick 4K (Fire OS 6.7.1.1 = Android 7.1.2, API 25)

- Projectivy 4.72 requires Android 10, preview channels need Android 8 → a custom launcher (`Home.java`):
  `MediaPlayer` looping `assets/wallpaper.mp4` on a SurfaceView + `assets/home.html` in a transparent WebView.
  JS bridge `Launcher.apps()/launch()/open()`; app banners come from the system or from the theme.
- **The Home button cannot be taken over cleanly.** All measured:
  - third-party accessibility service (Projectivy's method): never bound by Fire OS (`settings put` is
    ignored; a value written with `content insert` sticks but the service is not bound) — the same service
    binds instantly on the Shield;
  - `cmd package set-home-activity`: says Success, Amazon stays home (priority 950);
  - `pm disable-user com.amazon.tv.launcher`: `Cannot disable a protected package`;
  - the shell cannot even toggle components of our own app (`Shell cannot change component state`) —
    the app enables its own components.
- What ships: **`Watch.java`**, a foreground service that reads `UsageStatsManager` events every 400 ms.
  Fire OS publishes the "moved to foreground" event ~1-1.5 s late, so it scans a 5 s window and tracks the
  newest event seen. When `com.amazon.tv.launcher/.ui.HomeActivity_vNext` comes forward it starts `Home`.
  Android 7 blocks background activity starts for 5 s after a Home press → in practice: Home → Amazon for
  ~5 s → Skippy. 4 relaunches in 5 s = loop → pauses 5 min. The *Amazon screen* tile pauses it 60 s.
- Boot: Fire OS does not record its own home in usage stats at boot and delivers `BOOT_COMPLETED` late;
  `Watch` opens Skippy 8 s after it. Measured: Skippy up ~1.5 min after power-on.
- Fallback: a "Skippy" banner in the Amazon app row (`FireIcon` alias; disabled in the manifest and enabled
  by the app itself only on `AFT*` models, so it does not duplicate on the Shield).
- Settings: the main settings menu lives inside the Amazon launcher (`com.amazon.tv.launcher/.ui.SettingsActivity`,
  what the dock *Ajustes* opens). Standalone screens that open from outside: Network, Applications,
  Controllers & Bluetooth, My Fire TV (`com.amazon.tv.settings.v2/.tv.*`). Display & Sounds, Preferences,
  Accessibility and Account require `com.amazon.tv.permission.LAUNCHER_SETTINGS` (signature|amazon).
- Amazon WebView 118 quirks: `setInitialScale(1)` means 1 % zoom; without it the page renders at 2×.
  The app sets `setInitialScale(100 * screenWidth / 1920)`. `innerWidth` lies (2201 on a 1920 screen),
  `visualViewport.width` is right — never scale the page by `innerWidth`.

## Both devices

- **Doze cuts the app's network while the TV is off** (`dumpsys netpolicy`: `REJECT_ALL`), so the feed sync
  timed out only inside the app while the shell could connect. Fix (persists across reboots, not across a
  clean reinstall): `adb shell dumpsys deviceidle whitelist +dev.skippy.channel`.

## Skippy's mouth (screen only, never sound)

`cards/quips.py` reads the house every 15 s (all Home Assistant states, one hour of patio-camera motion history,
Jellyfin sessions, the clock) and turns it into one-liners with a priority. `GET /api/quip` returns
`{text, mood}` (`normal` cyan, `alerta` red, `rara` gold). Used by the Bridge panel ("TRANSMISSÃO",
typed letter by letter every 20 s), the Fire TV home (line above the cards, every 30 s) and the
"Ponte // Sala" card (its frame turns red/gold with the mood).

- Priority bands: live motion at the gate (100, but only if it is not a windy day — the Tapo fires 30+ times
  an hour when the palm tree moves, so then it jokes about the palm tree instead), date eggs (90-95),
  door open > 20 min (85), Jellyfin playing/paused (80), 1-5 am (75), lights/climate/weekday (40-65),
  personality lines (10). Below 85 it mixes the hottest topic, another real fact and personality, and
  always picks the line said longest ago.
- `binary_sensor.tapo_c206_person_detection` sticks at `on` (measured): the code uses `motion_alarm`.
- The cards loop re-renders right away when motion or the door changes (checked every 20 s), not only
  every 4 min. The camera card gets a red "MOVIMENTO NA RUA" strip, or a "último movimento há N min" tag.

### Which room is watching
The server maps the requesting IP to a room (`NODES` in `cards/app.py`, built from `devices[]` in `house.json`: Shield IP = living room,
Fire TV IP = bedroom), so `/api/quip` and `/feed.json` know who is asking. Room lines: bedtime jokes in
the bedroom after 23 h, "you are in the bedroom and the living-room light is on", dimmer hints in the living room.
The Shield home is Projectivy (no free text), so the living room gets an extra first card, **"Skippy diz"**,
with the line in large type (`card_quote`); the Fire TV home shows the line as text above the cards.

### Refresh times
The cards loop checks motion, the door and the four lights every 20 s and re-renders right away when any
changes; otherwise every 4 min. The Fire TV home polls `/feed.json` every 30 s (served from cache) and on every
return to Home; the Shield app syncs Watch Next every 2 min (`setRepeating`). Typical: a light switched by hand
shows up in ~20-40 s on the Fire TV and within ~2 min on the Shield.

### Easter eggs
- **Konami code** (↑↑↓↓←→←→) on the Bridge panel: *Protocolo Elder* — red alarm, fake planetary takeover
  typed out, then "não toquei em nada". On the Fire TV home: a hyperspace jump. Screen only; nothing in
  the house is touched.
- **◀◀◀ on the camera** (Bridge panel): *Modo Mira* — the live camera goes full screen with a rotating
  reticle and a target box that "classifies" made-up threats (palm tree, the neighbour's cat…).
- 3 min without touching the remote on the Bridge panel: Skippy complains; the next key, he welcomes you back.
- 1-in-120 legendary golden lines; 11:11, 13:37, midnight, Christmas, New Year, Friday the 13th.
- Test without a remote: `/ponte?egg=elder`, `/ponte?egg=mira`.

## Build gotchas

- No Gradle: `aapt2 compile/link` → `javac -source 8 -target 8` (+ `core-lambda-stubs.jar` on the bootclasspath) → `d8` → `zipalign` → `apksigner`.
- `d8` from build-tools 34 crashes (`NullPointerException … String.length()`) on **non-static inner and
  anonymous classes** → use static nested classes, top-level classes or lambdas.
- `d8 --min-api 25`: the default dex 038 does not load on Android 7 (`Unrecognized version number … 0 3 8`).
- The cards Docker image copies its files (no bind mount): rebuild on every change.

## Requests (4.0)

`cards/arr.py`, routes `/api/arr/*`, UI in the "pedidos" block of `hub.html`.

- **Search** asks Radarr and Sonarr `lookup` and, at the same time, Jellyfin's `RemoteSearch` (TMDb) in Portuguese: that gives translated
  titles without another key, and finds what the lookups miss ("Duna" does not return *Dune* in Radarr). What Jellyfin already has is
  dropped by TMDb/TheTVDB id; a series stays when seasons are missing.
- **Quality profile**: "Skippy TV" is created on the first request and corrected when a setting changes. The size limit is a custom format
  with a `SizeSpecification` and score -10000. A new custom format shows up in the other profiles with score 0, which has no effect.
  Radarr's own quality sizes are per minute and global, so they cannot say "50 GB per movie". CAM and telesync are never accepted.
- **State** is read from Radarr/Sonarr (queue, files, command) when the Search tab is open; nothing polls in the background. Their queue
  refreshes about once a minute, so the percentage moves in steps. "Not found" appears 75 s after the search command ends.
- **Identity**: new titles get `[tmdbid-…]` / `[tvdbid-…]` in the folder name, which Jellyfin reads. A file that arrived but is not in Jellyfin
  under the expected id after 2 minutes is looked up by its folder and re-identified once (`_identify`).
- **"Recently added" order** follows Jellyfin's date. With "Use file creation date" (Dashboard → Libraries → Display) a new download can show up
  with the date of the original file; choose "Use date scanned into the library".
- **Cancel** removes the download, stops monitoring, and deletes the title only if the request created it and no file arrived.
- POSTs need the header `X-Skippy: 1`, so a web page open in a browser on the LAN cannot send them.
