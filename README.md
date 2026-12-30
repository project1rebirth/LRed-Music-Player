# LRed (LowRamed Music Player)

[Русский](README.ru.md)

![Version](https://img.shields.io/badge/version-1.4.11-orange)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-800%2B%20checks-brightgreen)
![CI](https://github.com/project1rebirth/LRed-Music-Player/actions/workflows/ci.yml/badge.png)

**LRed** (LowRamed) — a lightweight music player for low-end PCs (Windows 10 1607+, Linux and macOS). The point: on a weak machine with 2–4 GB of RAM the player barely touches memory or CPU (~80 MB in practice) — so you can play games while listening to music.

## Download (no installation)

- **Windows 10/11 (64-bit)**: zip or .7z from the [latest release](https://github.com/project1rebirth/LRed-Music-Player/releases/latest) — unzip, run `LRed.exe`. No Python, no ffmpeg needed. The build is **unsigned** (code-signing certificates cost money; the project is free): if SmartScreen shows "Windows protected your PC" — "More info" → "Run anyway". The zip includes `README_FIRST.txt` explaining this in plain words, including why antivirus may false-flag the bundled yt-dlp/ffmpeg.
- **Linux x86_64** (glibc 2.35+: Ubuntu 22.04+/Debian 12+/Fedora 36+/Arch): `LRed_v*_linux64_portable.tar.gz` — `tar xzf LRed_*.tar.gz && ./LRed/LRed`.
- **Linux ARM64** (Raspberry Pi 5 etc.): `LRed_v*_linux_arm64_portable.tar.gz` — same.
- **macOS Apple Silicon (M1–M4)**: `LRed_v*_mac_arm64.zip` — unpack `LRed.app`. Build is unsigned: if macOS blocks it — `xattr -cr LRed.app` or right-click → Open.
- **macOS Intel**: `LRed_v*_mac_x86_64.zip` — same.
- **Via winget**: `winget install Project1Rebirth.LRed` — package submitted to the Microsoft community repo, PR under review: [microsoft/winget-pkgs#511595](https://github.com/microsoft/winget-pkgs/pull/511595).

### GitHub downloads taking forever? Use a mirror

Some ISPs throttle the route to GitHub's CDN — a 75 MB file crawls at 20–50 KB/s. A mirror proxies **the same file** and saturates your line even on throttled routes. Take the direct release link from the [Releases](https://github.com/project1rebirth/LRed-Music-Player/releases/latest) page (`LRed_vX.Y.Z_win64_portable.zip`) and prepend one of these mirrors (verified by downloading this release for real):

| Mirror | Prefix |
|---|---|
| gh-proxy | `https://gh-proxy.com/` |
| ghfast | `https://ghfast.top/` |
| ghproxy.net | `https://ghproxy.net/` |

Example for v1.4.5 (prefix + direct link):

```
https://gh-proxy.com/https://github.com/project1rebirth/LRed-Music-Player/releases/download/v1.4.5/LRed_v1.4.5_win64_portable.zip
```

Mirrors are third-party services; the file is untouched. If a mirror is down, try another or the direct link. Releases since v1.3.34 also ship a `.7z` (solid-LZMA, a third smaller than the zip) — extractable with 7-Zip, WinRAR or Windows 11 Explorer.

## Screenshots

| Search (8 sources) | Spotify-style synced lyrics |
|---|---|
| ![Main window](docs/screenshots/main_dark.png) | ![Lyrics](docs/screenshots/lyrics_dark.png) |

| Recommendations feed | Artist profile |
|---|---|
| ![Recommendations](docs/screenshots/recs_dark.png) | ![Artist](docs/screenshots/artist_dark.png) |

| 14-theme gallery | First-run wizard |
|---|---|
| ![Themes](docs/screenshots/themes_dark.png) | ![Wizard](docs/screenshots/wizard_theme.png) |

| Playlists + auto-matching | Playlist import dialog |
|---|---|
| ![Playlists](docs/screenshots/playlists_dark.png) | ![Import](docs/screenshots/pl_dialog_dark.png) |

Three interface shells on the same live lists:

| Default | Spotify | Nuclear |
|---|---|---|
| ![Default](docs/screenshots/layout_default.png) | ![Spotify](docs/screenshots/layout_spotify.png) | ![Nuclear](docs/screenshots/layout_nuclear.png) |

Main window in the Cyberpunk theme: ![Cyberpunk](docs/screenshots/main_cyber.png)

New Year 2026: the Garland theme (one of 5 new holiday themes): ![Garland](docs/screenshots/main_garland.png)

The Tangerine theme (v1.4.12): warm peel, juicy accent and a leaf in the progress bar: ![Tangerine](docs/screenshots/main_mandarin.png)

Make it yours (v1.4.13): the Custom theme — pick every palette color in a live editor and load your own picture as the background (fill / tile / center, with dimming so panels stay readable).

## Features

- **Search "Auto (all)" + honest artist names in YouTube Music (v1.4.11)** — the source combo box gained an "Auto" entry: one query hits all 8 sources in parallel and merges the results round-robin (one row per source, cycle after cycle, deduplicated). Picking a specific source still searches only that source. Two long-standing bugs fixed on the way: search by "YouTube Music" silently returned nothing (stale internal API map), and YouTube Music rows showed "Song" as the artist (YouTube moved artist names into accessibility labels — the parser reads them from there now, so artist profiles work again). iTunes artist profiles also work for the first time (the lookup request went to the wrong endpoint since 2022).
- **Seamless repeat & gapless by default (v1.4.11)** — 🔁 is now a 4-mode cycle: off → repeat one track → loop the list → **radio** (when the queue ends, the player keeps playing similar tracks seeded by the whole list, not just the last song). Repeat-one no longer re-runs the whole load pipeline: the mixer simply replays the already loaded file, so no more "re-downloading" pauses between loops — and with gapless on, the same file is queued for a truly seamless loop. Gapless is enabled by default for new configs, and the pre-fetched next track now gets the EQ applied too (previously the seamless switch skipped the equalizer).
- **Favorites & playlists import from an older install (v1.4.11)** — ⚙ → "Import favorites & playlists...": pick the folder of your old LRed build (a fresh portable extract counts) and favorites.json/playlists.json merge into the current library with dedup (same tracks and entries are skipped, playlists with the same name are united).
- **Smarter recommendations (v1.4.11)** — the feed's "similar to" chain now starts with Deezer related artists (their top tracks are real recommendations, not the same artist), the global block mixes the Deezer chart into Audius trends, and iTunes songs close the chain. Deezer quietly no-ops in regions where its API is blocked — the feed just builds from the rest.
- **78 genres in the feed, was 22 (v1.4.11)** — every genre knows its backend route, and every value was verified with live requests: 56 genres are Audius trending enum values, 48 are HearThis categories (that's where breakcore, hardcore, psytrance, IDM, dub techno and melodic house live — Audius has no enum for them), and the niche hardtekk/hardbass/dreamcore/nightcore/speedcore/frenchcore (tags, not enums anywhere) fall back to a single Audius keyword search — only when their main routes come up empty. Picking a genre no longer mixes in the global chart and underground; old config values are untouched, and a genre unknown to an older build degrades honestly.
- **Security & memory audit (v1.4.11)** — the whole codebase passed an audit, and the auditor itself now runs in CI (`scripts/audit_v1411.py`): path traversal from imported playlists is closed (track ids are sanitized in every cache-filename spot — an evil `../../evil` id lands safely inside the cache folder, verified functionally); playlist-by-URL and cover downloads (7 modules) are streamed in chunks with size caps (5/10 MB) so a huge or endless response can't eat RAM; covers already in cache are no longer re-downloaded on every play; a 30-iteration soak of the real app (background feed builds, PhotoImage churn, search-cache churn) shows flat RSS (+28 KB), stable thread and file-descriptor counts, idle CPU 0.3%; an AST scan of all 28 modules confirms every network call has a timeout, every subprocess call is list-based (no shell), and there is no eval/exec/pickle/os.system/verify=False anywhere. Secrets stay out of logs (SC client_id is public and logged truncated; the Last.fm session key is never printed).
- **YouTube Music that stays musical (v1.4.9)** — YouTube removed the shelves (Songs/Videos) from the search response: the result became a flat list where cover videos from TV shows with millions of views outranked real catalog songs, and the songs were cut off by the result limit. The player re-ranks rows by type: catalog songs on top, videos below, non-music at the tail — the YouTube order is preserved within each group, so "daft punk one more time" starts with Daft Punk songs, not covers.
- **YouTube Music as the main search (v1.4.8)** — the source many players only dream about: search goes straight to music.youtube.com (InnerTube, plain requests — no yt-dlp in the main process), so you get **songs** with covers instead of random uploader videos, and every row carries the artist's REAL channel (main or auto-"- Topic") — which also feeds the artist profile. yt-dlp stays as the fallback search. The key `youtube` did not change: config, favorites and cache stay compatible.
- **YouTube downloads fixed for real (v1.4.8)** — the previous builds carried no JS runtime, and modern yt-dlp without one is locked to a single crippled client that YouTube answers with the "Sign in to confirm you're not a bot" wall. Every portable build now bundles `qjs` (quickjs-ng, ~2 MB, statically linked) plus `yt-dlp-ejs`, so YouTube's JS challenges are solved locally — and if a sign-in wall still appears, the status line says it plainly: enable cookies in ⚙ → YouTube, or the same track is fetched from another source. ⚙ also shows the detected JS runtime next to the yt-dlp version.
- **Gapless (v1.4.6)** — a toggle in ⚙ (v1.4.11: on by default for new configs; existing configs keep their choice): the next track of the queue is pre-fetched into cache in the background and handed to the mixer's native queue, so it starts **without a pause** at the exact end of the current one. Linear queue and loop; with Speed/Pitch/EQ or in shuffle — the usual switch (honestly documented in the setting itself).
- **Download button in the top-right (v1.4.6)** — one click next to the search: save the playing (or selected) track to disk with tags and cover, toggle the auto-source option right in the menu, open the audio-cache folder, see the cache size. No digging through context menus.
- **Last.fm scrobbling (v1.4.6)** — connect once in ⚙ (the standard browser-approval flow), then every track is scrobbled by the official Last.fm rule (≥ 30 s AND ≥ half the track or 4 min); "now playing" updates on track start. Works across gapless switches too; half-heard previews are never scrobbled.
- **30-second previews are honest now (v1.4.6)** — Deezer and iTunes moved to the bottom of the source list (they are the only preview-only sources and read like "primary" at the top), preview rows are marked `•30s` in the duration column, the status line says the full version lives on other sources, and a once-per-session dialog explains it in plain words.
- **8 audio sources, zero API keys** — SoundCloud, Bandcamp, YouTube Music, Audius, HearThis.at (remixes/bootlegs), ccMixter (Creative Commons remixes) + Deezer and iTunes (30-sec previews, at the bottom of the list). Search hits them all at once; dedupe kills double entries (v1.4.1).
- **Auto-source downloads (v1.4.5)** — a toggle in ⚙ (on by default): when a track can't be downloaded from its source (18+, geo-block, hiccup), the player finds the **same song** (artist + title, duration within tolerance) on another source and pulls it from there — chain SoundCloud → Audius → HearThis → YouTube, no loops, no dupes; the queue row honestly shows the swap. "Save to disk" export uses it too.
- **Spotify-style synced lyrics (v1.4.4)** — the current line is highlighted in time with the vocals. Multi-provider chain with **automatic fallback**: **LRCLIB → NetEase → Lyrics.ovh** — if the first provider has no text for this track, the player switches to the next one by itself (synced wins; a plain result is upgraded to synced if a later provider has one). The panel header shows whose source fired ("Synced • NetEase"). Click a line to seek, ±0.5 s calibration, auto-scroll with manual mode, local .lrc/.txt supported.
- **Speed & pitch + equalizer in one window (v1.4.2)** — the sliders button in the transport row opens a persistent window: **EQ** (presets Off/Bass/Vocal/Rock/Electro/V-shape/Custom + low/mid/high sliders) and **Speed & tone** (0.75x–1.5x, −6..+6 semitones, echo — Nightcore and Slowed+Reverb presets). Switching a preset never restarts the track; position, pause and the lyrics timeline stay in place (the player rescales the playback position). Everything runs through the built-in ffmpeg — nothing to install.
- **Track radio (v1.4.0)** — right-click any track → the queue instantly fills with similar tracks (SoundCloud/Audius related endpoints, YouTube's RD mix); with a top-up by artist search when related is thin.
- **Clickable chapters from timestamps (v1.4.0)** — for hour-long YouTube mixes the progress bar gets chapter markers: click to jump, hover for the tooltip, the current chapter name sits next to the bar.
- **Clean export (v1.4.0)** — right-click → Save to disk: MP3 with cover art and ID3 tags, or OGG with Vorbis tags; same-format copies are byte-exact (no re-encoding).
- **Artist profile (v1.4.7)** — right-click "Artist profile" (or double-click the artist column) opens the artist's REAL channels, not the uploader of the found video: the player finds the artist's own YouTube channels by name (main, auto-generated "- Topic", VEVO — lyrics/TV uploaders are skipped), merges their tracks with dedup, fixes the artist name on every row, and rescues old favorites without an artist id by a name search that now includes YouTube itself. Double-click starts a track and queues the whole artist list.
- **Three interface shells (v1.3.32)** — three real layouts over the same live lists: **Default** (tabs on top, track card and controls at the bottom), **Spotify** (sidebar navigation, slim player bar with cover, progress and volume) and **Nuclear** (icon rail on the left, "now playing" banner on top, Queue panel on the right). The choice survives relaunch and combines with all 14 themes.
- **Vector icons + bigger buttons (v1.4.2–v1.4.3)** — every icon is drawn with primitives (PIL) in the theme color: no more tofu boxes on systems without emoji fonts, and every icon matches its button; the transport is 39 px, Play 52 px.
- **Low-end first (v1.4.3)** — ~84 MB full UI launch vs ~113 MB earlier (−26%): yt-dlp lives in a separate process (the main process never imports it), imageio-ffmpeg/mutagen are lazy, no background prefetching; download requests spawn **no CMD windows** on Windows; Python **3.8+** is enough (auto-checked by CI).
- **Playlist import (v1.3.28)** — by link (YouTube / Spotify / Deezer — no keys or login), by file (M3U/M3U8, PLS, XSPF, Exportify CSV, TXT, JSON) or by pasting an "Artist - Track" list (VK Music, Yandex Music, Apple Music and any other service). Tracks are matched automatically in the player's sources; unmatched rows stay marked. Export back to M3U/TXT/JSON.
- **Recommendations feed** — personal picks from favorites and listening history ("Similar to: …"), global Audius trends + Deezer chart, 78 genres across three backend routes (Audius trending enum / HearThis categories / keyword search for the niche ones) and a period filter; already-heard tracks are excluded.
- **Quality-of-life** — 🔀 shuffle that never repeats within a pass, ⏱ sleep timer (15–90 min with countdown), hotkeys in any keyboard layout (Space, Ctrl+→/←, Ctrl+↑/↓, Ctrl+T/F/L), global media keys caught even without window focus, "Copy: artist — track" in every context menu, ⏵ resume of the last track from the saved second, repeat-one.
- **14 UI themes** with live preview (gallery, Ctrl+T) and a WCAG contrast validator (v1.4.5 raised the whole palette to the unslop bar: muted text ≥ 4.5:1 on every surface) — including 5 New Year themes (v1.4.11): Garland, Candy Cane, Snowy, Tangerine and New Year Night.
- **First-run wizard** styled like a Windows installer: theme → language → extras.
- **Metadata without keys** — Deezer/iTunes/MusicBrainz/Wikipedia: covers, genre, year, artist bio, "About track" window.
- **Reliable storage** — config.json, history.json and playlists are written atomically with a .bak backup: a power cut no longer wipes settings to defaults.
- **Smart queue and fallback** — broken/18+ tracks never break the queue; after the list ends — recommendations.

## Sources

| Source | Content | API-key free |
|--------|---------|--------------|
| SoundCloud | Full tracks | ✅ client_id parsed automatically (or set in ⚙) |
| Bandcamp | Full tracks | ✅ Search via autocomplete_elastic |
| YouTube Music | Full tracks | ✅ yt-dlp + bundled JS runtime in a separate process, incl. 18+ via cookies |
| Audius | Full tracks | ✅ Decentralized, host registry api.audius.co |
| HearThis | Full tracks (remixes) | ✅ Public API v2 |
| ccMixter | Full tracks (CC remixes) | ✅ Public API |
| Deezer | 30-sec previews | ✅ Public API |
| iTunes | 30-sec previews | ✅ Public API |

## Why it is cheap on low-end hardware

- **yt-dlp lives in a separate process** (`yt_worker.py`) — the main process never imports yt_dlp (that is 45–70 MB of RAM saved); the worker only runs while YouTube search/download is active, then the memory goes back to the system. YouTube search itself is a plain requests call to YouTube Music (v1.4.8) and does not spawn the worker at all.
- **Full player launch — ~84 MB RSS** (paired v1.4.2 vs v1.4.3 measurement, SDL dummy); covers are decoded via `Image.draft()`, PIL buffers are closed immediately; `gc.collect()` after heavy pipelines.
- `imageio_ffmpeg` and `mutagen` are not imported at startup at all — lazy resolution at the first real call.
- Below-normal process priority (BELOW_NORMAL / nice +5) — the game is always served first; adaptive UI timer 50/150 ms.
- A single CacheManager (audio+covers+lyrics) with an LRU budget of 50–5000 MB configurable in ⚙; the file being played is protected from eviction.

## Install and run

```bash
git clone https://github.com/project1rebirth/LRed-Music-Player.git
cd LRed-Music-Player
pip install -r requirements.txt
python music_player/main.py
```

No need to install FFmpeg separately — the `imageio-ffmpeg` pip package ships a working binary. The first launch opens the setup wizard (theme → language → extras); it never nags again.

On Windows, Python 3.8+ with "tcl/tk" enabled (on by default in official installers) is enough.
Python 3.8 compatibility is enforced by `scripts/check_py38_compat.py` (syntax + API + vermin) in CI.

## Controls

- **Ctrl+T** — next theme (🎨 opens the gallery with live preview)
- **Ctrl+F** — jump to the search box
- **Ctrl+L** — lyrics panel
- **Right-click a track** — Play / Favorite / About track / Artist profile / Track radio / Save to disk
- **Double-click** — the track becomes a queue (search, favorites, feed, playlists, artist profile)
- **♦ Playlists** — "Import…" (link / file / pasted list), "Match tracks" (in background, button turns into "Stop"), double-click an unmatched row = match & play; right-click a playlist — export to M3U/TXT/JSON
- **🔁 (next to ⏭)** — repeat the current track; the active button is highlighted with the theme accent
- **Sliders button in the transport row** — the persistent "EQ & Speed" window
- **Click the progress bar** — seek
- ⚙ — settings: sources, cache, yt-dlp (version + one-click update), loop, fallback, auto-source

## Tests

The bench is 800+ checks in `scripts/` (unit + UI checks under Xvfb + live e2e + mutation protocols). Offline ones:

```bash
pip install -r requirements.txt
python scripts/test_player_logic.py    # 88 logic checks
python scripts/test_themes_units.py    # palette checks
python scripts/test_lyrics_units.py    # lyrics checks
python scripts/test_lyrics_sources.py  # fallback chain on a local mock server
python scripts/test_sc_hls.py          # SoundCloud HLS checks
python scripts/test_recommendations.py # feed checks
python scripts/test_artist_profile.py  # artist profile checks
python scripts/test_history.py         # history checks
python scripts/test_favorites.py       # favorites checks
python scripts/test_playlist_import.py # playlist import checks
python scripts/check_py38_compat.py    # Python 3.8 compatibility
```

UI tests need a display or Xvfb (`xvfb-run -a python scripts/test_lyrics_ui.py`, audio — `SDL_AUDIODRIVER=dummy`). Live tests (`test_sources_live.py` etc.) hit real APIs and mark datacenter blocks as SKIP, not FAIL. The full local set: `scripts/run_ci_local.sh batch1 batch2` (32 stands).

CI (`.github/workflows/ci.yml`) runs the offline part of the bench under `xvfb-run` on every push.

## Structure

```
music_player/          # the app (run: python music_player/main.py)
  main.py              # UI and orchestration (Tkinter)
  audio_player.py      # pygame mixer, HLS assembly, ffmpeg EQ/speed pipeline
  yt_worker.py         # yt-dlp worker in a separate process
  *_api.py             # sources: soundcloud/bandcamp/youtube/deezer/itunes/audius/hearthis/ccmixter
  artist_profile.py    # artist profile dispatcher (6 sources)
  recommendations.py   # feed builder (Audius trends + personalization)
  history.py           # listening history (feed seeds)
  playlist_manager.py  # playlists storage (playlists.json, atomic + backup)
  playlist_import.py   # import: YouTube/Spotify/Deezer links, M3U/PLS/XSPF/CSV/TXT/JSON, matcher
  lyrics.py            # LRC parser, fallback chain (LRCLIB/NetEase/Lyrics.ovh), panel
  themes.py            # 9 palettes + contrast validator
  wizard.py            # first-run wizard
  cache_manager.py     # single LRU cache audio/covers/lyrics
  favorites_manager.py # favorites (atomic write + backup)
  exporter.py          # "Save to disk" (MP3/OGG + tags via mutagen)
scripts/               # test bench (800+ checks) + mutation protocols
packaging/winget/      # ready-to-submit winget manifests + instructions
docs/screenshots/      # screenshots used by the README
```

Detailed per-version history (with the reasoning behind each decision) — [music_player/README.md](music_player/README.md); a compact list — [CHANGELOG.md](CHANGELOG.md).

## Legal notice

This is a client of the public APIs of the listed services; the player does not host or distribute content itself. Deezer and iTunes only provide official 30-second previews. Full tracks are played via the public interfaces of the respective platforms (SoundCloud, Audius, HearThis, ccMixter) — please follow their terms of use. The project is not affiliated with these platforms and is not intended to bypass paid content; the YouTube functionality is based on yt-dlp (Unlicense). Music in the screenshots is demo data.

## License

[MIT](LICENSE)
