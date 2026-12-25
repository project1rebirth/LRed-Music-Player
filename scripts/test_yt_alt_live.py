#!/usr/bin/env python3
"""LIVE-тесты v1.4.10 (yt_alt_api) — реальные сетевые вызовы из песочницы.

Отличие от scripts/test_yt_alt.py (офлайн, 31 проверка на mock'ах):
здесь реальные HTTP-запросы к каталогам инстансов и самим бэкендам
(Cobalt / Invidious / Piped), реальная закачка потока НАСТОЯЩИМ
YouTubeAPI._try_alt_download, конверт ffmpeg и полный прогон yt-dlp.

Запуск: python3 scripts/test_yt_alt_live.py
Итог:  печатает таблицу в stdout + сохраняет CSV в download/.
"""

import concurrent.futures as cf
import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import time

PROJ = "/home/z/my-project"
sys.path.insert(0, os.path.join(PROJ, "music_player"))

import requests  # noqa: E402
import yt_alt_api as alt  # noqa: E402
import youtube_api  # noqa: E402
from utils import CANCELLED  # noqa: E402

VID = "jNQXAC9IVRw"          # «Me at the zoo», 19 c, без региональных блокировок
WATCH_URL = f"https://www.youtube.com/watch?v={VID}"
OUT_CSV = os.path.join(PROJ, "download", "live_tests_v1.4.10.csv")
COBALT_FALLBACK = [
    "https://api.cobalt.tools",
    "https://cobalt-api.kwiatek.xyz",
    "https://capi.oak.li",
    "https://cobalt-backend.canine.tools",
    "https://cobalt.wet programming",  # никогда не резолвится — проверка самогашения
]
COBALT_FALLBACK[-1] = "https://cobalt.nonexistent.invalid"

RESULTS = []


def rec(group, name, target, status, detail, ms):
    RESULTS.append({
        "group": group, "name": name, "target": target or "-",
        "status": status, "ms": int(ms), "detail": detail,
    })
    print(f"[{status:^8}] {name} @ {target or '-'}: {detail} ({int(ms)} ms)", flush=True)


# ---------------------------------------------------------------- каталоги

def discover_invidious(limit=5):
    t0 = time.monotonic()
    try:
        r = requests.get("https://api.invidious.io/instances.json?sort_by=health",
                         timeout=15, headers={"User-Agent": alt._UA})
        data = r.json()
        out = []
        for _name, info in data:
            if info.get("type") == "https" and info.get("api") is not False:
                out.append(str(info.get("uri", "")).rstrip("/"))
        out = [u for u in out if u][:limit]
        rec("каталог", "список инстансов Invidious", "api.invidious.io",
            "OK" if out else "ПУСТО",
            f"здоровых https/API инстансов в топе: {len(out)}",
            (time.monotonic() - t0) * 1000)
        return out
    except Exception as e:
        rec("каталог", "список инстансов Invidious", "api.invidious.io", "FAIL",
            str(e)[:100], (time.monotonic() - t0) * 1000)
        return []


def discover_piped(limit=5):
    t0 = time.monotonic()
    try:
        r = requests.get("https://piped-instances.kavin.rocks/", timeout=15,
                         headers={"User-Agent": alt._UA})
        data = r.json()
        out = [str(i.get("api_url", "")).rstrip("/")
               for i in data if i.get("api_url")]
        out = [u for u in out if u.startswith("http")][:limit]
        rec("каталог", "список инстансов Piped", "piped-instances.kavin.rocks",
            "OK" if out else "ПУСТО",
            f"получено API-узлов: {len(out)}",
            (time.monotonic() - t0) * 1000)
        return out
    except Exception as e:
        rec("каталог", "список инстансов Piped", "piped-instances.kavin.rocks",
            "FAIL", str(e)[:100], (time.monotonic() - t0) * 1000)
        return []


