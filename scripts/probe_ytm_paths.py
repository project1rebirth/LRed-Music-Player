"""Путь каждого musicResponsiveListItemRenderer в YTM-ответе:
где лежит (карточка/плоский список), title, videoId, канал артиста."""
import os
import sys

sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("MP_SETUP", "0")

import json

data = json.load(open("/tmp/ytm_raw.json"))


def walk(o, path="root"):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "musicResponsiveListItemRenderer" and isinstance(v, dict):
                yield path + "." + k, v
            else:
                yield from walk(v, path + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")


def tail_path(p, n=2):
    parts = p.replace("]", "").replace("[", ".").split(".")
    return ".".join(x for x in parts[-n:] if x)


def first_run_text(item, col=0):
    flex = item.get("flexColumns") or []
    if col >= len(flex):
        return ""
    rend = (flex[col].get("musicResponsiveListItemFlexColumnRenderer") or {})
    runs = (rend.get("text") or {}).get("runs") or []
    return "".join(x.get("text", "") for x in runs)


def item_channel(item):
    flex = item.get("flexColumns") or []
    for fc in flex:
        rend = (fc.get("musicResponsiveListItemFlexColumnRenderer") or {})
        for r in (rend.get("text") or {}).get("runs") or []:
            bid = (((r.get("navigationEndpoint") or {}).get("browseEndpoint") or {})
                   .get("browseId") or "")
            if bid.startswith("UC"):
                return r.get("text", ""), bid
    return "", ""


n = 0
for p, it in walk(data):
    n += 1
    vid = (it.get("playlistItemData") or {}).get("videoId") or ""
    title = first_run_text(it, 0)
    sub = first_run_text(it, 1)
    ch, bid = item_channel(it)
    print(f"#{n:2d} [{tail_path(p):38s}] vid={vid!r:>14} title={title[:44]!r}")
    print(f"      sub={sub[:40]!r} channel={ch[:30]!r} bid={bid[:16]}")

# карточка целиком
card = None
def find_card(o):
    global card
    if isinstance(o, dict):
        if "musicCardShelfRenderer" in o and card is None:
            card = o["musicCardShelfRenderer"]
        for v in o.values():
            find_card(v)
    elif isinstance(o, list):
        for v in o:
            find_card(v)

find_card(data)
if card:
    print("\n=== CARD ===")
    print("title runs:", "".join(x.get("text", "") for x in ((card.get("title") or {}).get("runs") or [])))
    print("contents keys:", [(type(c).__name__, list((c or {}).keys())[:4]) for c in (card.get("contents") or [])])
