#!/usr/bin/env python3
"""Проверка yt-dlp: свежий ли он в requirements.txt относительно PyPI.

Зачем: в portable-сборке yt-dlp живёт внутри exe и обновляется только новым
релизом плеера. Устаревший yt-dlp = YouTube-поиск молча пустеет. Этот скрипт
(только stdlib, для cron-агента без pip) сообщает: latest на PyPI, floor-pin
в requirements.txt, MIN_YTDLP_VERSION приложения, вердикт.

v1.4.8: попутно проверяет свежесть yt-dlp-ejs (External JS — без него у
yt-dlp нет JS-челлендж-провайдеров, YouTube ловит бот-стену «не качает»).

Выход (для человека и cron): человекочитаемый текст + одна строка JSON.
Коды выхода: 0 — свежий; 1 — есть новый yt-dlp (рекомендуется релиз);
2 — не удалось узнать.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

REQ = Path("/home/z/my-project/requirements.txt")
YT_API = Path("/home/z/my-project/music_player/youtube_api.py")
PYPI = "https://pypi.org/pypi/yt-dlp/json"
PYPI_EJS = "https://pypi.org/pypi/yt-dlp-ejs/json"


def parse_version(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s))[:4])


def main():
    try:
        req_text = REQ.read_text(encoding="utf-8")
    except Exception as e:
        print(f"FAIL: requirements.txt не читается: {e}")
        return 2
    m = re.search(r"yt-dlp>=([0-9.]+)", req_text)
    if not m:
        print("FAIL: в requirements.txt нет yt-dlp>=пин")
        return 2
    pinned = m.group(1)

    min_ver = ""
    try:
        ytext = YT_API.read_text(encoding="utf-8")
        mm = re.search(r"MIN_YTDLP_VERSION\s*=\s*\(([0-9,\s]+)\)", ytext)
        if mm:
            parts = [p.strip() for p in mm.group(1).split(",") if p.strip()]
            min_ver = ".".join(parts)
    except Exception:
        pass

    try:
        req = urllib.request.Request(PYPI, headers={"User-Agent": "LRed-health/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read().decode())
        latest = data["info"]["version"]
    except Exception as e:
        print(f"FAIL: PyPI недоступен: {e}")
        return 2

    outdated = parse_version(latest) > parse_version(pinned)
    gap = (parse_version(latest)[0] - parse_version(pinned)[0]) if outdated else 0

    # v1.4.8: свежесть yt-dlp-ejs (пин yt-dlp-ejs==X.Y.Z в requirements)
    ejs_pinned, ejs_latest, ejs_outdated = "", "", False
    try:
        me = re.search(r"yt-dlp-ejs==([0-9.]+)", req_text)
        if me:
            ejs_pinned = me.group(1)
            req2 = urllib.request.Request(PYPI_EJS, headers={"User-Agent": "LRed-health/1.0"})
            with urllib.request.urlopen(req2, timeout=20) as r:
                ejs_latest = json.loads(r.read().decode())["info"]["version"]
            ejs_outdated = parse_version(ejs_latest) > parse_version(ejs_pinned)
    except Exception:
        pass

    verdict = "OK: yt-dlp актуален" if not outdated else \
        f"OUTDATED: в requirements.txt {pinned}, на PyPI {latest} — рекомендуется " \
        "новый релиз плеера (в portable yt-dlp обновляется только релизом)"
    print(verdict)
    if ejs_pinned:
        print(f"  yt-dlp-ejs: pinned={ejs_pinned} latest={ejs_latest or '?'} "
              f"-> {'OUTDATED' if ejs_outdated else 'OK'}")
    print(f"  pinned(floor)={pinned}  latest={latest}  min_required={min_ver or '?'}")
    print(json.dumps({
        "status": "outdated" if outdated else "ok",
        "pinned": pinned, "latest": latest, "min_required": min_ver,
        "major_gap": gap,
        "ejs_pinned": ejs_pinned, "ejs_latest": ejs_latest,
        "ejs_outdated": ejs_outdated,
    }, ensure_ascii=False))
    return 1 if outdated else 0


if __name__ == "__main__":
    sys.exit(main())