def discover_cobalt(limit=5):
    t0 = time.monotonic()
    for ep in ("https://instances.cobalt.best/api/instances.json",
               "https://instances.cobalt.best/instances.json"):
        try:
            r = requests.get(ep, timeout=15, headers={"User-Agent": alt._UA})
            data = r.json()
            items = data if isinstance(data, list) else data.get("instances") or []
            out = []
            for i in items:
                if not isinstance(i, dict):
                    continue
                u = i.get("uri") or i.get("url") or i.get("api") or ""
                if not u and i.get("domain"):
                    u = "https://" + str(i["domain"])
                u = str(u).rstrip("/")
                if u.startswith("http"):
                    out.append(u)
            out = list(dict.fromkeys(out))[:limit]
            if out:
                rec("каталог", "список инстансов Cobalt", ep, "OK",
                    f"публичных API-узлов: {len(out)}",
                    (time.monotonic() - t0) * 1000)
                return out
        except Exception:
            continue
    rec("каталог", "список инстансов Cobalt", "instances.cobalt.best", "FAIL",
        "каталог недоступен — берём запасной список", 0)
    return COBALT_FALLBACK[:limit]


# ------------------------------------------------------- resolve-пробы

def probe_resolver(backend, base):
    t0 = time.monotonic()
    try:
        if backend == "cobalt":
            ext, url = alt.resolve_cobalt(WATCH_URL, base=base)
        elif backend == "invidious":
            ext, url = alt.resolve_invidious(VID, base)
        else:
            ext, url = alt.resolve_piped(VID, base)
    except Exception as e:  # dispatch-level не должен бросать вообще
        return backend, base, None, None, (time.monotonic() - t0) * 1000, \
            f"ИСКЛЮЧЕНИЕ: {e}"
    ms = (time.monotonic() - t0) * 1000
    detail = f"{ext}, прямая ссылка получена" if url else "(None, None) — самогашение"
    return backend, base, ext, url, ms, detail


def probe_cobalt_raw(base, api_key, label):
    """Сырой POST: увидеть настоящий HTTP-код и error.code от Cobalt."""
    t0 = time.monotonic()
    headers = {"Accept": "application/json", "Content-Type": "application/json",
               "User-Agent": alt._UA}
    if api_key:
        headers["Authorization"] = "Api-Key " + api_key
    payload = {"url": WATCH_URL, "downloadMode": "audio", "audioFormat": "mp3",
               "audioBitrate": "192", "filenameStyle": "basic"}
    try:
        r = requests.post(base + "/", json=payload, headers=headers, timeout=20)
        try:
            err = r.json().get("error")
            code = err.get("code") if isinstance(err, dict) else err
        except Exception:
            code = "-"
        rec("cobalt", label, base, "ПРОБА",
            f"HTTP {r.status_code}, error.code={code}",
            (time.monotonic() - t0) * 1000)
    except Exception as e:
        rec("cobalt", label, base, "FAIL", str(e)[:100],
            (time.monotonic() - t0) * 1000)


# ------------------------------------------------------------- e2e

def ffprobe_ok(path):
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,format_name",
             "-of", "json", path], capture_output=True, timeout=30)
        j = json.loads(p.stdout or "{}")
        dur = float((j.get("format") or {}).get("duration") or 0)
        fmt = (j.get("format") or {}).get("format_name", "?")
        return dur > 0, f"{fmt}, {dur:.1f} c"
    except Exception as e:
        return False, f"ffprobe: {e}"


