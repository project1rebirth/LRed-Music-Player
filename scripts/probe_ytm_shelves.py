"""Сырая структура полок YTM-поиска InnerTube (диагностика релевантности v1.4.8).

Печатает полки в порядке документа: title + первые videoId — видно, какая
полка идёт первой (Songs vs Videos) и почему каверы обгоняют оригиналы.
"""
import os
import sys

sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("MP_SETUP", "0")

import requests

from youtube_api import YTM_CLIENT, YTM_INNERTUBE_URL, _find_dicts

QUERY = sys.argv[1] if len(sys.argv) > 1 else "radiohead creep"

r = requests.post(
    YTM_INNERTUBE_URL,
    params={"key": "AIzaSyC9XL3ZjWddXya6X74dJoCTL-WEYFDNX30",
            "prettyPrint": "false"},
    json={"context": {"client": YTM_CLIENT}, "query": QUERY},
    headers={"Content-Type": "application/json",
             "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
             "X-Origin": "https://music.youtube.com",
             "Referer": "https://music.youtube.com/"},
    timeout=15,
)
print("HTTP", r.status_code)
data = r.json()


def shelf_title(shelf):
    runs = ((shelf.get("title") or {}).get("runs")) or []
    return "".join(x.get("text", "") for x in runs)


# полки в порядке документа
shelves = _find_dicts(data, "musicShelfRenderer")
cards = _find_dicts(data, "musicCardShelfRenderer")
print(f"musicShelfRenderer: {len(shelves)} | musicCardShelfRenderer: {len(cards)}")
for c in cards:
    print(f"CARD '{shelf_title(c)}': {len(c.get('contents') or [])} items")
    for it in (c.get("contents") or [])[:3]:
        pr = (it.get("musicResponsiveListItemRenderer")
              or it.get("musicCardShelfRenderer") or {})
        print("   ", str(pr)[:120])

for i, sh in enumerate(shelves):
    title = shelf_title(sh)
    items = sh.get("contents") or []
    print(f"SHELF #{i} '{title}': {len(items)} items")
    for it in items[:6]:
        flex = it.get("flexColumns") or []
        head = ""
        if flex:
            rend = (flex[0].get("musicResponsiveListItemFlexColumnRenderer") or {})
            runs = (rend.get("text") or {}).get("runs") or []
            head = "".join(x.get("text", "") for x in runs)
        pid = ((it.get("playlistItemData") or {}).get("videoId")) or ""
        print(f"    vid={pid!r:>14} | {head[:60]}")
