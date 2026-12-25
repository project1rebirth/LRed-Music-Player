#!/usr/bin/env python3
"""LIVE-тесты v1.4.10, раунд 3 — реальный поток байтов через _try_alt_download.

Публичные YouTube-инстансы из песочницы недоступны (бот-стена/ключи) — это
зафиксировано в раундах 1-2. Здесь проверяется САМ КОНВЕЙЕР на реальных
байтах и реальной сети: настоящий requests-streaming, проверка content-length
и фактических байтов, порог 100 KB, ffmpeg-конверт m4a -> mp3 192k, отмена,
HTTP-ошибки, и реальный удалённый сервер (SoundHelix) вместо localhost.

Резолвер подменяется точечно (yt_alt_api.resolve_audio -> реальная ссылка),
всё остальное — боевой код youtube_api._try_alt_download без правок.
"""

import contextlib
import csv
import functools
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, "/home/z/my-project/music_player")

import yt_alt_api as alt  # noqa: E402
import youtube_api  # noqa: E402
from utils import CANCELLED  # noqa: E402

OUT_CSV = "/home/z/my-project/download/live_tests_v1.4.10_part3.csv"
SOUNDHELIX = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"

RESULTS = []


def rec(group, name, target, status, detail, ms):
    RESULTS.append({"group": group, "name": name, "target": target or "-",
                    "status": status, "ms": int(ms), "detail": detail})
    print(f"[{status:^8}] {name} @ {target or '-'}: {detail} ({int(ms)} ms)", flush=True)


def ffprobe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration,format_name,bit_rate", "-of", "json", path],
                       capture_output=True, timeout=30)
    j = json.loads(p.stdout or "{}")
    return j.get("format") or {}


def make_m4a(path, seconds):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
                    "-c:a", "aac", "-b:a", "128k", path], check=True, timeout=120)


class Server:
    """Локальный HTTP-сервер с реальным потоковым отдающим стеком."""

    def __init__(self, directory):
        handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                    directory=directory)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}/{path}"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def run_case(label, direct_url, ext, cancel=None, base_dir=None):
    api = youtube_api.YouTubeAPI()
    api.alt_backend = "invidious"   # неважно какой: resolve_audio подменён ниже
    api.alt_base = ""
    api.alt_key = ""

    orig = alt.resolve_audio
    alt.resolve_audio = lambda *a, **kw: (ext, direct_url)
    tmp = base_dir or tempfile.mkdtemp(prefix="alt_live3_")
    base_path = os.path.join(tmp, "track")
    buf = io.StringIO()
    t0 = time.monotonic()
    try:
        with contextlib.redirect_stdout(buf):
            res = api._try_alt_download("https://youtu.be/jNQXAC9IVRw", base_path,
                                        cancel_check=cancel)
    finally:
        alt.resolve_audio = orig
    ms = (time.monotonic() - t0) * 1000
    files = sorted(os.listdir(tmp))
    return res, ms, files, tmp, buf


