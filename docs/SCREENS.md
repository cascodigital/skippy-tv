# The screens, one by one

What each screen does and how to use it. For the short version see the [README](../README.md); for what each screen needs, see
[SERVICES.md](SERVICES.md).

- [Skippy Central](#skippy-central) · [Rows and languages](#rows-and-languages) · [Requests](#requests) · [Music](#music) · [Pause telemetry](#pause-telemetry)
- [House](#house) · [Remote control and hidden screens](#remote-control-and-hidden-screens) · [Classic home](#classic-home)

## Skippy Central

- **System home of the Shield.** Home always lands on Central. Coming back from Jellyfin or YouTube with Home
  keeps your place; Home while already in Central goes to the top of Início. Back never leaves Central (Back inside
  the Jellyfin and YouTube apps is trapped by those apps; Home is the way out).
- **Tabs**: ⌕ search, INÍCIO (continue watching, continue on YouTube, Watch later, new in the library, new from your channels,
  series in progress), FILMES, SÉRIES, YOUTUBE,
  GLOBO AO VIVO and APPS, plus ⚙ settings and ⌂ CASA in the corner.
- **Movies and Series submenu**: DESTAQUES (rows: next episodes, in progress, new; for movies: continue, recently
  added, top rated) · TODOS/TODAS · NÃO VISTOS/NÃO COMEÇADAS · the top genres. Everything except DESTAQUES opens a
  **grid that fits the whole filter on one screen** (the largest 2:3 poster that fits; it only scrolls if the
  library is too big even at the smallest size).
- **"Continue watching"** is Jellyfin's Resume list plus its Next Up, ordered by what you touched last. It can also
  keep a series whose watched episodes you delete ([how](ARCHITECTURE.md#continue-watching-when-watched-episodes-are-deleted)).
- **Play**: OK on a movie or episode opens the Jellyfin app and the server sends that app's session a PlayNow
  (via the Jellyfin Sessions API), starting 3 s before where you stopped. If the server has a newer saved position
  than the page, the server's wins.
- **Hero area**: clearLogo or title, year, runtime, rating, genres, summary, progress. After N seconds on a movie or
  series (default 10, configurable) the background becomes the **muted trailer**: the item's trailer link from
  Jellyfin (TMDb), or the first YouTube result for "<title> <year> trailer", resolved with yt-dlp about 1.5 s after
  the focus lands (720p, video only). Episodes use their series' trailer.
- **YouTube**: Recommended, Watch later, New from subscriptions, History, Liked, then up to 10 playlists of the
  account, refreshed every 15 min in the background. Each video shows its duration and a fuzzy upload date
  (TODAY, YESTERDAY, 5 DAYS AGO, 12 YEARS AGO; the last 7 days are highlighted), read from the video page once and
  cached on disk.
- **Search**: an on-screen keyboard (or any keyboard). Library results appear as you type; YouTube results follow a moment later.
  With Radarr/Sonarr, a "Request" row lists what you do not have.
- **Hold OK** on any item: play/continue, open the series, full-screen trailer with sound (in the YouTube app),
  mark watched or unwatched in Jellyfin (series as a whole too), more from the same YouTube channel.
- **APPS**: every installed app in one grid, streaming first and tools last. Nothing else lives there.
- **⚙ Settings** (top right): one list, name on the left and value on the right; Left/Right changes it. Display (language, screensaver
  delay, poster size with a live preview, background trailer), Requests (resolution, fallback, size limits; only with
  Radarr/Sonarr) and System (Android settings, stock home).
- **Screensaver** (`DreamService`): the library's artwork with a slow Ken Burns zoom, the title logo, clock and
  date.
- **Boot without network**: "CONECTANDO AO SKIPPY…" and a retry every 3 s instead of the WebView error page.

| All series on one screen | Muted trailer in the background |
|---|---|
| ![All series grid](screenshots/central-grid.jpg) | ![Trailer](screenshots/central-trailer.jpg) |

| YouTube with upload dates | Hold OK: item menu |
|---|---|
| ![YouTube](screenshots/central-youtube.jpg) | ![Menu](screenshots/central-menu.jpg) |

| Search: library, requests, music and YouTube together | Requesting a movie |
|---|---|
| ![Search](screenshots/central-search.jpg) | ![Request](screenshots/central-request.jpg) |

| APPS: every app in one grid | ⚙ Settings: poster size with a live preview |
|---|---|
| ![Apps](screenshots/central-apps.jpg) | ![Settings](screenshots/central-settings.jpg) |

## Rows and languages

**Every row has its own shape.** Continue watching is a strip of slanted slices, and the focused one opens to show the
episode. YouTube videos you left halfway are circles with a progress ring. Watch later is a list you can read. New
arrivals are just their logos.

| Continue watching: slices | Continue on YouTube: circles |
|---|---|
| ![Slanted slices](screenshots/central-home.jpg) | ![Circles with a progress ring](screenshots/central-orbs.jpg) |

| Watch later: a text list | New in the library: logos |
|---|---|
| ![Text list](screenshots/central-lists.jpg) | ![Title logos](screenshots/central-logos.jpg) |

**Two languages.** The Idioma / Language button switches the menus and also the titles, episode names, summaries,
genres, logos and posters. Automatic follows the language of the box. Since 3.1.1 the House, energy, weather, camera,
pause and screensaver screens follow it too, and Skippy is rude in both languages.

![The same screen in Portuguese and in English](screenshots/central-language.jpg)

![The House screen in English](screenshots/house-english.jpg)
<sub>Rendered in a desktop browser from the live server; the other screenshots in this section are captures of the Shield.</sub>

The English texts come from [Sonarr](https://sonarr.tv) and [Radarr](https://radarr.video) if you have them; without
them, Central shows titles in your Jellyfin library's language and only the menus change.

**Smooth scrolling.** On the Shield, 95 % of the frames are ready within 14-17 ms while moving sideways and about
27 ms while moving between rows. The first draft of these rows took 200-250 ms and 105-200 ms
([what made the difference](ARCHITECTURE.md#what-made-scrolling-slow)).

Settings also opens the optional [picture guide](PICTURE-GUIDE.md): 15 SDR and 15 HDR10 test patterns, each with instructions on what to look for.

![Picture guide](screenshots/picture-guide-from-central.jpg)

## Requests

**Request what you do not have, from the couch.** Search now also shows movies and series that are not in the library. OK
opens a card with poster, synopsis and trailer; one more OK sends it to your own Radarr or Sonarr. For a series you pick the
season. Progress ("Downloading 43%", "Ready to watch", "Not found") stays on the empty Search screen. No new tab.

- **Optional, and invisible if you do not use it.** Without `RADARR_*` / `SONARR_*` in `.env` nothing appears: no row, no setting.
  With only one of them, you get only movies or only series. `REQUESTS=off` hides it and keeps the English titles.
- **Built for and tested with Usenet (NZB) only**: one Newznab indexer and SABnzbd behind Radarr and Sonarr. Skippy TV never talks
  to an indexer or a download client, it only asks Radarr/Sonarr, so torrents may work, but nobody tested them here.
- **It downloads for real, and it is heavy.** The default is 4K up to 50 GB per movie and 150 GB per season pack, and it uses as much
  bandwidth and disk as your download client allows. Change it before the first request if your disk or connection is small.
- **Quality**: 4K, or 1080p when there is no 4K. ⚙ Settings → Requests changes the resolution, the fallback and both limits,
  and that is all most people need. Skippy TV creates its own quality profile and never changes yours; to use one of yours instead, put its
  name in `RADARR_PROFILE` / `SONARR_PROFILE` (the settings it replaces disappear from the screen).
- You bring the indexer, the accounts and the right to download what you ask for.

## Music

Playlists, likes, mixes and search from [Music Assistant](https://www.music-assistant.io), played on the
TV itself or on any other player in the house. While it plays, [groupie](https://github.com/cascodigital/groupie) fills the
screen with artist photos and synced lyrics, driven by the remote.

| Music tab | Now playing |
|---|---|
| ![Music tab](screenshots/music-home.jpg) | ![Artist photo and facts from groupie](screenshots/music-playing.jpg) |

![Choosing a song, cover, artist photo, menu and music at rest](screenshots/demo-music.gif)

<sub>Recorded on the living-room Shield, without sound. The GIF is shortened; in the
<a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-music-1080p.mp4">1080p video</a> (2 min 8 s) the song plays
in one take, and only the three-minute pause before "music at rest" was cut.</sub>

- **The cover fills the screen as soon as you press OK**, until the artist photo is ready (about 6 s on the Shield, was up
  to 21 s). groupie now loads while you browse.
- **Music at rest**: three minutes after a pause, photos and facts of the artists you play most. The screensaver carries on
  with them.

## Pause telemetry

Pause anything in the Jellyfin app on the Shield and, about 5 s after the last key press, a band titled **SKIPPY // TELEMETRIA**
appears across the middle of the screen. Jellyfin's own title (top) and controls (bottom) stay visible; the panel
only adds what the player does not show:

- **Video**: 4K/1080p, codec with profile and level, HDR type (Dolby Vision, HDR10, HDR10+, HLG or SDR), bit depth,
  resolution and aspect, fps, bitrate, pixel format and colour primaries/transfer.
- **Audio**: codec (Dolby TrueHD, Dolby Digital Plus, DTS…), an ATMOS tag, language, channel layout, sample rate,
  bitrate and how many audio tracks the file has.
- **Subtitles**: the active track (language, SDH, forced, format, embedded or external) and how many there are.
- **File**: size, container, total bitrate, which disk it lives on, and the file name.
- **Playback**: how the server is delivering it, in plain words: **Direct Play**; **Remux** (nothing converted,
  the server only re-wraps the streams, e.g. a Dolby Vision file going to a TV that only shows HDR10); **audio
  converted**; or **video re-encoded** (with hardware or CPU), plus Jellyfin's transcode reasons.
- **TV output**: the display mode the Shield is sending right now (resolution and refresh rate, HDR formats the TV
  accepts) and whether the refresh rate matches the content's fps (**TAXA CASADA** = matched, **SEM CASAR** = not).
- **Server**: CPU, memory and temperature, from [Glances](https://github.com/nicolargo/glances) on the server.
- **Skippy says**: one rotating line. Technical warnings come first (re-encoding, refresh rate not matched, a hot
  server), then facts about what is playing, pulled from your own library: "episode 4 of season 2, 6 more
  waiting after this one", the studio, other titles in your library with the same director or actors, the tagline, the critic score.

Any key on the remote hides the panel at once (so Jellyfin's audio/subtitle menus are never covered); it comes back
5 s after the last key if the video is still paused, and goes away on play. While it is up it refreshes every
15 s, so the server numbers stay live.

![The pause telemetry band](screenshots/pause-telemetry.jpg)
<sub>The band alone: a Dolby Vision + HDR10+ episode going to a TV that only takes HDR10. Jellyfin remuxes it
(video and audio copied, nothing converted), the TV is at 23.976 Hz for 23.976 fps (TAXA CASADA), and the server
is idle.</sub>

Tip: in the Jellyfin app, **Settings → Playback → "Refresh rate switching"** (Scale on TV) makes 23.976 fps films
play at 23.976 Hz instead of 60 Hz; the panel then shows TAXA CASADA and the judder is gone.

How it works: `Pausa.java` is an accessibility service in the Skippy app. It never reads screen content; it only
watches remote keys (without consuming them) and draws `/pausa` in a `TYPE_ACCESSIBILITY_OVERLAY` window that
takes no focus and no touch. The Jellyfin app does not publish play/pause to Android's MediaSession, so the pause
state comes from the server: while Jellyfin is in the foreground (from usage stats) the service asks
`/api/hub/pausa?leve=1` every 1.5 s, and the panel itself loads the full `/api/hub/pausa`, built from Jellyfin's
`/Sessions` and the item's media streams. Enable it once per box:

```bash
adb -s <tv-ip>:5555 shell settings put secure enabled_accessibility_services dev.skippy.channel/dev.skippy.channel.Pausa
adb -s <tv-ip>:5555 shell settings put secure accessibility_enabled 1
adb -s <tv-ip>:5555 shell appops set dev.skippy.channel GET_USAGE_STATS allow
```

The first line replaces the list of enabled accessibility services; if the box already has one, append ours with
`:`. Not supported on Fire TV: on the tested Fire TV Stick, Fire OS never bound a third-party accessibility service
([ARCHITECTURE.md](ARCHITECTURE.md)), so the overlay cannot run there.

## House

Only the house, no media: the patio camera (a new frame every 3 s, the whole background tinted by it; OK opens the
low-latency live view), an animated **energy flow** sun → house ↔ grid with today, yesterday, month and the
billing-cycle balance (OK opens the energy page), outdoor and indoor climate with tomorrow's rain (OK opens the
weather page), the four light groups (OK toggles, same allow-list as the Bridge panel), doors and air
conditioners, the top four consumers right now, a row of summary chips ("3 doors open", "2 lights on", "rain
tomorrow") and Skippy lines that talk only about the house. Back returns to Central; Back on the camera, weather
or energy page returns to House. The "person on the patio" badge only shows when the sensor changed in the last
3 minutes (the Tapo person detection sticks `on` for days).

![House screen](screenshots/casa.jpg)

| Energy page | Screensaver |
|---|---|
| ![Energy](screenshots/shield-energy.jpg) | ![Screensaver](screenshots/screensaver.jpg) |

## Remote control and hidden screens

Remote control in Skippy Central: arrows move, OK opens the item in its app (a series opens its seasons), **hold OK**
for the item menu, Down from a tab enters its submenu, Back goes up one level and never leaves Central, Home from
any app returns to Central where you were. The ≡ button is taken by the Shield's own menu (measured: the system
swallows `KEYCODE_MENU` before the app), so the item menu is on hold-OK. Settings are in ⚙ (top right); each OK steps to the next value.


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

## Classic home

The original launcher: animated wallpaper, live HUD cards, round library widget, dock. The Fire TV and the VIDAA set
use it; on the Shield it is no longer the home (Central is), but every page it opens (camera, weather, energy) is
shared with the House screen.

![Classic home demo on the NVIDIA Shield](screenshots/demo.gif)

<sub>Classic home on the Shield (1.x, 1080p, shortened GIF). Full 56-second recording (MP4, 10 MB):
<a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-shield-1080p.mp4">download / play</a>.</sub>

### Features

- Replaces the system home on Android TV (`set-home-activity`); on Fire TV, where Amazon blocks that, a watcher
  service brings the launcher back about 5 s after the Home button.
- Shows a looping animated wallpaper (rendered locally to MP4) behind a WebView UI with HUD cards, a round
  library widget and a dock built from whichever supported apps are installed.
- Renders HUD cards server-side (Python, Docker): climate, camera snapshot with motion state, solar energy (or
  lights, per room), continue watching and new arrivals from Jellyfin (OK plays them in the Jellyfin app). Two cards are live on the home: the camera tile
  swaps in a new frame every 5 s with a crossfade, and the solar card is an animated SVG reactor (the arc fills
  to the current kW, a comet runs along it while the panel produces, numbers count up).
- "Cinema mode": focusing a movie or series card cross-fades the whole background into that title's art, with a slow zoom.
- Each card opens its own full-screen page: the camera card opens the live camera, the climate card opens a weather
  page (now, animated rain radar, next 24 h with rain chance, 6 days), the solar card opens an energy page (live
  reactor, today's generation curve with the peak, the last 7 days against the average).
- Plays the go2rtc camera with about 1 s latency on weak boxes through a hand-written MPEG-TS demuxer feeding
  `MediaCodec` (hardware decode).
- Toggles and dims an allow-list of Home Assistant light groups from the D-pad on the "Bridge" panel; tokens stay
  on the server.
- Picks context-aware one-liners from the house state (camera motion, wind, sunset, solar output, the viewing week,
  new arrivals, time of day, dates) and knows which room is asking. Every line has a topic; the picker draws a
  topic first and never repeats the topic of the last two lines, so one busy sensor cannot take over the screen.
- Serves the same home as a web page on Hisense VIDAA TVs, with a bridge that takes over VIDAA's home screen and
  launches native apps ([VIDAA.md](VIDAA.md)). The bridge can also take over only when the TV is
  switched on (`VIGIA=boot`), which turns a VIDAA set into a 4K photo frame that still works as a normal smart TV.
- Includes `tools/discover_ha.py`, a read-only Home Assistant scan that drafts `house.json`.


### Screenshots (classic home)

![NVIDIA Shield home, 4K](screenshots/shield-home.jpg)
<sub>NVIDIA Shield (4K capture, downscaled): the status line, the HUD cards (climate, the live camera, the solar
reactor, continue watching), the round library widget (here: the week, 25 episodes and 2 films) and the dock with the
three apps that are actually used, big, plus the Bridge and Settings.</sub>

| Solar reactor card in focus | Cinema mode: the background becomes the focused title |
|---|---|
| ![Energy card](screenshots/shield-energy-card.jpg) | ![Cinema mode](screenshots/shield-cinema.jpg) |

| Climate card → weather page (rain radar, 24 h, 6 days) | Solar card → energy page (reactor, today, 7 days) |
|---|---|
| ![Weather page](screenshots/shield-weather.jpg) | ![Energy page](screenshots/shield-energy.jpg) |

![Fire TV home](screenshots/firetv-home.jpg)
<sub>The same launcher on the bedroom Fire TV Stick 4K, with bedroom-specific lines.</sub>

| The Bridge: live camera + lights | Camera full screen |
|---|---|
| ![Bridge panel](screenshots/bridge.jpg) | ![Camera](screenshots/shield-camera-fullscreen.jpg) |

| Fire TV: all apps | App banners |
|---|---|
| ![All apps](screenshots/firetv-all-apps.jpg) | ![Banners](screenshots/banners.png) |

| Konami code on the Bridge: "Protocolo Elder" | Left x3 on the camera: "Modo Mira" (aim mode) | Konami code on the home: hyperspace |
|---|---|---|
| ![Protocolo Elder](screenshots/egg-elder.jpg) | ![Modo Mira](screenshots/egg-mira.jpg) | ![Hyperspace](screenshots/egg-hyperspace.jpg) |

### Kitchen: a Hisense VIDAA set as a 4K photo frame

![Hisense kitchen photo frame, 4K](screenshots/vidaa-kitchen-4k.jpg)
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
[VIDAA.md](VIDAA.md)); the Home button then gives the normal smart TV back. The panel itself is not in
this repo: it is wired to this house's solar inverter, power meter and photo archive.

The UI is laid out at 1920x1080 and scaled by the box; the Shield renders it at native 3840x2160 and the static
wallpaper is rendered at 4K. The demo is a 1080p capture to keep it small.
