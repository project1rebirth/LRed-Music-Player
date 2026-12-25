#!/usr/bin/env python3
"""LIVE-тесты v1.4.10, раунд 2 — глубокий обход публичных инстансов.

Раунд 1 (test_yt_alt_live.py) показал: каталоги kavin.rocks/cobalt.best
недоступны, топ каталога Invidious — yggdrasil/мёртвые. Раунд 2:
  1) полный каталог api.invidious.io + пробы КАЖДОГО https-инстанса;
  2) прямые пробы известных Piped API-узлов (без каталога kavin);
  3) пробы сообщества Cobalt (известные имена);
  4) yt-dlp: попытки обхода бот-стены через player_client;
  5) e2e (_try_alt_download) на любом живом инстансе;
  6) повтор офлайн-набора test_yt_alt.py на текущем HEAD.
"""

import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, "/home/z/my-project/music_player")

import requests  # noqa: E402
import yt_alt_api as alt  # noqa: E402

VID = "jNQXAC9IVRw"
WATCH_URL = f"https://www.youtube.com/watch?v={VID}"
OUT_CSV = "/home/z/my-project/download/live_tests_v1.4.10_part2.csv"

RESULTS = []


def rec(group, name, target, status, detail, ms):
    RESULTS.append({"group": group, "name": name, "target": target or "-",
                    "status": status, "ms": int(ms), "detail": detail})
    print(f"[{status:^8}] {name} @ {target or '-'}: {detail} ({int(ms)} ms)", flush=True)


def raw_probe(url, method="get", timeout=12, **kw):
    """(status, json|None, err|None, ms)"""
    t0 = time.monotonic()
    try:
        h = {"User-Agent": alt._UA, "Accept": "application/json"}
        if method == "get":
            r = requests.get(url, headers=h, timeout=timeout, **kw)
        else:
            r = requests.post(url, headers=h, timeout=timeout, **kw)
        ms = (time.monotonic() - t0) * 1000
        try:
            j = r.json()
        except Exception:
            j = None
        return r.status_code, j, None, ms
    except Exception as e:
        return None, None, e, (time.monotonic() - t0) * 1000


# ---------------------------------------------------------- invidious

def probe_invidious_one(base):
    st, j, err, ms = raw_probe(f"{base}/api/v1/videos/{VID}")
    if err:
        return (base, "FAIL", f"сеть: {str(err)[:80]}", ms, None)
    if st != 200 or not isinstance(j, dict):
        return (base, "FAIL", f"HTTP {st}, JSON нет", ms, None)
    fmts = j.get("adaptiveFormats") or []
    if not fmts:
        return (base, "FAIL", f"HTTP 200, adaptiveFormats пусто "
                f"(title={str(j.get('title'))[:30]!r})", ms, None)
    url = alt._best_audio(fmts)
    if not url:
        return (base, "FAIL", f"HTTP 200, форматов {len(fmts)}, но аудио не найдено",
                ms, None)
    return (base, "OK", f"HTTP 200, аудио-форматов {len(fmts)}, ссылка получена",
            ms, url)


def sweep_invidious():
    t0 = time.monotonic()
    st, j, err, ms = raw_probe("https://api.invidious.io/instances.json", timeout=15)
    if err or not isinstance(j, list):
        rec("каталог-2", "полный каталог Invidious", "api.invidious.io", "FAIL",
            f"{err or st}", ms)
        return
    bases = [str(i.get("uri", "")).rstrip("/") for _n, i in j
             if isinstance(i, dict) and i.get("type") == "https"
             and i.get("api") is not False]
    bases = [b for b in bases if b]
    rec("каталог-2", "полный каталог Invidious", "api.invidious.io", "OK",
        f"https/API инстансов в каталоге: {len(bases)}",
        (time.monotonic() - t0) * 1000)
    hits = []
    with cf.ThreadPoolExecutor(max_workers=10) as pool:
        for base, status, detail, ms, url in pool.map(probe_invidious_one, bases):
            rec("resolve-2", "GET /api/v1/videos/{id}", base, status, detail, ms)
            if url:
                hits.append((base, url))
    return hits


