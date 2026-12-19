#!/usr/bin/env python3
"""Generate a one-click PR-creation URL for winget-pkgs with pre-filled form."""
import urllib.parse

BASE = "https://github.com/microsoft/winget-pkgs/compare"
HEAD = "project1rebirth:add-project1rebirth-lred-music-player"
TITLE = "New package: Project1Rebirth.LRed version 1.4.5"
BODY = """### New package

- **PackageIdentifier:** Project1Rebirth.LRed
- **PackageName:** LRed Music Player
- **Version:** 1.4.5
- **Installer type:** zip (nested portable exe, `dist/LRed/LRed.exe`, alias `lred`)
- **Installer source:** official GitHub release of the publisher
  (https://github.com/project1rebirth/LRed-Music-Player/releases/tag/v1.4.5)

**What it is:** LRed (LowRamed) is a lightweight portable music player for low-end
PCs (~84 MB RAM). One search hits 8 audio sources (SoundCloud, Bandcamp, YouTube,
Deezer/iTunes previews, Audius, HearThis, ccMixter); features include synced lyrics
with automatic provider fallback (LRCLIB/NetEase/Lyrics.ovh), EQ + speed & pitch
(Nightcore / Slowed+Reverb), track radio, clickable YouTube chapters, playlist
import, 9 themes and three interface shells. MIT licensed, no API keys required.

- Homepage: https://github.com/project1rebirth/LRed-Music-Player
- Manifests were validated locally (`winget validate` equivalent: YAML schema 1.28.0,
  SHA256 recomputed from the published asset, nested exe path verified in the zip).
- I am the author of the project (GitHub account `project1rebirth`, matches the
  publisher segment of the package identifier).
"""

q = urllib.parse.urlencode({"quick_pull": 1, "title": TITLE, "body": BODY})
url = f"{BASE}/master...{HEAD}?{q}"
print(url)
print("---")
print(f"len: {len(url)}")
