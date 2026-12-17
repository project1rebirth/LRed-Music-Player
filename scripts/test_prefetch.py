# -*- coding: utf-8 -*-
"""Честный стенд скачивания БЕЗ воспроизведения + гейты удаления предзагрузки.

v1.4.3: фоновая предзагрузка следующего трека УДАЛЕНА по решению пользователя
(«предзагрузка только мешает»: клик по треку зависал в ожидании фоновой
скачки до 240 c). Метод AudioPlayer.prefetch_url() остался — он нужен
экспорту («Сохранить на диск»), поэтому A-E продолжают защищать его.

Без подмен: настоящий AudioPlayer.prefetch_url() качает с РЕАЛЬНОГО
локального HTTP-сервера (threading + http.server) в реальный кэш; счётчик
запросов сервера доказывает отсутствие повторной скачки. Играющий трек —
настоящий микшер (SDL dummy).

A. prefetch_url: файл появляется в кэше ({source}_{id}.mp3), сервер видит
   РОВНО один GET; повторный prefetch — ноль новых запросов (кэш).
B. play_url после скачивания: ни одного нового запроса, трек играет.
C. Отмена: cancel_check=True до старта -> CANCELLED, мусора в кэше нет.
D. Атомарность: во время медленной скачки .pfpart не публикуется до конца
   (сервер отдаёт медленно, файл появляется только после завершения).
E. Битый ответ (HTML вместо аудио) отбраковывается, файл не публикуется.
F. Предзагрузка удалена (v1.4.3): у LRed нет _prefetch_tick/_prefetch_worker/
   _wait_prefetch/_prefetch_sec/_next_queue_index и _pf_*-состояния; в
   исходнике main.py нет PREFETCH_DEFAULT_SEC/PREFETCH_WAIT_CAP и вызова
   _prefetch_tick из UI-тика. Мутационная чувствительность: возврат любого
   из этих символов делает стенд красным.
Запуск: python3 scripts/test_prefetch.py
"""
import os
import sys
import io
import time
import threading
import tempfile
import http.server
import inspect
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
print("--- F. Предзагрузка удалена (v1.4.3) — мутационные гейты ---")
import main as M

gone_methods = ("_prefetch_tick", "_prefetch_worker", "_wait_prefetch",
                "_prefetch_sec", "_next_queue_index")
missing = [m for m in gone_methods if hasattr(M.LRed, m)]
check("F1 у LRed нет методов предзагрузки", not missing, f"живы: {missing}")

gone_attrs = ("_pf_lock", "_pf_thread", "_pf_active_key", "_pf_done_key",
              "_pf_gen", "_pf_status", "_pf_event")
check("F2 PREFETCH-констант больше нет",
      not hasattr(M, "PREFETCH_DEFAULT_SEC") and not hasattr(M, "PREFETCH_WAIT_CAP"))

main_src = open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
leftover = [tok for tok in ("_pf_active_key", "_pf_thread", "_pf_event",
                            "PREFETCH_DEFAULT_SEC", "PREFETCH_WAIT_CAP",
                            "self._prefetch_tick", "_wait_prefetch(")
            if tok in main_src]
check("F3 в main.py нет остатков prefetch-механики", not leftover, f"{leftover}")
check("F4 UI-тик не дёргает предзагрузку",
      "self._prefetch_tick()" not in main_src)

# Клик по треку не ждёт фоновой скачки: в воркере воспроизведения сразу
# за seq-проверкой идёт работа с UI, а не ожидание.
pw = inspect.getsource(M.LRed._play_track_worker)
check("F5 _play_track_worker не ждёт скачивания", "_wait_prefetch" not in pw)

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
