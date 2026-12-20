"""YTM-поиск с фильтром Songs (params=EgWQAQ) vs без фильтра:
структура, порядок, каналы артистов, длительность в fixedColumns."""
import os
import sys

sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("MP_SETUP", "0")

import requests

from youtube_api import YTM_CLIENT, YTM_INNERTUBE_URL

QUERY = "radiohead creep"


def q(params=None):
    body = {"context": {"client": YTM_CLIENT}, "query": QUERY}
    if params:
        body["params"] = params
    return requests.post(
        YTM_INNERTUBE_URL,
        params={"key": "AIzaSyC9XL3ZjWddXya6X74dJoCTL-WEYFDNX30",
                "prettyPrint": "false"},
        json=body,
        headers={"Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                 "X-Origin": "https://music.youtube.com",
                 "Referer": "https://music.youtube.com/"},
        timeout=15,
    ).json()


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "musicResponsiveListItemRenderer" and isinstance(v, dict):
                yield v
            else:
                yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def dump(label, data):
    print(f"===== {label} =====")
    shelves = []

    def collect(o, cur=None):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "musicShelfRenderer" and isinstance(v, dict):
                    shelves.append(v)
                collect(v, cur)
        elif isinstance(o, list):
            for v in o:
                collect(v, cur)

    collect(data)
    print("musicShelfRenderer:", len(shelves))
    items = list(walk(data))
    print("items total:", len(items))
    for i, it in enumerate(items[:14]):
        flex = it.get("flexColumns") or []

        def runs_text(idx):
            if idx >= len(flex):
                return ""
            rend = (flex[idx].get("musicResponsiveListItemFlexColumnRenderer") or {})
            return "".join(x.get("text", "") for x in
                           ((rend.get("text") or {}).get("runs") or []))

        vid = (it.get("playlistItemData") or {}).get("videoId") or ""
        fixed = ""
        for fc in it.get("fixedColumns") or []:
            rend = fc.get("musicResponsiveListItemFixedColumnRenderer") or {}
            fixed += "".join(x.get("text", "") for x in
                             ((rend.get("text") or {}).get("runs") or [])) + " "
        # канал артиста из любого run
        ch, bid = "", ""
        for idx in range(1, len(flex)):
            rend = (flex[idx].get("musicResponsiveListItemFlexColumnRenderer") or {})
            for r in (rend.get("text") or {}).get("runs") or []:
                b = (((r.get("navigationEndpoint") or {}).get("browseEndpoint") or {})
                     .get("browseId") or "")
                if b.startswith("UC"):
                    ch, bid = r.get("text", ""), b
                    break
            if ch:
                break
        print(f"#{i+1:2d} vid={vid!r:>13} | {runs_text(0)[:38]!r} | sub={runs_text(1)[:34]!r}"
              f" | fixed={fixed.strip()[:8]!r} | ch={ch[:22]!r}")


dump("ФИЛЬТР Songs (params=EgWQAQ)", q("EgWQAQ"))
dump("БЕЗ фильтра", q())
