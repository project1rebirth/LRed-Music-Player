"""Оффлайн-проверка фиксa хрупкости v1.4.10 (runtime yt-dlp):
ytdlp_runtime (маркер, sha256-скачивание, битый бинарник), CLI-адаптер
воркера (поиск/скачивание через стаб-бинарник), фолбэк на встроенный
модуль, протокол @@CHILD@/@@PROG@/@@RESULT@ и добивание потомка."""
import os
import sys
import json
import time
import hashlib
import tempfile
import threading
import http.server
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "music_player"))
os.chdir(os.path.join(ROOT, "music_player"))

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


# ============================================================
# 1. Версии: парсинг и сравнение
# ============================================================
import ytdlp_runtime as rt

rt.MIN_BINARY_BYTES = 100_000  # стаб-файл меньше реального бинарника (см. тесты 3-6)

check("ver: '2026.12.12'", rt.version_tuple("2026.12.12") == (2026, 12, 12),
      str(rt.version_tuple("2026.12.12")))
check("ver: мусор -> ()", rt.version_tuple("dev") == ())
check("ver: '2099.01.02'", rt.version_tuple("2099.01.02") == (2099, 1, 2))
check("newer: строго новее", rt.is_newer("2099.01.01", "2026.12.12"))
check("newer: равные -> False", not rt.is_newer("2026.12.12", "2026.12.12"))
check("newer: мусор -> False", not rt.is_newer("", "2026.12.12"))

# ============================================================
# 2. runtime_dir: env-override + маркер
# ============================================================
TMP = tempfile.mkdtemp(prefix="mp_ytrt_")
os.environ["MP_YTDLP_RUNTIME_DIR"] = TMP
check("dir: env-override", rt.runtime_dir() == TMP)
check("name: имя бинарника", rt.binary_name().startswith("yt-dlp"),
      rt.binary_name())

m = {"version": "2099.01.02", "sha256": "ab" * 32}
rt._write_marker(m)
check("marker: roundtrip", (rt.read_marker() or {}).get("version") == "2099.01.02")
check("installed_version", rt.installed_version() == "2099.01.02")
rt.remove_runtime()
check("marker: снос удаляет", rt.read_marker() is None and not os.path.isfile(rt.binary_path()))

# ============================================================
# 3. Скачивание: локальный HTTP-сервер + sha256 + прогресс + отмена
# ============================================================
PAYLOAD = os.urandom(700 * 1024)  # 700 KB
PAYLOAD_SHA = hashlib.sha256(PAYLOAD).hexdigest()


class _H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(PAYLOAD)))
        self.end_headers()
        self.wfile.write(PAYLOAD)

    def log_message(self, *a):
        pass


_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
PORT = _srv.server_address[1]
threading.Thread(target=_srv.serve_forever, daemon=True).start()

_rel = {"version": "2099.01.02", "url": f"http://127.0.0.1:{PORT}/yt-dlp_fake",
        "name": rt.binary_name(), "digest": "sha256:" + PAYLOAD_SHA, "size": len(PAYLOAD)}
rt.latest_release = lambda: dict(_rel)

prog = []


def _prog(done, total):
    prog.append((done, total))


info = rt.download(progress_cb=_prog)
check("dl: файл на диске", os.path.isfile(rt.binary_path()))
check("dl: размер совпал", os.path.getsize(rt.binary_path()) == len(PAYLOAD))
check("dl: маркер с версией", info.get("version") == "2099.01.02")
check("dl: маркер с sha256", info.get("sha256") == PAYLOAD_SHA)
check("dl: .part убран", not os.path.exists(rt.binary_path() + ".part"))
check("dl: прогресс до последнего байта", prog and prog[-1][0] == len(PAYLOAD),
      str(prog[-1] if prog else None))

# битый digest -> ошибка + чистка
rt.remove_runtime()
_rel_bad = dict(_rel, digest="sha256:" + "0" * 64)
rt.latest_release = lambda: dict(_rel_bad)
try:
    rt.download()
    bad_digest = False
except rt.YtdlpRuntimeError as e:
    bad_digest = "sha256" in str(e)
