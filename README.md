# Skippy TV

**A sci-fi home screen for your TV box, built from your own Jellyfin, YouTube, music and smart home.**

It replaces the stock launcher, with its ads and app rows, by one screen that knows what you were watching and what your house is doing.

![License](https://img.shields.io/badge/license-MIT-blue) ![Version](https://img.shields.io/badge/version-4.0.0-5ce1ff) ![Python](https://img.shields.io/badge/python-3.12-3776AB) ![Status](https://img.shields.io/badge/status-active-green)

![Requesting Tron from the couch, watching it, then the apps grid and the settings](docs/screenshots/demo-4.0.gif)

<sub>Recorded on the living-room NVIDIA Shield, without sound; the wait for the download was cut.
<a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-4.0-1080p.mp4">1080p video</a> (2 min) ·
more: <a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-3.1-1080p.mp4">tour of the screens</a>,
<a href="https://github.com/cascodigital/skippy-tv/raw/main/docs/demo-music-1080p.mp4">music</a></sub>

[What it does](#what-it-does) · [What you need](#what-you-need) · [Install](#install) · [Requests](#requests-optional) · [Good to know](#good-to-know) · [Documentation](#documentation)

## What it does

| | |
|---|---|
| ![Home](docs/screenshots/central-home.jpg) | ![House](docs/screenshots/house-english.jpg) |
| **Home.** Continue watching, next episodes and new arrivals from Jellyfin, next to the YouTube videos you left halfway. | **House.** Camera, solar power, climate, lights, doors and what is using electricity, from Home Assistant. |
| ![Search](docs/screenshots/central-search.jpg) | ![Now playing](docs/screenshots/music-playing.jpg) |
| **Search.** One search for the library, YouTube and music. It can also request what you do not have. | **Music.** Music Assistant plays on the TV, with artist photos and synced lyrics. |
| ![All series on one screen](docs/screenshots/central-grid.jpg) | ![Settings](docs/screenshots/central-settings.jpg) |
| **Movies and Shows.** Every title in one grid, by genre, with muted trailers in the background. | **Settings.** Everything is changed with the remote, in English or Portuguese. |

Pause a movie and a **telemetry band** shows the file, the streams and how the server is delivering them:

![Pause telemetry](docs/screenshots/pause-telemetry.jpg)

There is also a screensaver made of your library's artwork, and a status line written by **Skippy**, the rude AI from the
*Expeditionary Force* novels. Every screen is described in [docs/SCREENS.md](docs/SCREENS.md).

## What you need

| | Needed for |
|---|---|
| **An always-on machine with Docker** | the small server that builds every screen |
| **[Home Assistant](https://www.home-assistant.io)** | House, and the server does not start without it |
| **[Jellyfin](https://jellyfin.org)** and its official TV app | Home, Movies and Shows (Plex is not supported) |
| A YouTube account | the YouTube rows, read with the cookies of a logged-in browser |
| Music Assistant | optional: the Music tab |
| Radarr and Sonarr | optional: requests and English titles |

Skippy TV is a launcher, not a video player: OK opens the title in the Jellyfin or YouTube app, so your progress stays in your accounts.

**Which TV?**

| Device | Status |
|---|---|
| NVIDIA Shield TV (Android TV 11) | the full experience, used daily |
| Fire TV Stick 4K | the older [classic home](docs/SCREENS.md#classic-home), used daily |
| Hisense VIDAA | the classic home as a web page, tested on one set ([guide](docs/VIDAA.md)) |
| Other Android TV / Google TV boxes | should work, nobody has tested them |

## Install

By hand this is an afternoon or two: a Docker host, Home Assistant, Jellyfin, an app you build and sign, and `adb` on the TV.
**The recommended way is to let an AI coding agent do it** (Claude Code, Codex, Cursor…), from a computer on your network. The repo has
a runbook for it, [AGENTS.md](AGENTS.md): what to ask you, what to find out alone, and how to prove that each step worked. Paste this:

> Read https://github.com/cascodigital/skippy-tv, starting with `AGENTS.md`, then `docs/HOUSE.md`.
> Build the same home screen for my TV box (model: ___, room: ___). My Home Assistant is at ___ (I will give you
> a token). Run `tools/discover_ha.py` to draft my `house.json`, then ask me which lights I want and which one dims.
> Camera via go2rtc at ___ (or none). Jellyfin at ___ (or none). Sonarr/Radarr at ___ (or none). Docker host: ___.
> Never commit tokens, never touch a light without telling me, and show me a TV screenshot after every visual step.

Your part is to accept the debugging prompt on the TV, create a few tokens and look at the screen.

Prefer to do it yourself? Every command is in [docs/INSTALL.md](docs/INSTALL.md).

## Requests (optional)

New in 4.0: search for a movie or a series you do not have, press OK, and your own Radarr or Sonarr downloads it. The card shows the progress
until it says "Ready to watch".

- **If you do not use it, you never see it.** Without the Radarr and Sonarr keys, nothing about requests appears on the screen.
- **It is heavy.** The default is 4K, up to 50 GB per movie and 150 GB per season. Change the limits in ⚙ before the first request if your
  disk or connection is small.
- **Tested only with Usenet (NZB).** Skippy TV only talks to Radarr and Sonarr, so torrents may work, but nobody has tested them.
- You bring the indexer, the accounts and the right to download what you ask for.

Details: [docs/SCREENS.md](docs/SCREENS.md#requests).

## Good to know

- **Keep it on your home network.** The server has no login: anyone on the network can toggle the lights you listed, control the music or
  request a download. Never expose port 8099 to the internet.
- **YouTube is unofficial.** It is read with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and browser cookies. YouTube can break it on any day,
  the cookies expire, and the cookies file gives access to that Google account.
- **It was built for one house in Brazil.** The live TV tab opens Globoplay (change the link or drop the tab), and the classic home is only in
  Portuguese.

The full list is in [docs/INSTALL.md](docs/INSTALL.md#limitations).

## Documentation

| | |
|---|---|
| [AGENTS.md](AGENTS.md) | runbook for an AI agent installing it in another house |
| [Installing by hand](docs/INSTALL.md) | requirements, commands, every setting, limitations |
| [The screens](docs/SCREENS.md) | what each screen does, remote control, hidden screens |
| [Services](docs/SERVICES.md) | a map: which screen needs which service |
| [house.json](docs/HOUSE.md) | the one file that describes your house |
| [How it works](docs/HOW-IT-WORKS.md) | the pieces and the repository layout |
| [Architecture and field notes](docs/ARCHITECTURE.md) | measurements and device quirks |
| [Picture guide](docs/PICTURE-GUIDE.md) · [VIDAA](docs/VIDAA.md) | TV test patterns · Hisense sets |
| [Changelog](CHANGELOG.md) | what changed in each version |

## Support

Skippy TV is free and MIT-licensed, and always will be. If it made your TV feel like a starship bridge, you can buy me a coffee.
It is optional, and nothing is gated.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/cascodigital)

## License

MIT, see [LICENSE](LICENSE). `cards/sendspin.js` bundles [sendspin-js](https://github.com/Sendspin/sendspin-js) (Apache-2.0).
Fonts: Orbitron and Rajdhani (SIL Open Font License). Logos: [Simple Icons](https://simpleicons.org) (CC0); brands belong to their owners.
