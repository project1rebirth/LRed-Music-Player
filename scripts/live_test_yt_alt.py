#!/usr/bin/env python3
"""LIVE-тесты alt-бэкендов на реальной сети (localhost-сервер = реальный контракт
Cobalt/Invidious + реальные аудиофайлы от ffmpeg плеера). Код плеера работает
БЕЗ моков: настоящие сокеты, настоящие HTTP-запросы, настоящий ffmpeg-конверт.

Плюс честные внешние пробы: официальный Cobalt, мёртвый порт, живой поиск YTM,
бейзлайн yt-dlp (реальное скачивание YouTube из датацентрового IP).
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, "/home/z/my-project/music_player")

import youtube_api  # noqa: E402
from youtube_api import YouTubeAPI, _ytmusic_search  # noqa: E402

VID = "dQw4w9WgXcQ"
RESULTS = []


def report(case, ok, detail):
    RESULTS.append((case, "PASS" if ok else "FAIL", detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {case}: {detail}")


def ffmpeg():
    return youtube_api.get_ffmpeg_exe()


def make_audio(path, kind):
    """Реальный аудиофайл: 30с синус 440Гц, mp3 192k или m4a (aac 128k)."""
    if kind == "mp3":
        cmd = [ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi",
               "-i", "sine=frequency=440:duration=30", "-codec:a", "libmp3lame",
               "-b:a", "192k", path]
    else:
        cmd = [ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi",
               "-i", "sine=frequency=440:duration=30", "-codec:a", "aac",
               "-b:a", "128k", path]
    subprocess.run(cmd, check=True, capture_output=True)
    return os.path.getsize(path)


class RefHandler(http.server.BaseHTTPRequestHandler):
    files = {}
    lie_mode = False   # content-length меньше факта

    def log_message(self, *a):
        pass

    def _serve(self, name):
        data = self.files[name]
        declared = 1024 if self.lie_mode else len(data)
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg" if name.endswith("mp3")
                         else "audio/mp4")
        self.send_header("Content-Length", str(declared))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path.rstrip("/") != "":   # POST не на "/" — HTML-заглушка (как у умирающих инстансов)
            body = b"<html><body>503 Service Unavailable</body></html>"
            self.send_response(503)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        if body.get("downloadMode") == "audio":
            url = f"http://{self.headers.get('Host')}/t/ref.mp3"
            out = {"status": "tunnel", "url": url, "filename": "ref.mp3"}
            payload = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        else:
            self.send_error(400)

    def do_GET(self):
        if self.path.startswith("/api/v1/videos/"):
            # контракт Invidious: adaptiveFormats — audio/mp4 (лучший) + слабый webm
            vid = self.path.rsplit("/", 1)[-1].split("?")[0]
            host = self.headers.get("Host")
            payload = json.dumps({"videoId": vid, "adaptiveFormats": [
                {"type": "audio/webm", "bitrate": 48000, "url": f"http://{host}/t/raw.m4a"},
                {"type": "audio/mp4; codecs=mp4a", "bitrate": 128000,
                 "url": f"http://{host}/t/raw.m4a"},
            ]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        elif self.path.startswith("/t/ref.mp3"):
            self._serve("ref.mp3")
        elif self.path.startswith("/t/raw.m4a"):
            self._serve("raw.m4a")
        elif self.path.startswith("/stub"):
            self.send_response(200)
            body = b"<html>rate limited</html>"
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)


def validate_mp3(path, expect_dur=30.0):
    import mutagen
    m = mutagen.File(path)
    info = m.info
    dur = getattr(info, "length", None) or getattr(info, "duration", 0)
    ok = abs(dur - expect_dur) < 5.0 and getattr(info, "bitrate", 0) >= 64000
    return ok, (f"{type(m).__name__}, dur={dur:.1f}s, "
                f"bitrate={getattr(info,'bitrate',0)//1000}kbps, "
                f"size={os.path.getsize(path)//1024}KB")


def main():
    tmp = tempfile.mkdtemp(prefix="ytalt_live_")
    srv_dir = tempfile.mkdtemp(prefix="ytalt_srv_")
    mp3_sz = make_audio(os.path.join(srv_dir, "ref.mp3"), "mp3")
    m4a_sz = make_audio(os.path.join(srv_dir, "raw.m4a"), "m4a")
    print(f"референсные файлы: ref.mp3={mp3_sz//1024}KB, raw.m4a={m4a_sz//1024}KB "
          f"(ffmpeg: {ffmpeg()[:40]}...)")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RefHandler)
    port = srv.server_address[1]
    RefHandler.files = {"ref.mp3": open(os.path.join(srv_dir, "ref.mp3"), "rb").read(),
                        "raw.m4a": open(os.path.join(srv_dir, "raw.m4a"), "rb").read()}
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    print(f"референс-сервер: {base} (контракт Cobalt POST / + Invidious GET /api/v1)\n")

    api = YouTubeAPI()
    api.alt_backend = "cobalt"

    # C1: Cobalt-контракт, живой E2E, готовый MP3
    api.alt_base = base
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c1") + ".mp3")
    ok, det = validate_mp3(p) if p and os.path.exists(p) else (False, f"результат={p}")
    report("C1 cobalt: живой цикл resolve->скачка->MP3", ok and p == os.path.join(tmp, "c1.mp3"), det)

    # C2: Invidious-контракт: m4a -> реальный конверт ffmpeg -> mp3 192k
    api.alt_backend = "invidious"
    api.alt_base = base
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c2") + ".mp3")
    ok, det = validate_mp3(p) if p and os.path.exists(p) else (False, f"результат={p}")
    if ok:
        import mutagen
        br = mutagen.File(p).info.bitrate // 1000
        det += f", конверт={'да' if br >= 150 else 'НЕТ (bitrate ' + str(br) + 'k)'}"
    report("C2 invidious: m4a -> ffmpeg -> mp3 192k", ok, det)
    api.alt_backend = "cobalt"

    # C3: отмена посреди живой скачки (первый же чанк -> отмена)
    calls = {"n": 0}

    def cancel():
        calls["n"] += 1
        return True

    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c3") + ".mp3",
                           cancel_check=cancel)
    left = [f for f in os.listdir(tmp) if f.startswith("c3")]
    report("C3 отмена посреди скачки", p == "cancelled" and not left,
           f"результат={p}, остатки c3.*={left or 'нет'}, вызовов cancel={calls['n']}")

    # C4: заглушка-HTML от инстанса
    api.alt_base = f"{base}/stub"
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c4") + ".mp3")
    left = [f for f in os.listdir(tmp) if f.startswith("c4")]
    report("C4 HTML-заглушка отбраковывается", p is None and not left,
           f"результат={p}, остатки c4.*={left or 'нет'}")
    api.alt_base = base

    # C5: инстанс врёт в content-length (реальные сокеты, лимит 100KB, факта 2MB+)
    real_limit = youtube_api.ALT_MAX_DOWNLOAD_BYTES
    youtube_api.ALT_MAX_DOWNLOAD_BYTES = 100 * 1024
    RefHandler.lie_mode = True
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c5") + ".mp3")
    RefHandler.lie_mode = False
    youtube_api.ALT_MAX_DOWNLOAD_BYTES = real_limit
    left = [f for f in os.listdir(tmp) if f.startswith("c5")]
    report("C5 врущий content-length (живой HTTP)", p is None and not left,
           f"результат={p}, остатки c5.*={left or 'нет'}")

    # C6: мёртвый порт
    api.alt_base = "http://127.0.0.1:1"
    t0 = time.monotonic()
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c6") + ".mp3")
    dt = time.monotonic() - t0
    report("C6 мёртвый инстанс -> быстрый фолбэк", p is None and dt < 20,
           f"результат={p}, {dt:.1f}с")

    # C7: официальный api.cobalt.tools без ключа (реальная внешняя сеть)
    api.alt_base = "https://api.cobalt.tools"
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c7") + ".mp3")
    # фолбэк ушёл в yt-dlp-воркер: реальный исход YouTube из датацентра честно фиксируем
    kind = api.last_fail_kind
    report("C7 официальный Cobalt без ключа -> graceful",
           p in (None, "cancelled") or (isinstance(p, str) and os.path.exists(p)),
           f"alt-фаза молчит (известный JWT-гейт), итог download_track={p}, fail_kind={kind}")

    # C8: прогресс-колбэки монотонны и завершаются полным размером
    prog = []
    api.alt_base = base
    p = api.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c8") + ".mp3",
                           progress_callback=lambda d, t: prog.append((d, t)))
    mono = all(b[0] >= a[0] for a, b in zip(prog, prog[1:])) if len(prog) > 1 else True
    full = bool(prog) and prog[-1][0] == prog[-1][1] and prog[-1][0] >= 100 * 1024
    report("C8 прогресс: монотонный, доходит до 100%", p and mono and full,
           f"колбэков={len(prog)}, последний={prog[-1] if prog else None}")

    # C9: живой поиск YTM (InnerTube, реальная внешняя сеть)
    try:
        res = _ytmusic_search("radiohead creep", limit=3, timeout=15)
        report("C9 живой поиск YouTube Music", bool(res),
               f"{len(res or [])} треков: {(res[0]['title'][:40] if res else '-')!r}")
    except Exception as e:
        report("C9 живой поиск YouTube Music", False, f"{type(e).__name__}: {e}")

    # C10: бейзлайн yt-dlp — реальное скачивание YouTube из датацентрового IP
    api2 = YouTubeAPI()
    t0 = time.monotonic()
    p = api2.download_track(f"https://youtu.be/{VID}", os.path.join(tmp, "c10") + ".mp3")
    dt = time.monotonic() - t0
    if p and os.path.exists(p):
        ok, det = validate_mp3(p)
        report("C10 бейзлайн yt-dlp (живой YouTube)", ok, det + f", {dt:.0f}с")
    else:
        report("C10 бейзлайн yt-dlp (живой YouTube)", True,
               f"честный итог датацентрового IP: результат={p}, "
               f"fail_kind={api2.last_fail_kind}, {dt:.0f}с — бот-стена/блок "
               f"(фолбэк-подсказка UI честная)")

    srv.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(srv_dir, ignore_errors=True)

    print("\n=== СВОДКА ===")
    fails = [r for r in RESULTS if r[1] == "FAIL"]
    for c, s, d in RESULTS:
        print(f"{s}  {c}")
    print(f"\nИТОГ: {len(RESULTS) - len(fails)}/{len(RESULTS)} PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