check("dl: битый sha256 отлавлен", bool(bad_digest))
check("dl: .part после ошибки убран", not os.path.exists(rt.binary_path() + ".part"))

# отмена -> ошибка + чистка
try:
    rt.download(cancel_check=lambda: True)
    cancelled_ok = False
except rt.YtdlpRuntimeError as e:
    cancelled_ok = "отменено" in str(e)
check("dl: отмена отлавлена", cancelled_ok)

# ============================================================
# 4. ensure_usable: битый бинарник сносится
# ============================================================
with open(rt.binary_path(), "wb") as f:
    f.write(b"GARBAGE-NOT-A-BINARY")
rt._write_marker(m)
check("usable: битый -> ''", rt.ensure_usable() == "")
check("usable: битый удалён", not os.path.isfile(rt.binary_path()) and rt.read_marker() is None)

# ============================================================
# 5. Воркер: CLI-маршрутизация через стаб-бинарник
# ============================================================
import yt_worker

STUB = f"""#!/usr/bin/env python3
import sys, json, os
args = sys.argv[1:]
if "--version" in args:
    print("2099.01.01"); sys.exit(0)
def argval(flag):
    try:
        return args[args.index(flag) + 1]
    except (ValueError, IndexError):
        return None
if "--output" in args:
    out = argval("--output")
    mp3 = out.replace("%(ext)s", "mp3")
    with open(mp3, "wb") as f:
        f.write(b"A" * 200 * 1024)
    info = {{"requested_downloads": [{{"filepath": mp3}}],
             "chapters": [{{"start_time": 0.0, "end_time": 1.0, "title": "Intro"}}],
             "description": "тест-описание"}}
    print("@@PROG@102400|204800|NA")
    print(json.dumps(info, ensure_ascii=False))
    sys.exit(0)
entries = [
    {{"id": "aaaaaaaaaaa", "title": "Song One", "uploader": "Artist",
      "channel_id": "UCartist", "duration": 200,
      "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa", "thumbnails": []}},
    {{"id": "UCbadchanel", "title": "Channel row", "uploader": "x",
      "channel_id": "UCbadchanel", "duration": 0, "thumbnails": []}},
    {{"id": "bbbbbbbbbbb", "title": "Song Two", "uploader": "Artist",
      "channel_id": "UCartist", "duration": 180, "thumbnails": []}},
]
for e in entries:
    print(json.dumps(e, ensure_ascii=True))
sys.exit(0)
"""

# валидный стаб: маркер НОВЕЕ встроенного -> воркер идёт в CLI
with open(rt.binary_path(), "w", encoding="utf-8") as f:
    f.write(STUB)
os.chmod(rt.binary_path(), 0o755)
rt._write_marker({"version": "2099.01.01"})
yt_worker._RUNTIME_CACHE["checked"] = False
yt_worker._RUNTIME_CACHE["bin"] = None

res = yt_worker.run_params({"cmd": "search", "query": "test", "limit": 5})
check("cli search: маршрут CLI", res.get("engine") == "runtime-cli", str(res)[:120])
check("cli search: 2 трека (UC отфильтрован)", len(res.get("tracks", [])) == 2,
      str(len(res.get("tracks", []))))
check("cli search: версия из маркера", res.get("ytdlp_version") == "2099.01.01",
      str(res.get("ytdlp_version")))

base_path = os.path.join(TMP, "track")
prog_calls = []
res = yt_worker.run_params(
    {"cmd": "download", "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa",
     "base_path": base_path,
     "opts": {"outtmpl": base_path + ".%(ext)s", "quiet": True, "noplaylist": True,
              "postprocessors": [{"key": "FFmpegExtractAudio",
                                  "preferredcodec": "mp3", "preferredquality": "192"}]}},
    emit=lambda d, t=0: prog_calls.append((d, t)))
check("cli download: ok", res.get("status") == "ok", str(res)[:160])
check("cli download: файл 200KB", os.path.isfile(base_path + ".mp3")
      and os.path.getsize(base_path + ".mp3") == 200 * 1024)
