# -*- coding: utf-8 -*-
"""Честный стенд v1.4.0 «Умный предзагрузчик следующего трека».

Без подмен: настоящий AudioPlayer.prefetch_url() качает с РЕАЛЬНОГО
локального HTTP-сервера (threading + http.server) в реальный кэш; счётчик
запросов сервера доказывает отсутствие повторной скачки. Играющий трек —
настоящий микшер (SDL dummy).

A. prefetch_url: файл появляется в кэше ({source}_{id}.mp3), сервер видит
   РОВНО один GET; повторный prefetch — ноль новых запросов (кэш).
B. play_url после предзагрузки: ни одного нового запроса, трек играет.
C. Отмена: cancel_check=True до старта -> CANCELLED, мусора в кэше нет.
D. Атомарность: во время медленной скачки .pfpart не публикуется до конца
   (сервер отдаёт медленно, файл появляется только после завершения).
E. Битый ответ (HTML вместо аудио) отбраковывается, файл не публикуется.
F. Логика выбора следующего: LRed._next_queue_index на реальном методе
   (линейный +1, loop -> 0, repeat_one/shuffle/конец списка -> None).
G. Порог тика: prefetch_due-логика _prefetch_tick проверяется на честной
   арифметике remaining <= prefetch_sec (stub-плеер с реальными полями).
Запуск: python3 scripts/test_prefetch.py
"""
import os
import sys
import io
import time
import threading
import tempfile
import http.server
import socketserver

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


from imageio_ffmpeg import get_ffmpeg_exe
import audio_player as AP
from utils import CANCELLED

FF = get_ffmpeg_exe()
TMP = tempfile.mkdtemp(prefix="pf_test_")

# ---- тестовый mp3 (~300 KB, больше MIN_SIZE) ----
tone_path = os.path.join(TMP, "tone.mp3")
subprocess = None
import subprocess as _sp
_sp.run([FF, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=14",
         "-ar", "44100", "-ac", "2", "-b:a", "160k", tone_path],
        stdout=_sp.PIPE, stderr=_sp.PIPE, timeout=60, check=True)
with open(tone_path, "rb") as f:
    TONE_BYTES = f.read()
check("A0 тестовый mp3 готов", len(TONE_BYTES) > 150 * 1024, f"{len(TONE_BYTES)} B")

# ---- локальный HTTP-сервер со счётчиком запросов ----
HITS = {"n": 0}
HIT_LOCK = threading.Lock()
SLOW = {"sec": 0.0}   # задержка отдачи (для атомарности)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with HIT_LOCK:
            HITS["n"] += 1
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(TONE_BYTES)))
        self.end_headers()
        # отдаём частями с задержкой МЕЖДУ ЧАНКАМИ — реальный медленный стрим:
        # часть файла уже на диске, а финальная публикация ещё не случилась
        chunk = 32 * 1024
        for i in range(0, len(TONE_BYTES), chunk):
            if SLOW["sec"]:
                time.sleep(SLOW["sec"])
            self.wfile.write(TONE_BYTES[i:i + chunk])

    def log_message(self, *a):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


srv = Server(("127.0.0.1", 0), Handler)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/track.mp3"

player = AP.AudioPlayer()
player.cache_dir = os.path.join(TMP, "cache")
os.makedirs(player.cache_dir, exist_ok=True)

# ============================================================
print("--- A. prefetch_url качает в кэш один раз ---")
track = {"source": "soundcloud", "id": "pf1", "title": "Prefetch One"}
p1 = player.prefetch_url(URL, track)
want = os.path.join(player.cache_dir, "soundcloud_pf1.mp3")
check("A1 путь в кэше по контракту {source}_{id}.mp3", p1 == want and os.path.exists(want), str(p1))
check("A2 сервер видел ровно 1 GET", HITS["n"] == 1, f"{HITS['n']}")
check("A3 файл валиден (не мусор)", os.path.getsize(want) == len(TONE_BYTES))

p2 = player.prefetch_url(URL, track)
check("A4 повторный prefetch — из кэша, 0 новых запросов",
      p2 == want and HITS["n"] == 1, f"hits={HITS['n']}")

# ============================================================
print("--- B. play_url после предзагрузки — мгновенно, без повторной скачки ---")
res = player.play_url(URL, track)
check("B1 play_url играет предзагруженный трек", res is True and player.is_playing)
check("B2 ни одного нового запроса при воспроизведении", HITS["n"] == 1, f"hits={HITS['n']}")
player.stop()

# ============================================================
print("--- C. Отмена предзагрузки ---")
track3 = {"source": "soundcloud", "id": "pf3"}
res3 = player.prefetch_url(URL, track3, cancel_check=lambda: True)
check("C1 cancel_check -> CANCELLED", res3 == CANCELLED, repr(res3))
check("C2 в кэше нет файла отменённого трека",
      not os.path.exists(os.path.join(player.cache_dir, "soundcloud_pf3.mp3")))

# ============================================================
print("--- D. Атомарность: .pfpart не виден как готовый файл ---")
track4 = {"source": "soundcloud", "id": "pf4"}
SLOW["sec"] = 0.12  # ~1.1 с на тело: тело идёт, финала ещё нет
box = {}
t = threading.Thread(target=lambda: box.setdefault("res", player.prefetch_url(URL, track4)))
t.start()
time.sleep(0.7)  # заголовки пришли, тело качается
final = os.path.join(player.cache_dir, "soundcloud_pf4.mp3")
part = final + ".pfpart"
check("D1 во время скачки финального файла ещё нет", not os.path.exists(final))
check("D2 идёт запись в .pfpart (частичный файл)",
      os.path.exists(part) and os.path.getsize(part) < len(TONE_BYTES),
      f"{os.path.getsize(part) if os.path.exists(part) else 'нет'} B")
