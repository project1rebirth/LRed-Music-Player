#!/usr/bin/env python3
"""Допроб: недокументированные категории HearThis feed + полнота выдачи."""
import json
import urllib.request
from urllib.parse import quote

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      "Accept": "application/json"}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


SLUGS = ["hardtekk", "hardbass", "phonk", "hardcore", "frenchcore", "dreamcore",
         "breakcore", "hardtechno", "uptempo", "happyhardcore", "speedcore",
         "nightcore", "witchhouse", "kpop", "afrobeats", "drill", "ukgarage",
         "psytrance", "hardstyle", "techno"]

for slug in SLUGS:
    url = (f"https://api-v2.hearthis.at/feed/?type=popular&category={quote(slug)}"
           f"&page=1&count=5")
    try:
        data = get(url)
        if isinstance(data, list) and data:
            t = data[0]
            print(f"  OK  {slug:<16} -> {len(data)} треков, пример: "
                  f"{(t.get('user') or {}).get('username','?')} — {t.get('title','?')[:44]} "
                  f"[genre={t.get('genre')}]")
        else:
            print(f"  --  {slug:<16} -> пусто ({type(data).__name__}, {len(data) if isinstance(data, list) else data})")
    except Exception as e:
        print(f"  ERR {slug:<16} {str(e)[:70]}")
