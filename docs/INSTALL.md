# Installing by hand

The recommended way is to let an AI coding agent do it, following [AGENTS.md](../AGENTS.md). This page has the same steps for people.

- [Requirements](#requirements) · [Steps](#steps) · [Configuration](#configuration) · [Useful commands](#useful-commands) · [Limitations](#limitations)

## Requirements

- A Linux machine on the same LAN as the TVs with `python3` (3.12), `ffmpeg`, `adb`, `ssh` and `curl`.
- Python packages `pillow numpy scipy cairosvg` in `./venv` (cairosvg needs the system `libcairo2`).
- Android build tools without Android Studio, in `$ANDROID_BUILD_DIR` (default `$HOME/android-build`):
  `jdk-*/` (JDK 21), `android-14/` (build-tools 34: `aapt2`, `d8`, `zipalign`, `apksigner`,
  `core-lambda-stubs.jar`) and `android-34/android.jar`.
- An APK signing keystore outside the repo (`KEYSTORE`, `KEYSTORE_PASS_FILE`).
- An always-on Docker host (with `docker compose`) reachable over SSH; it runs skippy-cards on port 8099.
- Home Assistant with a long-lived access token. Optional: a Jellyfin server (API key), go2rtc with an H.264 stream.
- For Skippy Central: a Jellyfin server (practically required) with an API key and the user whose history you
  want, a YouTube account logged in on a desktop browser (to export its cookies), and the Jellyfin
  (`org.jellyfin.androidtv`, logged in to that server and user), YouTube and (optionally) Globoplay apps on the
  box. `yt-dlp` is installed in the image.
- Optional, for the server line of the pause panel: [Glances](https://github.com/nicolargo/glances) in web-server
  mode on the server (API v4, port 61208).

Tested devices:

| Device | Status | How it is themed |
|---|---|---|
| NVIDIA Shield TV 1st gen (2015, Tegra X1), Android TV 11, 4K | used daily | **Skippy Central** is the real system home since 2.0 (instant Home button), with pause telemetry over Jellyfin since 3.0; classic home and Projectivy + icon pack still possible |
| Amazon Fire TV Stick 4K 1st gen (AFTMM), Fire OS 6 / Android 7.1 | used daily | Same launcher; Amazon does not allow replacing its home, so the watcher brings it back about 5 s after Home. No pause telemetry |
| Hisense 55A60QUV, VIDAA (not Android), 4K | tested | Same home as a web page behind a tile; a bridge on the Docker host replaces VIDAA's home 3-5 s after Home. Guide: [VIDAA.md](VIDAA.md) |
| Other Android TV / Google TV 7.1+ (Chromecast with Google TV, Mi Box…) | untested | Same APK (`minSdkVersion` 25); the dock uses whichever of its apps are installed |

## Steps

1. Describe the house. Copy the template and fill in the `<placeholders>` (schema in [HOUSE.md](HOUSE.md)),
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

5. Skippy Central (Android TV, Jellyfin + YouTube). Put `JF_URL`, `JF_KEY` and `JF_USER` in the server's `.env`
   (API key: Jellyfin Dashboard → API Keys), install the Jellyfin app on the box and log in. Export the cookies of a browser logged in to YouTube in Netscape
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

6. Optional, Android TV only: pause telemetry. Run the three `adb` commands in
   [Pause telemetry](SCREENS.md#pause-telemetry) and, in the Jellyfin app, turn on Settings → Playback → "Refresh rate
   switching". Pause a video: the panel appears about 5 s after the last key press.

## Configuration

Server secrets, in `.env` next to `docker-compose.yml` on the Docker host (template: `cards/.env.example`):

| Variable / key | Required | Default | Description |
|---|---|---|---|
| `HASS_TOKEN` | yes | - | Home Assistant long-lived access token |
| `JF_URL` | for Central | set it (the built-in default is this house's server) | Jellyfin base URL as seen from the Docker host, e.g. `http://<docker-host>:8096` |
| `JF_KEY` | for Central | - | Jellyfin API key (Dashboard → API Keys) |
| `JF_USER` | for Central | set it | Jellyfin user name whose history, resume points and "watched" flags Central uses |
| `SONARR_URL`, `SONARR_KEY` | no | empty | Sonarr address and API key: English titles and summaries for series, and series requests |
| `RADARR_URL`, `RADARR_KEY` | no | empty | Radarr address and API key: English titles and summaries for movies, and movie requests |
| `REQUESTS` | no | on when the keys above exist | `off` hides requests and keeps the English titles |
| `RADARR_PROFILE`, `SONARR_PROFILE` | no | — | exact name of a quality profile of yours for requests; it replaces resolution, fallback and size limit |
| `GLANCES_URL` | no | set it (built-in default is this house's server) | Glances web server for the pause panel's CPU/memory/temperature, e.g. `http://<docker-host>:61208` |
| `HASS_URL`, `PUBLIC_URL`, `GO2RTC_URL` | no | values from `house.json` | Override the matching `house.json` URLs |
| `MA_URL`, `MA_TOKEN` | for Music | empty (no tab) | Music Assistant address (`http://<ma-host>:8095`) and long-lived token |
| `MA_SENDSPIN` | no | port 8927 on the `MA_URL` host | WebSocket address of the Sendspin provider |
| `MA_HIDE_PLAYERS` | no | empty | Player ids hidden from "Play on…", separated by commas |
| `GROUPIE_URL`, `GROUPIE_USER` | no | empty | groupie companion server and the ListenBrainz user of its mosaic |
| `MUSIC_IMG_DIR` | no | `/data/music-img` | Disk cache of groupie's covers and photos |
| `YT_COOKIES` | for YouTube | `/data/yt-cookies.txt` | Netscape cookies file of the YouTube account (Central) |
| `YT_DATES` | no | `/data/yt-dates.json` | Cache of video upload dates (Central) |
| `HOUSE_JSON` | no | `/app/house.json` | Path of the house file inside the container (also read by `channel-app/build.sh`, default `./house.json`) |

House description, `house.json` (template: `house.example.json`; full schema: [HOUSE.md](HOUSE.md)):

| Variable / key | Required | Default | Description |
|---|---|---|---|
| `server.public_url` | yes | - | `http://<docker-host-ip>:8099`, how the TVs reach skippy-cards; baked into the APK |
| `hass.url` | yes | - | Home Assistant URL as seen from the Docker host |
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

## Useful commands

Deploy and device commands:

```bash
./deploy-cards.sh <ssh-host> <remote-dir>                       # redeploy the server after any change in cards/
./build-iconpack.sh                                              # dist/skippy-iconpack.apk (Projectivy option)
adb -s <fire-tv-ip>:5555 shell appops set dev.skippy.channel GET_USAGE_STATS allow   # Fire TV: Home watcher
vidaa/deploy.sh [tv-ip]                                          # VIDAA web home + bridge (docs/VIDAA.md)
curl -s http://<docker-host-ip>:8099/api/quip                    # current status line as JSON
```

```bash
curl -s http://<docker-host-ip>:8099/api/hub/lib | head -c 300     # library as Central sees it
curl -s "http://<docker-host-ip>:8099/api/hub/pausa?ip=<tv-ip>"    # pause panel data for that box (while playing)
curl -s "http://<docker-host-ip>:8099/api/hub/search?q=futurama"   # YouTube search
curl -s http://<docker-host-ip>:8099/api/casa                       # everything the House screen shows
```

## Limitations

- Built for a private home LAN: the cards server has no authentication. Anyone on the LAN can read the feed and
  toggle the allow-listed lights (`POST /api/light`, anything else returns 403). Do not expose port 8099 to the
  internet.
- Skippy Central depends on Jellyfin and on yt-dlp reading YouTube with browser cookies. YouTube changes break yt-dlp
  from time to time (update the image) and the cookies expire (export them again). When they fail, the YouTube tab
  says so and keeps the last good rows.
- Play needs the Jellyfin app in the foreground: with the app in the background its session disappears from the
  server and cannot be told to play. Central and the cards open it first; if the session does not show up within
  12 s, the toast says to pick the title in the app.
- `/api/music/*` has no authentication either: anyone on the LAN can control Music Assistant's players through it.
- `/api/arr/*` has no login: anyone on the LAN can request or cancel downloads. A custom header only stops web pages from doing it.
- Requests are tested with Usenet (one Newznab indexer + SABnzbd). Torrents are untested.
- Do not group the TV with other Music Assistant speakers: it plays in a mode that does not keep them in step.
- `POST /api/hub/mark` (marks items watched in Jellyfin), `/api/hub/play` and `/api/hub/pausa` have no
  authentication, like the light endpoint: LAN only.
- Pause telemetry: Android TV only (not supported on Fire TV); one panel per box, matched to the Jellyfin session
  by IP. The "Disk" row and the server name come from `.env` (`DISK_LABELS`, a JSON map of Jellyfin path prefix →
  label, and `SERVER_LABEL`); CPU/memory/temperature need `GLANCES_URL`. The panel follows Central's language.
- Trailers are resolved on demand with yt-dlp (no pre-warming), so the first focus on a title waits a few seconds
  before the trailer can start.
- The Shield's WebView reports a CSS viewport of about 1640 px for the 1920 px page: anything anchored with `right:`
  lands in the wrong place, so every Central/House element uses fixed `left` and widths.
- Fire TV cannot have its home replaced; the Amazon home shows for about 5 s after each Home press.
- VIDAA pages are capped at 1080p (only the `<video>` background reaches 4K) and VIDAA's own home flashes for
  about 1 s before the bridge takes over. The 4K photo frame is live video: about 4 s behind and 15 fps, so
  fades and slow zooms show as steps (hence the static cut).
- The status lines, UI labels and several light/room ids (`sala`, `quarto`, `cozinha`, `rua`) were written
  for this house; with other ids the lines about those rooms never fire. The classic home and the VIDAA pages are
  in Brazilian Portuguese only.
- Only the NVIDIA Shield (1st gen), the Fire TV Stick 4K (1st gen) and one Hisense VIDAA set have been tested.
- `adb shell dumpsys deviceidle whitelist` does not survive a clean reinstall of the app.
- The cards image copies its files (no bind mount): every server change needs `deploy-cards.sh`.