def e2e_download(backend, base, label):
    """Настоящий YouTubeAPI._try_alt_download: resolve -> поток -> лимиты ->
    ffmpeg -> mp3. Плюс live-проверка отмены и отсутствия мусора."""
    api = youtube_api.YouTubeAPI()
    api.alt_backend = backend
    api.alt_base = base
    api.alt_key = ""
    tmp = tempfile.mkdtemp(prefix="alt_live_")
    base_path = os.path.join(tmp, "me_at_the_zoo")

    buf = io.StringIO()
    t0 = time.monotonic()
    with contextlib.redirect_stdout(buf):
        path = api._try_alt_download(WATCH_URL, base_path)
    ms = (time.monotonic() - t0) * 1000

    if path == CANCELLED:
        rec("e2e", label, f"{backend} {base}", "FAIL", "неожиданный CANCELLED", ms)
        return
    if path and os.path.exists(path) and os.path.getsize(path) >= 100 * 1024:
        ok, info = ffprobe_ok(path)
        size_kb = os.path.getsize(path) // 1024
        rec("e2e", label, f"{backend} {base}", "OK" if ok else "СОМНЕНИЕ",
            f"{os.path.basename(path)} {size_kb} KB; ffprobe: {info}", ms)
    else:
        detail = "вернул None — fallback на yt-dlp (корректное самогашение)"
        # отдельно снять HTTP-код прямой ссылки, если она была получена
        try:
            ext, direct = alt.resolve_audio(WATCH_URL, backend, base=base)
            if direct:
                r = requests.get(direct, stream=True, timeout=(10, 20),
                                 headers={"User-Agent": alt._UA})
                clen = r.headers.get("content-length", "?")
                r.close()
                detail = f"URL получен, но поток HTTP {r.status_code} " \
                         f"(content-length={clen}) — IP-gate YouTube"
        except Exception as e:
            detail += f"; поток: {str(e)[:60]}"
        rec("e2e", label, f"{backend} {base}", "FAIL", detail, ms)

    # отмена: cancel_check=True сразу -> CANCELLED, мусор не должен остаться
    buf2 = io.StringIO()
    t0 = time.monotonic()
    with contextlib.redirect_stdout(buf2):
        res = api._try_alt_download(WATCH_URL, base_path, cancel_check=lambda: True)
    ms = (time.monotonic() - t0) * 1000
    leftovers = os.listdir(tmp)
    leftovers = [f for f in leftovers]
    rec("e2e", "отмена (cancel_check=True)", f"{backend} {base}",
        "OK" if (res == CANCELLED and not leftovers) else "FAIL",
        f"CANCELLED={res == CANCELLED}, остатков файлов: {len(leftovers)}", ms)

    with contextlib.suppress(OSError):
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)


# ------------------------------------------------------------- движок

def engine_ytdlp_extract():
    t0 = time.monotonic()
    try:
        p = subprocess.run(["yt-dlp", "--skip-download", "-J", "--no-warnings",
                            WATCH_URL], capture_output=True, timeout=180)
        ms = (time.monotonic() - t0) * 1000
        if p.returncode == 0:
            j = json.loads(p.stdout.decode("utf-8", "replace"))
            rec("движок", "yt-dlp extract (metadata)", "yt-dlp 2026.12.12", "OK",
                f"«{j.get('title', '?')[:40]}» {j.get('duration')} c, "
                f"форматов {len(j.get('formats') or [])}", ms)
        else:
            rec("движок", "yt-dlp extract (metadata)", "yt-dlp 2026.12.12", "FAIL",
                (p.stderr or b"")[-120:].decode("utf-8", "replace"), ms)
    except Exception as e:
        rec("движок", "yt-dlp extract (metadata)", "yt-dlp 2026.12.12", "FAIL",
            str(e)[:100], (time.monotonic() - t0) * 1000)


