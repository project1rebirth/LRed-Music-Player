#!/usr/bin/env python3
"""Проб 3: keyword-поиск нишевых жанров (Audius search / HearThis search / SC search)."""
import json
import sys
import urllib.request
from urllib.parse import quote

sys.path.insert(0, "/home/z/my-project/music_player")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      "Accept": "application/json"}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


WORDS = ["hardtekk", "hardbass", "dreamcore", "breakcore", "frenchcore",
         "nightcore", "phonk", "speedcore"]

print("== Audius /v1/tracks/search?query= ==")
for w in WORDS:
    try:
        d = get(f"https://api.audius.co/v1/tracks/search?query={quote(w)}&app_name=LRedProbe&limit=4")
        n = len(d.get("data") or [])
        g = ""
        if n:
            g = str(d["data"][0].get("genre"))
        print(f"  {'OK' if n else '--'}  {w:<12} -> {n}  жанр-пример: {g}")
    except Exception as e:
        print(f"  ERR {w}: {str(e)[:60]}")

print()
print("== HearThis /search/?q= ==")
for w in WORDS:
    try:
        d = get(f"https://api-v2.hearthis.at/search/?q={quote(w)}&type=track&page=1&count=4")
        n = len(d) if isinstance(d, list) else -1
        g = ""
        if isinstance(d, list) and d:
            g = str(d[0].get("genre"))
        print(f"  {'OK' if n and n > 0 else '--'}  {w:<12} -> {n}  жанр-пример: {g}")
    except Exception as e:
        print(f"  ERR {w}: {str(e)[:60]}")

print()
print("== SoundCloud search/tracks (client_id плеера) ==")
from soundcloud_api import SoundCloudAPI
try:
    api = SoundCloudAPI()
    cid = api.client_id
    print(f"  client_id: {'есть (' + str(len(cid)) + ' симв.)' if cid else 'НЕТ'}")
    if cid:
        for w in WORDS:
            try:
                d = get(f"https://api-v2.soundcloud.com/search/tracks?q={quote(w)}"
                        f"&client_id={cid}&limit=4")
                col = d.get("collection") or []
                g = str(col[0].get("genre")) if col else ""
                print(f"  {'OK' if col else '--'}  {w:<12} -> {len(col)}  жанр-пример: {g}")
            except Exception as e:
                print(f"  ERR {w}: {str(e)[:60]}")
except Exception as e:
    print(f"  SoundCloudAPI не поднялся: {e}")
