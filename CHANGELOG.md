# Changelog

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