t.join(timeout=30)
SLOW["sec"] = 0.0
check("D3 после завершения файл опубликован целиком",
      box.get("res") == final and os.path.getsize(final) == len(TONE_BYTES))

# ============================================================
print("--- E. HTML вместо аудио отбраковывается ---")
HTML = b"<html><body>rate limited</body></html>" * 10


class HTMLHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(HTML)))
        self.end_headers()
        self.wfile.write(HTML)

    def log_message(self, *a):
        pass


srv2 = Server(("127.0.0.1", 0), HTMLHandler)
PORT2 = srv2.server_address[1]
threading.Thread(target=srv2.serve_forever, daemon=True).start()
track5 = {"source": "audius", "id": "pf5"}
res5 = player.prefetch_url(f"http://127.0.0.1:{PORT2}/x.mp3", track5)
check("E1 HTML-ответ не публикуется в кэш", res5 is False,
      repr(res5))
check("E2 мусорного файла нет",
      not os.path.exists(os.path.join(player.cache_dir, "audius_pf5.mp3")))

# ============================================================
print("--- F. _next_queue_index на реальном методе LRed ---")
import main as M


class Stub:
    pass


def make_stub(results, idx, loop=True, repeat_one=False, shuffle=False):
    s = Stub()
    s.current_results = results
    s.current_track_idx = idx
    s.loop_enabled = loop
    s.repeat_one = repeat_one
    s.shuffle_mode = shuffle
    return s


tracks = [{"source": "soundcloud", "id": str(i)} for i in range(3)]
check("F1 линейный следующий = idx+1", M.LRed._next_queue_index(make_stub(tracks, 0)) == 1)
check("F2 последний при loop -> 0", M.LRed._next_queue_index(make_stub(tracks, 2, loop=True)) == 0)
check("F3 последний без loop -> None", M.LRed._next_queue_index(make_stub(tracks, 2, loop=False)) is None)
check("F4 repeat_one -> None (трек повторяется сам)",
      M.LRed._next_queue_index(make_stub(tracks, 0, repeat_one=True)) is None)
check("F5 shuffle -> None (выбор в момент перехода, честно не предугадываем)",
      M.LRed._next_queue_index(make_stub(tracks, 0, shuffle=True)) is None)
check("F6 пустая очередь -> None", M.LRed._next_queue_index(make_stub([], -1)) is None)

# ============================================================
print("--- G. Порог тика предзагрузки (реальная арифметика) ---")
# _prefetch_tick решает по remaining = dur - pos; проверяем на stub-плеере,
# что при remaining внутри порога тик реально стартует поток скачки.
import urllib.request


class FakePlayer:
    def __init__(self, pos=85.0):
        self.is_playing = True
        self.is_paused = False
        self.duration = 100.0
        self.pos = pos

    def get_position(self):
        return self.pos


class AppStub:
    # stub — обычный класс, а не наследник LRed: честные методы подставляем
    # как функции класса (в живом плеере они приходят по MRO сами).
    # Состояние — ТОЛЬКО в инстансе: несколько сценариев не должны делить его.
    _prefetch_sec = M.LRed._prefetch_sec
    _next_queue_index = M.LRed._next_queue_index

    def __init__(self, prefetch_sec=18, pos=85.0):
        self.player = FakePlayer(pos=pos)
        self.config = {"queue": {"prefetch_sec": prefetch_sec}}
        self.current_results = [
            {"source": "soundcloud", "id": "cur", "title": "cur"},
            {"source": "soundcloud", "id": "nxt", "title": "nxt"},
        ]
        self.current_track_idx = 0
        self.repeat_one = False
        self.shuffle_mode = False
        self._pf_lock = threading.Lock()
        self._pf_active_key = None
        self._pf_done_key = None
        self._pf_status = None
        self._pf_event = threading.Event()
        self._pf_gen = 0
        self._pf_thread = None
        self.spawned = []

    def _track_key(self, tr):
        return (tr.get("source"), str(tr.get("id")))

    def _current_playing_track(self):
        return self.current_results[self.current_track_idx]

    def _prefetch_worker(self, track, gen):
        self.spawned.append(track.get("id"))

    def _prefetch_tick(self):
        # тот же код, что у LRed: подменяем только создание потока
        M.LRed._prefetch_tick(self)


app = AppStub()
app._prefetch_tick()   # remaining = 15 <= 18 -> должен стартовать поток
# поток стартовал асинхронно — ждём честно, пока воркер отметится
deadline = time.time() + 2.0
while time.time() < deadline and not app.spawned:
    time.sleep(0.05)
check("G1 remaining 15s при пороге 18s -> предзагрузка стартует",
      app.spawned == ["nxt"] and app._pf_active_key == ("soundcloud", "nxt"),
      f"{app.spawned}")
app._prefetch_tick()   # уже активна — второй раз не стартует
check("G2 повторный тик не плодит вторую скачку", app.spawned == ["nxt"])

app2 = AppStub(pos=50.0)  # remaining = 50 > 18
app2._prefetch_tick()
check("G3 далеко до конца -> тик молчит", app2.spawned == [] and app2._pf_active_key is None)

app3 = AppStub(prefetch_sec=0)  # выключено настройкой
app3._prefetch_tick()
check("G4 prefetch_sec=0 -> фича выключена", app3.spawned == [])

try:
    player.cleanup()
except Exception:
    pass
srv.shutdown()
srv2.shutdown()

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