check("cli download: главы из JSON", (res.get("chapters") or [{}])[0].get("title") == "Intro")
check("cli download: описание из JSON", res.get("description") == "тест-описание")
check("cli download: прогресс @@PROG@ прошёл", prog_calls and prog_calls[0] == (102400, 204800),
      str(prog_calls[:2]))

res = yt_worker.run_params({"cmd": "version"})
check("cli version: версия стаба", res.get("version") == "2099.01.01", str(res))

# ============================================================
# 6. Воркер: битый бинарник -> чистка + фолбэк на встроенный модуль
# ============================================================
with open(rt.binary_path(), "w", encoding="utf-8") as f:
    f.write("#!/bin/sh\nexit 3\n")
os.chmod(rt.binary_path(), 0o755)
yt_worker._RUNTIME_CACHE["checked"] = False
yt_worker._RUNTIME_CACHE["bin"] = None
yt_worker._CLI_VER.clear()

res = yt_worker.run_params({"cmd": "version"})
import yt_dlp as _real_ytdlp
check("fallback: битый -> встроенная версия", res.get("version") == _real_ytdlp.version.__version__,
      str(res))
check("fallback: битый снесён", not os.path.isfile(rt.binary_path()))

# ============================================================
# 7. Воркер: нет маркера -> встроенный модуль (python-путь)
# ============================================================
rt.remove_runtime()
yt_worker._RUNTIME_CACHE["checked"] = False
yt_worker._RUNTIME_CACHE["bin"] = None
res = yt_worker.run_params({"cmd": "version"})
check("no-marker: python-путь", res.get("status") == "ok"
      and res.get("version") == _real_ytdlp.version.__version__, str(res)[:120])

# ============================================================
# 8. Протокол воркера: @@RESULT@ / @@PROG@ / @@CHILD@
# ============================================================
from youtube_api import _handle_worker_line, _kill_pid, YouTubeAPI, OUTDATED_HINTS

box = {"result": None, "child": None}
done = _handle_worker_line('  @@RESULT@{"status":"ok","a":1}  ', box)
check("line: RESULT парсится", done and box["result"] == {"status": "ok", "a": 1})

box = {"result": None, "child": None}
seen = []
_handle_worker_line("@@PROG@1024|4096", box, lambda d, t: seen.append((d, t)))
check("line: PROG вызывает колбэк", seen == [(1024, 4096)], str(seen))

box = {"result": None, "child": None}
_handle_worker_line("@@CHILD@4242", box)
check("line: CHILD в боксе", box["child"] == 4242)

box = {"result": None, "child": None}
_handle_worker_line("мусор без протокола", box)
check("line: мусор игнорируется", box["result"] is None and box["child"] is None)

# ============================================================
# 9. Добивание потомка (posix: kill реального процесса)
# ============================================================
if os.name == "posix":
    p = subprocess.Popen(["sleep", "30"])
    _kill_pid(p.pid)
    try:
        p.wait(timeout=5)
        killed = True
    except subprocess.TimeoutExpired:
        killed = False
    check("kill: потомок убит", killed and p.returncode == -9, str(p.returncode))
    _kill_pid(None)       # не падает на пустых
    _kill_pid("мусор")    # и мусорных pid

# ============================================================
# 10. Классификация ошибок: устарел / не устарел
# ============================================================
api = YouTubeAPI()
check("outdated: signature extraction", api._looks_outdated("Signature extraction failed: ..."))
check("outdated: unable to extract", api._looks_outdated("Unable to extract player response"))
check("outdated: bot-стена НЕ outdated", not api._looks_outdated("Sign in to confirm you're not a bot"))
check("outdated: age НЕ outdated", not api._looks_outdated("Sign in to confirm your age"))
check("outdated: пусто -> False", not api._looks_outdated(""))

# ============================================================
# 11. Не ломаем существующий python-путь: age-детект и оверрайды
# ============================================================
check("age: _is_age_error жив", YouTubeAPI._is_age_error("Confirm your age"))
check("age: обычная ошибка", not YouTubeAPI._is_age_error("HTTP Error 403"))

_srv.shutdown()
os.environ.pop("MP_YTDLP_RUNTIME_DIR", None)
print(f"\nИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
sys.exit(1 if FAIL else 0)
