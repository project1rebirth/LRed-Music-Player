"""Что реально лежит в YTM-ответе: счётчики рендереров по всей глубине."""
import os
import sys
import json
from collections import Counter

sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("MP_SETUP", "0")

import requests

from youtube_api import YTM_CLIENT, YTM_INNERTUBE_URL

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
data = r.json()

cnt = Counter()
keys = set()


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            keys.add(k)
            if k.endswith("Renderer") or k.endswith("ViewModel"):
                cnt[k] += 1
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


walk(data)
print("HTTP", r.status_code, "| bytes:", len(r.content))
print("--- рендереры/view-модели (count>0) ---")
for k, v in cnt.most_common(30):
    print(f"{v:4d}  {k}")
json.dump(data, open("/tmp/ytm_raw.json", "w"), ensure_ascii=False)
print("raw dumped to /tmp/ytm_raw.json")
