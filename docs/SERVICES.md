# Services: what talks to what

Skippy TV is one small server (`skippy-cards`) and one Android app. Everything else is a service you may already run.
You do not need all of them: pick the screens you want and read only those rows.

```mermaid
flowchart LR
  subgraph TV["TV box"]
    APP["Skippy TV app<br/>(WebView + launcher)"]
    JFA["Jellyfin app"]
    YTA["YouTube app"]
  end
  CARDS["skippy-cards<br/>the only server of this repo"]
  APP -- "every page and API" --> CARDS
  APP -. "camera video" .-> G2R["go2rtc"]
  APP -. "music audio (Sendspin)" .-> MA
  APP -- "opens" --> JFA & YTA
  CARDS --> JF["Jellyfin"]
  CARDS --> HA["Home Assistant"]
  CARDS --> YT["YouTube (yt-dlp + cookies)"]
  CARDS --> MA["Music Assistant"]
  CARDS --> GRP["groupie"]
  CARDS -. optional .-> ARR["Sonarr / Radarr"]
  CARDS -. optional .-> GL["Glances"]
```

The TV talks to `skippy-cards` for everything except two streams that would gain nothing from a middleman: the camera
and the music. Tokens and keys stay on the server, in `cards/.env`.

## Which screen needs what

| Screen | Needs | Set in | Without it |
|---|---|---|---|
| Home, Movies, Shows | Jellyfin | `JF_URL` `JF_KEY` `JF_USER` | the tabs are empty |
| YouTube tab and rows | cookies of a logged-in browser | `/data/yt-cookies.txt` | the tab says it is signed out |
| **Music tab** | Music Assistant 2.x with the Sendspin provider | `MA_URL` `MA_TOKEN` | the tab does not appear |
| Now-playing screen (artist photos, lyrics) | [groupie](https://github.com/cascodigital/groupie) with its companion server | `GROUPIE_URL` `GROUPIE_USER` | music plays, no now-playing screen |
| 👍 / 👎 | groupie's `RATE_HOOK` | in groupie | the two buttons do nothing |
| House, energy, weather | Home Assistant | `HASS_TOKEN`, `house.json` | required: the server does not start without the token |
| Camera | go2rtc | `house.json` → `camera` | no video |
| Titles in English | Sonarr and Radarr | `SONARR_*` `RADARR_*` | the language of the library |
| **Requests** (in Search) | Radarr for movies, Sonarr for series, each with an indexer and a download client that already work; tested with Usenet | `RADARR_*` `SONARR_*` | the row and the setting do not appear |
| Server load in the pause panel | Glances | `GLANCES_URL` | that line is hidden |

`cards/.env.example` lists every variable; [HOUSE.md](HOUSE.md) explains `house.json`.

## Suggested order

1. Home Assistant and `house.json`. The House screen works.
2. Jellyfin. Home, Movies and Shows fill up.
3. YouTube cookies.
4. Music Assistant, then groupie.
5. Radarr and Sonarr, after one download made in their own web page works.

Check each step on the TV before the next one; when something breaks you know which service it was.

## How the Music tab works

- **The TV is the player.** The page itself connects to Music Assistant as a Sendspin player (the same protocol its web
  interface uses to play in the browser), so sound comes out of the box's HDMI. No extra app.
- **Play on…** moves the queue to any other Music Assistant player and back. A reload of the page goes back to this TV.
- **groupie is a layer over Central.** Back closes it and the music goes on. OK (or the space bar) pauses, left and right change the track,
  holding OK opens the menu (like, queue, play on). Up and down do nothing on purpose.
- Opening a film or YouTube, or turning the TV off, pauses music playing on the TV. Music on another player is left alone.

What we measured on the Shield (Android TV 11):

- **Do not use the box's own Chromecast player.** Android ends the cast session as soon as another screen covers it, so
  opening the now-playing screen stopped the music. Put its id in `MA_HIDE_PLAYERS`.
- The player runs in Sendspin's `quality-local` mode. With the default `sync` mode and groupie on screen it resynced
  about every two seconds; with `quality-local`, zero times in the same test. The cost: do not group this TV with other
  speakers and expect them to be in step.
- The page asks for a larger audio buffer (about 170 ms). With the browser default, loading groupie starved the sound: 1440
  frames lost in 50 s on the Android mixer, against 220 with the larger buffer.
- Mosaic covers are kept on disk by `skippy-cards` (`/data/music-img`, up to 500 MB). Cover Art Archive took 8 to 15 seconds
  per cover, and browsers have no Cache Storage on plain `http`.
- Lyrics: LRCLIB often has several versions of one recording, some of them seconds off. The server compares them line by
  line and serves the one most of the others agree with.
- groupie loads hidden after 1.2 s on a song or playlist and prepares the first photo (`musPre` in `hub.html`, `preload` in
  groupie). After OK the cover stays on screen until groupie's `body[data-scene]` matches the song, 20 s at most.
- `rest=3`: after three minutes paused, groupie shows the artists you play most.
- Central does not reload by itself after a server update: restart the TV.
- groupie runs in its light mode (`lite=1`) at about 60 frames per second.
