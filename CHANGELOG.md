# Changelog

## Unreleased

- Added an offline Android TV picture guide with a remote-friendly introduction, separate SDR and HDR10 menus, and 15 selectable tests per format. Each test pairs a 12-second example with a five-minute reference pattern. Central opens the installed guide or offers the Jellyfin editions. [Build and usage](docs/PICTURE-GUIDE.md).

## 3.0.0 — 2026-12-21 — Plex replaced by Jellyfin

The library behind Skippy Central and the classic home now comes from a **Jellyfin** server instead of Plex, and
playback happens in the official Jellyfin Android TV app, started and positioned by the server. Jellyfin is free
and open source, needs no Plex Pass, and its API exposes everything needed for the new **pause telemetry** panel;
Central already replaced Plex's UI, so Plex's nicer interface no longer mattered.

![The pause telemetry band](docs/screenshots/pause-telemetry.jpg)

### Added
- **Jellyfin client** (`cards/jf.py`, env `JF_URL`, `JF_KEY`, `JF_USER`): library, series with seasons and
  episodes, continue watching (Resume + Next Up, ordered by last use), new arrivals, the home widget, images through
  the `/img` proxy (the API key stays on the server), trailers and mark watched/unwatched.
- **Play on the TV app**: OK on a movie or episode opens `org.jellyfin.androidtv` and `GET /api/hub/play` tells
  that box's Jellyfin session to `PlayNow` at the saved position (3 s before it), with a `Seek` 4 s later if the
  app started from zero. Movie and episode cards on the classic home do the same through `Main.java`
  (`jf:<id>:<seconds>`).
- **Pause telemetry** ("SKIPPY // TELEMETRIA", `Pausa.java`, `cards/pausa.html`, `/pausa`, `/api/hub/pausa`):
  while the Jellyfin player is paused on the Shield, a band in the middle of the screen shows video (codec,
  profile, level, HDR type, bit depth, fps, bitrate, colour), audio (codec, Atmos, language, channels, bitrate,
  tracks), subtitles, the file (size, container, disk), the play method (Direct Play / Remux without conversion /
  audio converted / video re-encoded, with Jellyfin's reasons), the TV output mode and whether its refresh rate
  matches the content's fps, server CPU/memory/temperature from Glances (`GLANCES_URL`), and a rotating
  "Skippy says" line: technical warnings first, then facts about what is playing from your own library (episode
  N of M in the season, studio, other titles of the director and actors in your library, tagline, critic score).
  Any remote key hides it; it returns 5 s after the last key if still paused. It is an accessibility overlay
  (`TYPE_ACCESSIBILITY_OVERLAY`, not focusable or touchable; keys are observed, never consumed). Enable it with
  the three `adb` commands in the README. Not supported on Fire TV.
- `/api/hub/client`: Central reports the installed Jellyfin app version to the server.
- README tip: Jellyfin app → Settings → Playback → "Refresh rate switching" so 23.976 fps content plays at
  23.976 Hz (the panel shows TAXA CASADA).

### Changed
- Central, the classic home widget and cards, the screensaver and Skippy's lines read Jellyfin instead of Plex.
  `/api/hub/plex` → `/api/hub/lib` and `/api/plex` → `/api/midia` (the old paths still answer for clients loaded
  before the update); `/plex/img` → `/img`.
- Trailers come from the item's Jellyfin `RemoteTrailers` (TMDb YouTube links) or a YouTube search, resolved with
  yt-dlp **on demand**, about 1.5 s after the focus settles on a title, as a 720p video-only MP4 (the full-screen
  trailer with sound opens in the YouTube app).
- `docker-compose.yml` caps the cards container at 1.5 CPUs.
- `.env` takes `JF_URL`, `JF_KEY`, `JF_USER` (and optionally `GLANCES_URL`) instead of `PLEX_TOKEN`/`PLEX_MID`/
  `PLEX_URL`.

### Removed
- Plex support: `cards/plexw.py`, `watch.plex.tv` deep links, Plex metadata-service trailers and the `plex.*`
  keys of `house.json`.
- The server-side trailer pre-warm loop: each trailer costs yt-dlp + deno about 2 cores for 6-9 s, and the loop
  kept the small ARM server at 80-87 °C.

### Fixed
- Resume started about 30 s early: the page's library is cached 90 s, so its position could be stale. The server
  now checks the item's saved position before playing and uses it when it is further along.
- Trailers for episodes looked up the episode instead of the series; the trailer key for an episode is now its
  series id.

## 2.0.0 — 2026-12-13 — Skippy Central

The living-room box no longer boots into a launcher with cards: it boots into **Skippy Central**, one screen for
the Plex library, the YouTube account and live TV, and a separate **House** screen. Central is built around Plex
and YouTube (see "Is this for you?" in the README); the classic home is still shipped and still runs the Fire TV
and the VIDAA set.

### Added
- **Skippy Central** (`cards/hub.py`, `cards/hub.html`, `Hub.java`), the system home on Android TV
  (`HomeAlias` now targets `.Hub`):
  - tabs Início, Filmes, Séries, YouTube, Globo ao vivo, ⚙ Apps, ⌕ Buscar and ⌂ Casa;
  - Plex: continue watching, next episodes, series in progress (Plex's Continue Watching first), new arrivals,
    top rated, posters, clearLogos and art through the image proxy, seasons and episodes for each series;
  - Movies/Series submenu (Destaques · Todos · Não vistos/Não começadas · top genres) and an all-titles **grid that
    fits on one screen**;
  - YouTube with yt-dlp and browser cookies: Recommended, Watch later, New from subscriptions, History, Liked and
    up to 10 playlists, refreshed every 15 min; **fuzzy upload dates** on every video (cached on disk);
  - **search** across Plex (instant) and YouTube with an on-screen keyboard;
  - **muted trailer** in the hero after N seconds on a movie or series, from Plex's metadata extras;
  - **hold OK** item menu: play/continue, open series, full-screen trailer, mark watched/unwatched in Plex,
    more from the same channel;
  - Central settings: screensaver delay (writes Android's settings), cover size with a live preview using the
    library's own posters, trailer delay;
  - Home from any app returns to Central where you were; Home inside Central goes to the top.
- **House screen** (`cards/casa.html`, `GET /api/casa`, `casa` block in `house.json`): camera, energy flow
  sun → house ↔ grid, climate, light toggles, doors, air conditioners, top consumers, summary chips, house-only
  Skippy lines (`/api/quip?where=casa`).
- **Screensaver** (`Dream.java`, `cards/dream.html`): the library's artwork with a slow zoom, logo, clock and date.
- `Page.java` bridge (`Casa.open`, `Casa.back`) and `keep=true`, so House stays under the pages it opens.

### Changed
- On the Shield, the classic home is no longer the home screen; ⌂ CASA opens the new House screen.
- Classic home dock on the Shield points Plex/YouTube at Central and Globoplay at its live channel.
- `/plex/img` also serves clearLogos (PNG) and is cached for a day on the box.

### Fixed
- Booting before the network (the Shield starts before Wi-Fi) left the WebView error page on screen until the app
  was killed. Central and House now show "CONECTANDO AO SKIPPY…" and retry every 3 s.

## 1.x — 2026-10 to 2026-12

The classic home: animated wallpaper, server-rendered HUD cards (climate, live camera, solar reactor, Plex),
cinema mode, the Bridge panel with the low-latency camera (MPEG-TS → MediaCodec) and light controls, weather and
energy pages, Skippy's status line, Fire TV home watcher, Hisense VIDAA web home and 4K photo frame, Projectivy
icon pack, `house.json` and `tools/discover_ha.py`.
