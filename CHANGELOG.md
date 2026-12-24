# Changelog

## 4.0.0 — 2026-12-24 — Requests and tidier screens

### Added
- **Request movies and series from Search**, through your own Radarr and Sonarr: poster, synopsis, trailer, season picker, progress,
  cancel. Optional: without their keys nothing appears. Tested with Usenet (NZB) only.
- **⚙ Settings → Requests**: preferred resolution (4K), fallback (1080p), size limits (50 GB per movie, 150 GB per season pack). Skippy TV uses its own
  quality profile and does not change existing ones; `RADARR_PROFILE` / `SONARR_PROFILE` in `.env` make it use one of yours.
- `REQUESTS=off` in `cards/.env` hides it.
- **Requested titles are matched by id**: their folder name carries it (`Tron (1982) [tmdbid-97]`), so Jellyfin cannot take a movie for
  another one with the same name and year. If a title you already had is matched wrong, it is corrected when the file arrives.

### Changed
- **APPS holds only apps**, in one grid. The settings have their own screen (⚙, top right), a vertical list where Left/Right changes the value.
- Search is the first item of the bar. Movies and Series have a "+ Request" button in their submenu.
- English titles and posters are fetched again when Jellyfin changes the identity of a title, and as soon as a request arrives.
- The README is now one short page, with installing through an AI agent as the recommended path. The long text moved to
  [docs/SCREENS.md](docs/SCREENS.md), [docs/INSTALL.md](docs/INSTALL.md) and [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md).
- Video and GIF of a real request, new screenshots of Search, APPS and Settings.

The app (APK) did not change.

## 3.3.0 — 2026-12-23

- **No more black screen after OK.** The cover fills the screen at once and gives way to the artist photo when it is really
  there: about 6 s on the Shield, was 21 s with an artist it had not shown before. groupie loads while you browse the Music
  tab and prepares the first photo of the highlighted song or playlist.
- **Music at rest.** Three minutes after a pause, groupie shows photos and facts of the artists you play most; any key that
  resumes the song brings it back. If the TV's screensaver starts from there, it goes on with the artists instead of the
  library artwork.
- The cards server and groupie must both be updated. The app did not change.

## 3.2.1 — 2026-12-23

- The clock no longer breaks into two lines when the top bar is full.
- Video and GIF of the Music tab in the README.

## 3.2.0 — 2026-12-23 — Music

![Music tab](docs/screenshots/music-home.jpg)

### Added
- **Music tab** (Music Assistant): recently played, mixes, likes, playlists, most played, and music in Search.
- **The TV is a Music Assistant player**, and "Play on…" moves the queue to another player and back.
- **groupie as the now-playing screen**, driven by the remote: OK (or the space bar) pauses, left and right change the
  track, holding OK opens the menu (like, dislike, queue, play on, shuffle). Up and down do nothing on purpose.
- **Mosaic covers kept on the server's disk** (up to 500 MB): Cover Art Archive took 8 to 15 seconds per cover.
- **Synced lyrics picked by agreement** between the LRCLIB versions of a song; the exact match can be seconds off.
- [docs/SERVICES.md](docs/SERVICES.md): a map of every service and which screen needs it.

### Changed
- The screensaver waits while music plays on the TV (needs the new app).
- Long grids scroll under the menu instead of over it.

The tab only appears with `MA_URL` and `MA_TOKEN` in `cards/.env`.

## 3.1.1 — 2026-12-22 — English everywhere on the Shield

![The House screen in English](docs/screenshots/house-english.jpg)

### Added
- The **House, energy, weather, camera, pause and screensaver** screens now follow Central's Idioma / Language button,
  including decimal separators and dates.
- **Skippy in English**: all 145 status lines, written for each language, plus the pause panel's facts and warnings.
- `names_en` in `house.json`: English names for your rooms and devices ([schema](docs/HOUSE.md)).

The classic home, its cards and the VIDAA pages are still Portuguese only.

### Fixed
- The highest temperature label was cut off in the 24-hour chart on the weather page.

The app itself did not change: updating the cards server is enough.

## 3.1.0 — 2026-12-22 — New shapes, two languages, smooth scrolling

![Home in 3.1](docs/screenshots/central-home.jpg)

### Added
- **Four row shapes on the Home tab** instead of the same rectangle everywhere: slanted slices that open when
  focused (Continue watching), circles with a progress ring (Continue on YouTube), a text list (Watch later and New
  from your channels) and bare title logos (New in the library).
- **Two languages in Central**: Portuguese and English, for menus **and** titles, episode names, summaries, genres,
  logos and posters. Settings has an Idioma / Language button (Automatic follows the box). Search matches both
  titles. (The other screens followed in 3.1.1.)
- **English metadata** (`cards/en.py`): read from Sonarr and Radarr when configured (`SONARR_URL/KEY`,
  `RADARR_URL/KEY`, both optional), with logos and posters from Jellyfin's remote images. Cached on disk.
- **Skippy TV settings**: Central's settings row was renamed and now also opens the picture guide, in the language
  Central is using.
- **Picture guide 2.0**, an offline Android TV app with 15 tests in SDR and 15 in HDR10, instructions for each test
  with drawings of wrong and right, in Portuguese and English. It is a visual aid, not a calibration instrument.
  [Build and usage](docs/PICTURE-GUIDE.md).
- **Continue watching survives deleted episodes**: Jellyfin forgets a series' next episode once the watched file is
  gone. If your cleanup job writes `/data/vistos-apagados.json`, Central keeps the series in the row
  ([format](docs/ARCHITECTURE.md#continue-watching-when-watched-episodes-are-deleted)).

### Changed
- **Scrolling is much lighter.** 95th-percentile frame time on the Shield, before and after the optimization pass on
  the new rows: sideways 200-250 → 14-17 ms, down 105 → about 26 ms, up 200 → about 27 ms. 3.0.0 itself was not
  measured.
- The picture guide is no longer looked for among the movies; it opens only from the settings row.

### Fixed
- The pause panel said things like "episode 7 of 2" when watched episodes had been deleted. It now counts only the
  episodes still ahead.
- The OK hint in the hero was cut off for titles with both a long summary and a progress bar.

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
