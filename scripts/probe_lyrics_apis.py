"""
Проба бесплатных lyrics-API живой сетью — кандидаты на фоллбэк-цепочку
(v1.4.4: «если у первоначального нету текста, то на другой переключится»).
Печатает статус, время и головы ответов, чтобы выбрать источники и
увидеть, какие из них эта сеть режет (как Deezer 403 / YouTube-стена).

Запуск: python3 scripts/probe_lyrics_apis.py
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = ("LRed/1.4.4 (desktop player; low-end friendly; "
      "+https://github.com/project1rebirth/LRed-Music-Player)")
HEAD = {"User-Agent": UA, "Accept": "*/*"}


def get(url, headers=None, timeout=10):
    t0 = time.time()
    req = urllib.request.Request(url, headers=dict(HEAD, **(headers or {})))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, body, time.time() - t0, ""
    except urllib.error.HTTPError as e:
        return e.code, "", time.time() - t0, f"HTTPError {e.code}"
    except Exception as e:
        return None, "", time.time() - t0, f"{type(e).__name__}: {e}"


def head(s, n=90):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return (s[:n] + "…") if len(s) > n else s


QUERIES = [
    ("en", "Radiohead", "Creep"),
    ("ru", "Кино", "Группа крови"),
]


def probe_lrclib(artist, title):
    q = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
    code, body, dt, err = get(f"https://lrclib.net/api/search?{q}")
    if code != 200:
        return f"HTTP {code} {err}"
    try:
        items = json.loads(body)
    except Exception as e:
        return f"битый JSON: {e}"
    if not items:
        return "пусто (0)"
    it = items[0]
    return f"{len(items)} шт; synced={'да' if (it.get('syncedLyrics') or '').strip() else 'нет'} " \
           f"plain={'да' if (it.get('plainLyrics') or '').strip() else 'нет'} | {head(it.get('trackName'))}"


def probe_netease(artist, title):
    q = urllib.parse.urlencode({"s": f"{artist} {title}", "type": 1, "limit": 5, "offset": 0})
    code, body, dt, err = get(f"https://music.163.com/api/search/get?{q}",
                              headers={"Referer": "https://music.163.com"})
    if code != 200:
        return f"HTTP {code} {err}"
    try:
        data = json.loads(body)
    except Exception as e:
        return f"битый JSON: {e}"
    songs = (data.get("result") or {}).get("songs") or []
    if not songs:
        return f"песен 0 (code={data.get('code')})"
    sid = songs[0].get("id")
    name = songs[0].get("name")
    arts = "/".join(a.get("name", "") for a in songs[0].get("artists", []))
    qc = urllib.parse.urlencode({"id": sid, "lv": -1, "tv": -1, "kv": -1})
    code2, body2, dt2, err2 = get(f"https://music.163.com/api/song/lyric?{qc}",
                                  headers={"Referer": "https://music.163.com"})
    if code2 != 200:
        return f"поиск ок ({name}/{arts}), но lyric HTTP {code2} {err2}"
    lrc = ((json.loads(body2).get("lrc") or {}).get("lyric") or "")
    has_stamps = bool(re.search(r"\[\d{1,2}:\d{1,2}", lrc))
    return f"ok: {name} / {arts} id={sid}; lrc {len(lrc)} симв, тайминги={'да' if has_stamps else 'нет'} | {head(lrc)}"


def probe_chartlyrics(artist, title):
    q = urllib.parse.urlencode({"artist": artist, "song": title})
    code, body, dt, err = get(f"http://api.chartlyrics.com/apiv1.asmx/SearchLyricDirect?{q}")
    if code != 200:
        return f"HTTP {code} {err}"
    try:
        root = ET.fromstring(body)
    except Exception as e:
        return f"битый XML: {e} | {head(body)}"
    lyric = (root.findtext("Lyric") or "").strip()
    song = root.findtext("LyricSong") or ""
    arts = root.findtext("LyricArtist") or ""
    return f"ok: {song} / {arts}; lyric {len(lyric)} симв | {head(lyric)}"


def probe_lyricsovh(artist, title):
    path = urllib.parse.quote(f"{artist}/{title}")
    code, body, dt, err = get(f"https://api.lyrics.ovh/v1/{path}")
    if code != 200:
        return f"HTTP {code} {err}"
    try:
        data = json.loads(body)
    except Exception as e:
        return f"битый JSON: {e} | {head(body)}"
    lyric = (data.get("lyrics") or "").strip()
    return f"ok: lyric {len(lyric)} симв | {head(lyric)}"


def probe_netease_ru_headers(artist, title):
    """NetEase иногда требует и cookie — проверим вариант с X-Real-IP."""
    q = urllib.parse.urlencode({"s": f"{artist} {title}", "type": 1, "limit": 3})
    code, body, dt, err = get(f"https://music.163.com/api/search/get/web?{q}",
                              headers={"Referer": "https://music.163.com",
                                       "X-Real-IP": "116.25.146.177"})
    return f"/web-вариант: HTTP {code}, {head(body, 60)} {err}"


for _lang, artist, title in QUERIES:
    print(f"\n=== {artist} — {title} ===")
    for name, fn in (("LRCLIB", probe_lrclib),
                     ("NetEase", probe_netease),
                     ("NetEase /web", probe_netease_ru_headers),
                     ("ChartLyrics", probe_chartlyrics),
                     ("Lyrics.ovh", probe_lyricsovh)):
        t0 = time.time()
        try:
            res = fn(artist, title)
        except Exception as e:
            res = f"ИСКЛЮЧЕНИЕ {type(e).__name__}: {e}"
        print(f"  {name:14s} {time.time()-t0:5.1f}s  {res}")

print("\n=== живой fetch() целиком из lyrics.py ===")
sys.path.insert(0, "/home/z/my-project/music_player")
import lyrics as LY
f = LY.LyricsFetcher(cache_dir="/tmp/lyr_probe_cache")
for _lang, artist, title in QUERIES:
    t0 = time.time()
    res = f.fetch(artist, title, duration=None, audio_path=None)
    print(f"  {artist} — {title}: kind={res['kind']} source={res['source']} "
          f"строк={len(res['lines'])} {time.time()-t0:.1f}s")