def engine_ytdlp_full_mp3():
    tmp = tempfile.mkdtemp(prefix="ytdlp_live_")
    t0 = time.monotonic()
    try:
        p = subprocess.run(
            ["yt-dlp", "-x", "--audio-format", "mp3", "--audio-quality", "192",
             "-o", os.path.join(tmp, "%(id)s.%(ext)s"), "--no-warnings", WATCH_URL],
            capture_output=True, timeout=300)
        ms = (time.monotonic() - t0) * 1000
        files = os.listdir(tmp)
        mp3 = [f for f in files if f.endswith(".mp3")]
        if p.returncode == 0 and mp3:
            path = os.path.join(tmp, mp3[0])
            ok, info = ffprobe_ok(path)
            rec("движок", "yt-dlp полное скачивание -> mp3 192k",
                "yt-dlp 2026.12.12", "OK" if ok else "СОМНЕНИЕ",
                f"{mp3[0]} {os.path.getsize(path) // 1024} KB; ffprobe: {info}", ms)
        else:
            rec("движок", "yt-dlp полное скачивание -> mp3 192k",
                "yt-dlp 2026.12.12", "FAIL",
                (p.stderr or b"")[-140:].decode("utf-8", "replace"), ms)
    except Exception as e:
        rec("движок", "yt-dlp полное скачивание -> mp3 192k", "yt-dlp 2026.12.12",
            "FAIL", str(e)[:100], (time.monotonic() - t0) * 1000)
    finally:
        with contextlib.suppress(OSError):
            for f in os.listdir(tmp):
                os.remove(os.path.join(tmp, f))
            os.rmdir(tmp)


# ------------------------------------------------------------- main

def main():
    print(f"=== LIVE-тесты v1.4.10: цель {WATCH_URL} ===\n", flush=True)

    inv = discover_invidious()
    pip = discover_piped()
    cob = discover_cobalt()

    # официальный Cobalt: честные сырые пробы (код/ошибка) + graceful
    probe_cobalt_raw("https://api.cobalt.tools", "", "официальный, без ключа (raw)")
    probe_cobalt_raw("https://api.cobalt.tools", "bad-key-000", "официальный, фейковый ключ (raw)")

    jobs = [("cobalt", b) for b in cob] + [("invidious", b) for b in inv] \
        + [("piped", b) for b in pip]
    ok_resolves = {}
    with cf.ThreadPoolExecutor(max_workers=12) as pool:
        futs = {pool.submit(probe_resolver, b, u): (b, u) for b, u in jobs}
        for fut in cf.as_completed(futs, timeout=120):
            try:
                backend, base, ext, url, ms, detail = fut.result()
            except Exception as e:
                b, u = futs[fut]
                rec("resolve", f"resolve {b}", u, "FAIL", f"таймаут/крах: {e}", 0)
                continue
            rec("resolve", f"resolve {backend}", base,
                "OK" if url else "FAIL", detail, ms)
            if url and backend not in ok_resolves:
                ok_resolves[backend] = (base, url)

    # e2e по каждому бэкенду, у которого resolve что-то вернул (первый живой)
    print(flush=True)
    e2e_done = set()
    for backend in ("cobalt", "invidious", "piped"):
        hit = ok_resolves.get(backend)
        if hit:
            base, _url = hit
            e2e_download(backend, base, f"полный цикл через {backend} (реальный _try_alt_download)")
            e2e_done.add(backend)
        else:
            rec("e2e", f"полный цикл через {backend}", "нет живого инстанса", "SKIP",
                "resolve не вернул ссылку — e2e невозможно, fallback уже проверен офлайн", 0)

    # если ни один e2e не отработал — проверим хотя бы сеть до googlevideo
    print(flush=True)
    engine_ytdlp_extract()
    engine_ytdlp_full_mp3()

    # CSV
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "target", "status", "ms", "detail"])
        w.writeheader()
        w.writerows(RESULTS)

    ok = sum(1 for r in RESULTS if r["status"] == "OK")
    graceful = sum(1 for r in RESULTS if r["status"] in ("ПРОБА", "GRACEFUL"))
    bad = sum(1 for r in RESULTS if r["status"] in ("FAIL", "СОМНЕНИЕ"))
    skip = sum(1 for r in RESULTS if r["status"] in ("SKIP", "ПУСТО"))
    print(f"\n=== ИТОГ: OK={ok}, пробы/граceful={graceful}, fail={bad}, skip={skip}, "
          f"всего={len(RESULTS)}; CSV: {OUT_CSV} ===", flush=True)


if __name__ == "__main__":
    main()
