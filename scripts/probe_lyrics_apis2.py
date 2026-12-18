"""
Дочинка: ChartLyrics (почему 404?) и Genius без ключа (search/multi + парс страницы).
Запуск: python3 scripts/probe_lyrics_apis2.py
"""
import html as html_mod
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
HEAD = {"User-Agent": UA}


def get(url, headers=None, timeout=12):
    t0 = time.time()
    req = urllib.request.Request(url, headers=dict(HEAD, **(headers or {})))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), time.time() - t0, ""
    except urllib.error.HTTPError as e:
        return e.code, (e.read() or b"").decode("utf-8", "replace")[:300], time.time() - t0, f"HTTP {e.code}"
    except Exception as e:
        return None, "", time.time() - t0, f"{type(e).__name__}: {e}"


def chart_cl(artist, title):
    q = urllib.parse.urlencode({"artist": artist, "song": title})
    code, body, dt, err = get(f"http://api.chartlyrics.com/apiv1.asmx/SearchLyricDirect?{q}")
    print(f"  ChartLyrics http: {dt:.1f}s {err} | {re.sub(chr(10), ' ', body)[:200]}")
    code, body, dt, err = get(f"https://api.chartlyrics.com/apiv1.asmx/SearchLyricDirect?{q}")
    print(f"  ChartLyrics https: {dt:.1f}s {err} | {re.sub(chr(10), ' ', body)[:200]}")
    code, body, dt, err = get("http://api.chartlyrics.com/apiv1.asmx/SearchLyricText?"
                              + urllib.parse.urlencode({"text": f"{artist} {title}"}))
    print(f"  ChartLyrics Text: {dt:.1f}s {err} | {re.sub(chr(10), ' ', body)[:200]}")


def genius(artist, title):
    q = urllib.parse.quote(f"{artist} {title}")
    code, body, dt, err = get(f"https://genius.com/api/search/multi?q={q}")
    if code != 200:
        print(f"  Genius search: {dt:.1f}s {err} | {body[:120]}")
        return
    data = json.loads(body)
    hits = []
    for sec in data.get("response", {}).get("sections", []):
        for h in sec.get("hits", []):
            if h.get("type") == "song":
                hits.append(h["result"])
    if not hits:
        print("  Genius search: ок, но песен 0")
        return
    r0 = hits[0]
    print(f"  Genius search: {dt:.1f}s ок: {r0.get('full_title')} | path={r0.get('path')}")
    code, body, dt, err = get("https://genius.com" + r0.get("path", ""))
    if code != 200:
        print(f"  Genius page: {dt:.1f}s {err}")
        return
    blocks = re.findall(r'<div[^>]*data-lyrics-container="true"[^>]*>(.*?)</div>',
                        body, re.S | re.I)
    text = ""
    for b in blocks:
        b = re.sub(r"<br\s*/?>", "\n", b, flags=re.I)
        b = re.sub(r"</p>", "\n", b, flags=re.I)
        b = re.sub(r"<[^>]+>", "", b)
        text += html_mod.unescape(b) + "\n"
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    size_kb = len(body) / 1024
    print(f"  Genius page: {dt:.1f}s {size_kb:.0f} KB, блоков {len(blocks)}, "
          f"текст {len(text)} симв | {text[:80]!r}")


for artist, title in (("Radiohead", "Creep"), ("Кино", "Группа крови")):
    print(f"\n=== {artist} — {title} ===")
    chart_cl(artist, title)
    genius(artist, title)