# ------------------------------------------------------------- piped

PIPED_API = [
    "https://pipedapi.kavin.rocks",
    "https://pipedapi.adminforge.de",
    "https://api.piped.private.coffee",
    "https://pipedapi.drgns.space",
    "https://pipedapi.darkness.services",
    "https://pipedapi.leptons.xyz",
    "https://piped-api.lunar.icu",
    "https://pipedapi.r4fo.com",
    "https://pipedapi.owo.si",
    "https://pipedapi.nosebs.ru",
    "https://pipedapi.reallyaweso.me",
    "https://pipedapi.smnz.de",
]


def probe_piped_one(base):
    st, j, err, ms = raw_probe(f"{base}/streams/{VID}")
    if err:
        return (base, "FAIL", f"сеть: {str(err)[:80]}", ms, None)
    if st != 200 or not isinstance(j, dict):
        return (base, "FAIL", f"HTTP {st}, JSON нет", ms, None)
    streams = j.get("audioStreams") or []
    if not streams:
        return (base, "FAIL", f"HTTP 200, audioStreams пусто "
                f"(title={str(j.get('title'))[:30]!r})", ms, None)
    url = alt._best_audio(streams)
    if not url:
        return (base, "FAIL", f"HTTP 200, потоков {len(streams)}, но URL аудио нет",
                ms, None)
    proxied = "pipedproxy" in url or "proxy" in url
    return (base, "OK", f"HTTP 200, потоков {len(streams)}, ссылка получена "
            f"({'прокси инстанса' if proxied else 'прямая googlevideo'})", ms, url)


def sweep_piped():
    hits = []
    with cf.ThreadPoolExecutor(max_workers=12) as pool:
        for base, status, detail, ms, url in pool.map(probe_piped_one, PIPED_API):
            rec("resolve-2", "GET /streams/{id}", base, status, detail, ms)
            if url:
                hits.append((base, url))
    return hits


# ------------------------------------------------------------ cobalt

COBALT_COMMUNITY = [
    "https://capi.3kh0.net",
    "https://api.cobalt.best",
    "https://cobalt-api.ayo.tf",
    "https://co.otomir23.me",
    "https://cobalt.255x.ru",
    "https://api.c0ba.lt",
    "https://cobalt-api.dwnld.nichinichi.moe",
]


def probe_cobalt_one(base):
    payload = {"url": WATCH_URL, "downloadMode": "audio", "audioFormat": "mp3",
               "audioBitrate": "192", "filenameStyle": "basic"}
    st, j, err, ms = raw_probe(base + "/", method="post", timeout=15, json=payload)
    if err:
        return (base, "FAIL", f"сеть: {str(err)[:80]}", ms, None)
    if not isinstance(j, dict):
        return (base, "FAIL", f"HTTP {st}, JSON нет", ms, None)
    status = str(j.get("status") or "")
    if status in ("tunnel", "redirect", "stream") and j.get("url"):
        return (base, "OK", f"HTTP {st}, status={status}, ссылка готова (mp3)", ms, j["url"])
    errc = j.get("error")
    code = errc.get("code") if isinstance(errc, dict) else errc
    return (base, "FAIL", f"HTTP {st}, status={status or '-'}, error.code={code}", ms, None)


def sweep_cobalt():
    hits = []
    with cf.ThreadPoolExecutor(max_workers=7) as pool:
        for base, status, detail, ms, url in pool.map(probe_cobalt_one, COBALT_COMMUNITY):
            rec("resolve-2", "POST / (cobalt)", base, status, detail, ms)
            if url:
                hits.append((base, url))
    return hits


# ------------------------------------------------------------- e2e

