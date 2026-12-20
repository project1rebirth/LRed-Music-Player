#!/usr/bin/env python3
"""PATCH About-секции репозитория LRed (description + homepage + topics).

v1.4.8: добавлен топик youtube-music (источник переехал на YouTube Music),
homepage — прямая ссылка на последний релиз.
Токен: GH_TOKEN из окружения или /tmp/.ghcred.sh.
"""
import json
import os
import urllib.request


def _token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t.strip()
    # /tmp/.ghcred.sh может быть двустрочным (GH_TOKEN + GITHUB_TOKEN):
    # берём значение ПЕРВОЙ строки после знака равенства, без переносов
    for line in open("/tmp/.ghcred.sh"):
        line = line.strip()
        if line.startswith("export ") and "=" in line:
            return line.split("=", 1)[1].strip()
    raise RuntimeError("токен не найден")


TOKEN = _token()
REPO = "project1rebirth/LRed-Music-Player"

BODY = {
    "homepage": "https://github.com/project1rebirth/LRed-Music-Player/releases/latest",
    "description": ("Lightweight music player for low-end PCs: 8 sources incl. YouTube "
                    "Music, 0 API keys, ~84 MB RAM. Portable, no install, Python not "
                    "needed. Windows / Linux / macOS."),
    "topics": [
        "music-player", "audio-player", "tkinter", "pygame", "python",
        "youtube", "youtube-music", "soundcloud", "yt-dlp", "portable",
        "low-end", "windows", "linux", "macos", "equalizer", "lastfm",
    ],
}

data = json.dumps(BODY).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}",
    data=data, method="PATCH",
    headers={"Authorization": f"Bearer {TOKEN}",
             "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    d = json.load(r)
print("OK:", d["full_name"])
print("description:", d.get("description"))
print("homepage:", d.get("homepage"))
print("topics:", ", ".join(d.get("topics") or []))