def main():
    print("=== LIVE раунд 3: реальный конвейер байтов ===\n", flush=True)

    tmp = tempfile.mkdtemp(prefix="alt_live3_srv_")
    m4a = os.path.join(tmp, "sample.m4a")
    stub = os.path.join(tmp, "stub.m4a")
    make_m4a(m4a, 180)
    make_m4a(stub, 3)
    size_mb = os.path.getsize(m4a) / 1024 / 1024
    srv = Server(tmp)
    print(f"локальный сервер: {srv.url('sample.m4a')} ({size_mb:.1f} MB, 180 c)\n",
          flush=True)

    try:
        # 1. Полный успех: m4a 3 мин -> mp3 192k, проверка ffprobe
        res, ms, files, d, _ = run_case("m4a 180 c -> mp3 192k", srv.url("sample.m4a"),
                                        ".m4a")
        mp3 = os.path.join(d, "track.mp3")
        if res == mp3 and os.path.exists(mp3):
            f = ffprobe(mp3)
            rec("конвейер", "полный цикл: m4a -> ffmpeg -> mp3", "localhost",
                "OK" if float(f.get("duration", 0)) > 170 else "СОМНЕНИЕ",
                f"track.mp3 {os.path.getsize(mp3) // 1024} KB, "
                f"{f.get('format_name')}, {float(f.get('duration', 0)):.1f} c, "
                f"{int(f.get('bit_rate', 0)) // 1000} kbps", ms)
        else:
            rec("конвейер", "полный цикл: m4a -> ffmpeg -> mp3", "localhost", "FAIL",
                f"вернул {res!r}, файлы: {files}", ms)

        # 2. MP3 без конверта (ext=.mp3) — файл уходит как есть
        res, ms, files, d, _ = run_case("mp3 без конверта", srv.url("sample.m4a"),
                                        ".mp3")
        raw = os.path.join(d, "track.mp3")
        rec("конвейер", "mp3-источник без конвертации", "localhost",
            "OK" if (res == raw and os.path.exists(raw)
                     and not os.path.exists(os.path.join(d, "track.m4a"))) else "FAIL",
            f"файл сохранён как есть, {os.path.getsize(raw) // 1024} KB, "
            f"лишних файлов: {len([x for x in files if x != 'track.mp3'])}", ms)

        # 3. Заглушка < 100 KB -> None + мусор вычищен
        res, ms, files, d, _ = run_case("заглушка 45 KB", srv.url("stub.m4a"), ".m4a")
        rec("конвейер", "заглушка < 100 KB отклонена", "localhost",
            "OK" if (res is None and not files) else "FAIL",
            f"результат None={res is None}, остатков файлов: {len(files)}", ms)

        # 4. Отмена на реальной скачке -> CANCELLED + чистка
        res, ms, files, d, _ = run_case("отмена", srv.url("sample.m4a"), ".m4a",
                                        cancel=lambda: True)
        rec("конвейер", "отмена (cancel_check=True) на живом потоке", "localhost",
            "OK" if (res == CANCELLED and not files) else "FAIL",
            f"CANCELLED={res == CANCELLED}, остатков: {len(files)}", ms)

        # 5. HTTP 404 -> graceful None + чистка
        res, ms, files, d, _ = run_case("HTTP 404", srv.url("missing.mp3"), ".mp3")
        rec("конвейер", "HTTP 404 при скачке", "localhost",
            "OK" if (res is None and not files) else "FAIL",
            f"результат None={res is None}, остатков: {len(files)}", ms)
    finally:
        srv.stop()

    # 6. Реальный удалённый сервер (не localhost): ~9 MB mp3 по HTTPS
    res, ms, files, d, _ = run_case("удалённый сервер SoundHelix", SOUNDHELIX, ".mp3")
    target = os.path.join(d, "track.mp3")
    if res == target and os.path.exists(target):
        f = ffprobe(target)
        rec("конвейер", "реальная сеть: ~9 MB по HTTPS (requests streaming)",
            "soundhelix.com",
            "OK" if os.path.getsize(target) > 1024 * 1024 else "СОМНЕНИЕ",
            f"{os.path.getsize(target) / 1024 / 1024:.1f} MB, {f.get('format_name')}, "
            f"{float(f.get('duration', 0)):.0f} c", ms)
    else:
        rec("конвейер", "реальная сеть: ~9 MB по HTTPS (requests streaming)",
            "soundhelix.com", "FAIL", f"вернул {res!r}", ms)
    with contextlib.suppress(OSError):
        for f_ in os.listdir(d):
            os.remove(os.path.join(d, f_))
        os.rmdir(d)

    with contextlib.suppress(OSError):
        for f_ in (m4a, stub):
            os.remove(f_)
        os.rmdir(tmp)

    # 7. Повтор офлайн-набора на текущем HEAD
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, "scripts/test_yt_alt.py"],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       cwd="/home/z/my-project", timeout=300)
    ms = (time.monotonic() - t0) * 1000
    tail = (p.stdout or b"").decode("utf-8", "replace").strip().splitlines()
    summary = next((l for l in tail if l.startswith("Ran ")), "?")
    okline = tail[-1] if tail else "?"
    rec("офлайн", "повтор scripts/test_yt_alt.py на HEAD 5c0fb51", "31 тест",
        "OK" if (p.returncode == 0 and "OK" in okline) else "FAIL",
        f"{summary}, {okline}", ms)

    # CSV часть 3
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "target", "status", "ms", "detail"])
        w.writeheader()
        w.writerows(RESULTS)

    # объединённый CSV всех трёх раундов
    all_csv = "/home/z/my-project/download/live_tests_v1.4.10_all.csv"
    rows = []
    for rnd, path in (("1", "/home/z/my-project/download/live_tests_v1.4.10.csv"),
                      ("2", "/home/z/my-project/download/live_tests_v1.4.10_part2.csv")):
        try:
            with open(path, encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    r["round"] = rnd
                    rows.append(r)
        except FileNotFoundError:
            pass
    for r in RESULTS:
        rows.append({"group": r["group"], "name": r["name"], "target": r["target"],
                     "status": r["status"], "ms": r["ms"], "detail": r["detail"],
                     "round": "3"})
    with open(all_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["round", "group", "name", "target",
                                          "status", "ms", "detail"])
        w.writeheader()
        w.writerows(rows)

    ok = sum(1 for r in RESULTS if r["status"] == "OK")
    bad = sum(1 for r in RESULTS if r["status"] in ("FAIL", "СОМНЕНИЕ"))
    print(f"\n=== РАУНД 3: OK={ok}, fail={bad}, всего={len(RESULTS)}; "
          f"CSV: {OUT_CSV}; объединённый: {all_csv} ===", flush=True)


if __name__ == "__main__":
    main()