def run_e2e(backend, base):
    import contextlib
    import io
    import tempfile
    import youtube_api
    from utils import CANCELLED

    api = youtube_api.YouTubeAPI()
    api.alt_backend = backend
    api.alt_base = base
    api.alt_key = ""
    tmp = tempfile.mkdtemp(prefix="alt_live2_")
    base_path = os.path.join(tmp, "me_at_the_zoo")

    buf = io.StringIO()
    t0 = time.monotonic()
    with contextlib.redirect_stdout(buf):
        path = api._try_alt_download(WATCH_URL, base_path)
    ms = (time.monotonic() - t0) * 1000

    if path and path != CANCELLED and os.path.exists(path) \
            and os.path.getsize(path) >= 100 * 1024:
        try:
            p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                "format=duration,format_name", "-of", "json", path],
                               capture_output=True, timeout=30)
            jj = json.loads(p.stdout or "{}")
            info = (jj.get("format") or {})
            rec("e2e-2", "полный цикл (реальный _try_alt_download)",
                f"{backend} {base}", "OK",
                f"{os.path.basename(path)} "
                f"{os.path.getsize(path) // 1024} KB; ffprobe: "
                f"{info.get('format_name', '?')}, {float(info.get('duration', 0)):.1f} c",
                ms)
        except Exception as e:
            rec("e2e-2", "полный цикл", f"{backend} {base}", "СОМНЕНИЕ",
                f"файл есть ({os.path.getsize(path) // 1024} KB), ffprobe: {e}", ms)
    else:
        detail = f"вернул {path!r} — самогашение/fallback"
        rec("e2e-2", "полный цикл (реальный _try_alt_download)",
            f"{backend} {base}", "FAIL", detail, ms)
    with contextlib.suppress(OSError):
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)


# ------------------------------------------------------------ yt-dlp

def ytdlp_clients():
    clients = ["tv_simply", "android", "ios", "mweb", "web_safari"]
    for cl in clients:
        t0 = time.monotonic()
        try:
            p = subprocess.run(
                ["yt-dlp", "--skip-download", "-J", "--no-warnings",
                 "--extractor-args", f"youtube:player_client={cl}", WATCH_URL],
                capture_output=True, timeout=120)
            ms = (time.monotonic() - t0) * 1000
            if p.returncode == 0:
                j = json.loads(p.stdout.decode("utf-8", "replace"))
                rec("движок-2", f"yt-dlp player_client={cl}", "обход бот-стены", "OK",
                    f"«{j.get('title', '?')[:40]}» {j.get('duration')} c, "
                    f"форматов {len(j.get('formats') or [])}", ms)
                return cl
            err_first = (p.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            msg = next((l for l in err_first if "ERROR" in l), err_first[-1] if err_first else "?")
            rec("движок-2", f"yt-dlp player_client={cl}", "обход бот-стены", "FAIL",
                msg[:110], ms)
        except Exception as e:
            rec("движок-2", f"yt-dlp player_client={cl}", "обход бот-стены", "FAIL",
                str(e)[:100], (time.monotonic() - t0) * 1000)
    return None


# ------------------------------------------------------------- main

def main():
    print(f"=== LIVE раунд 2: цель {WATCH_URL} ===\n", flush=True)

    inv_hits = sweep_invidious() or []
    pip_hits = sweep_piped() or []
    cob_hits = sweep_cobalt() or []

    print(flush=True)
    for backend, hits in (("invidious", inv_hits), ("piped", pip_hits),
                          ("cobalt", cob_hits)):
        if hits:
            run_e2e(backend, hits[0][0])
        else:
            rec("e2e-2", f"полный цикл через {backend}", "нет живого инстанса", "SKIP",
                "ни один инстанс не отдал ссылку", 0)

    print(flush=True)
    cl = ytdlp_clients()
    if cl:
        rec("движок-2", "вывод", "обход бот-стены", "OK",
            f"рабочий клиент: {cl} — можно рекомендовать как запасной", 0)

    # CSV (часть 2)
    import csv
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "target", "status", "ms", "detail"])
        w.writeheader()
        w.writerows(RESULTS)

    ok = sum(1 for r in RESULTS if r["status"] == "OK")
    bad = sum(1 for r in RESULTS if r["status"] in ("FAIL", "СОМНЕНИЕ"))
    skip = sum(1 for r in RESULTS if r["status"] == "SKIP")
    print(f"\n=== РАУНД 2: OK={ok}, fail={bad}, skip={skip}, всего={len(RESULTS)}; "
          f"CSV: {OUT_CSV} ===", flush=True)


if __name__ == "__main__":
    main()
