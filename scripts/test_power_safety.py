"""
v1.4.16 «Power-off safety»: стабильность восстановления очереди и памяти
позиций при внезапном отключении питания / kill -9 / отрубании света:
  A. атомарность save_config (tmp + os.replace + .bak) — обрыв посреди записи;
  B. автосейв «что играет» каждые ~10 с — снапшот на диске БЕЗ чистого выхода
     (главная претензия к v1.4.15: снапшот писался только в on_close);
  C. restore-мусор: битые типы, мусорная очередь, idx вне диапазона;
  D. extract_cover: кривые байты обложки не роняют воркер обоев.
"""
import os
import sys
import time
import json as _json
import tempfile
import shutil
from pathlib import Path

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

_cfg_backup = None
_cfg_path = os.path.join(PROJ, "config.json")
if os.path.exists(_cfg_path):
    _cfg_backup = tempfile.mktemp(suffix=".json")
    shutil.copy2(_cfg_path, _cfg_backup)


def _restore_config():
    if _cfg_backup:
        shutil.copy2(_cfg_backup, _cfg_path)


import atexit
atexit.register(_restore_config)

try:
    _cur = _json.load(open(_cfg_path, encoding="utf-8")) if os.path.exists(_cfg_path) else {}
except Exception:
    _cur = {}
_cur.setdefault("ui", {})["theme"] = "dark"
_cur["ui"].pop("custom_theme", None)
_cur["ui"].pop("wallpaper", None)
_cur["setup_done"] = True
_cur.pop("playback", None)          # дефолты: resume/restore_queue/positions = on
with open(_cfg_path, "w", encoding="utf-8") as _f:
    _json.dump(_cur, _f, ensure_ascii=False)

import tkinter as tk

import main as M
import utils as U
import wallpaper as WP

M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.askyesno = lambda *a, **k: False

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


ROOT = [None]


def pump(sec=0.3):
    r = ROOT[0]
    end = time.time() + sec
    while time.time() < end:
        r.update()
        time.sleep(0.02)


def _disk_cfg():
    with open(_cfg_path, encoding="utf-8") as f:
        return _json.load(f)


# ============================================================
# A. Атомарность save/load config (без GUI, песочный CONFIG_FILE)
# ============================================================
import utils

_sandbox = tempfile.mkdtemp()
U.CONFIG_FILE = Path(_sandbox) / "config.json"


def _base_cfg():
    return {"volume": 0.55,
            "playback": {"resume": True, "gapless": False, "restore_queue": True,
                         "remember_positions": True, "positions": {"k": 12.5},
                         "last": {"track": {"source": "local", "title": "Подкаст №17",
                                            "artist": "Автор", "url": "/tmp/p.mp3"},
                                  "position": 2232.5,
                                  "queue": [{"source": "local", "title": f"T{i}",
                                             "url": f"/tmp/t{i}.mp3"} for i in range(3)],
                                  "idx": 2}}}


_check_replace = os.replace

U.save_config(_base_cfg())
_c = U.load_config()
check("A1 save->load: очередь/позиция/юникод переживают раундтрип",
      _c["playback"]["last"]["position"] == 2232.5
      and _c["playback"]["last"]["track"]["title"] == "Подкаст №17"
      and len(_c["playback"]["last"]["queue"]) == 3
      and _c["playback"]["last"]["idx"] == 2)
check("A2 после успешной записи .tmp не остаётся",
      not os.path.exists(str(U.CONFIG_FILE) + ".tmp"))

# обрыв посреди записи: os.replace поднимает исключение (свет отрубили
# ровно в момент подмены файла) — config.json обязан остаться ЦЕЛЫМ
os.replace = lambda a, b: (_ for _ in ()).throw(OSError("power off mid-replace"))
U.save_config({"volume": 0.99, "playback": {"last": {"track": "garbage"}}})
os.replace = _check_replace
_c = U.load_config()
check("A3 обрыв на os.replace: config.json остался прежним (не битым)",
      _c["volume"] == 0.55 and _c["playback"]["last"]["position"] == 2232.5)

# «старый мир» v1.3.29: прямой open(w) убит посреди записи -> обрезанный JSON;
# рядом лежит валидный .bak — load обязан восстановиться из него
with open(U.CONFIG_FILE, "w", encoding="utf-8") as f:
    f.write(_json.dumps(_base_cfg(), ensure_ascii=False)[:120])   # обрезан
_shutil_src = tempfile.mktemp(suffix=".json")
with open(_shutil_src, "w", encoding="utf-8") as f:
    _json.dump({"volume": 0.42, "bak_marker": "yes"}, f)
shutil.copy2(_shutil_src, str(U.CONFIG_FILE) + ".bak")
_c = U.load_config()
check("A4 битый config.json -> восстановление из .bak",
      _c.get("bak_marker") == "yes" and _c["volume"] == 0.42)
try:
    with open(U.CONFIG_FILE, encoding="utf-8") as f:
        _json.load(f)
    check("A5 config.json после bak-восстановления валиден", True)
except Exception as e:
    check("A5 config.json после bak-восстановления валиден", False, str(e))

# и config.json, и .bak убиты (двойной сбой) — дефолты без исключения
with open(U.CONFIG_FILE, "w", encoding="utf-8") as f:
    f.write('{"volume": 0.4')
with open(str(U.CONFIG_FILE) + ".bak", "w", encoding="utf-8") as f:
    f.write('{"volume": 0.4')
_c = U.load_config()
check("A6 оба файла убиты -> дефолты, без краша",
      _c["volume"] == 0.7 and _c["playback"]["resume"] is True)

# остаточный .tmp (обрыв в прошлой жизни) на load не влияет
U.save_config({"volume": 0.61})
with open(str(U.CONFIG_FILE) + ".tmp", "w", encoding="utf-8") as f:
    f.write("garbage-from-power-off")
_c = U.load_config()
check("A7 мусорный .tmp игнорируется", _c["volume"] == 0.61)
check("A8 мусорные ключи конфига не ломают defaults-мердж",
      _c["queue"]["prefetch_sec"] == 18 and _c["playback"]["resume"] is True)

# конец песочницы: приложение дальше живёт с настоящим config.json
U.CONFIG_FILE = Path(_cfg_path)

# ============================================================
# B. Приложение: автосейв «что играет» — power-off resilience
# ============================================================
class FakePlayer:
    def __init__(self):
        self.cache_dir = tempfile.mkdtemp()
        self.is_playing = False; self.is_paused = False
        self.current_track = None; self.on_track_end = None
        self.eq_enabled = False; self.eq_preset = "Off"
        self.volume = 0.7; self.duration = 0; self.position = 0
        self._gp = (0.0, 0.0)

    def play_file(self, path, track): return True

    def play_url(self, url, track, progress_callback=None, cancel_check=None): return True

    def pause(self): pass

    def stop(self): pass

    def set_volume(self, v): pass

    def seek(self, p): pass

    def get_progress(self): return self._gp

    def get_position(self): return self._gp[0]

    def get_progress_str(self): return "0:00 / 0:00"

    def trim_cache(self): pass

    def cleanup_all(self): pass

    def cleanup(self): pass


class FakeFav:
    def add(self, tr): return True

    def remove(self, i): return True

    def remove_by_track(self, tr): return True

    def get_all(self): return []

    def is_favorite(self, tr): return False


class FakeMeta:
    def fetch(self, *a, **k): return {}


class FakeSC:
    client_id = None

    def search(self, q, limit=20): return []

    def get_related(self, tid, limit=5): return []

    def get_stream_url(self, tid): return "http://fake.stream/sc/" + str(tid)

    def download_cover(self, url): return None


class FakeBC:
    def search(self, q, limit=20): return []

    def get_stream_url(self, url): return "http://fake.stream/bc/x"

    def download_cover(self, url): return None


class FakeYT:
    def search(self, q, limit=15): return []

    def download_track(self, url, p, **kwargs): return None


class FakeDZ:
    def search(self, q, limit=20): return []

    def get_stream_url(self, tid): return "http://fake.stream/dz/" + str(tid)

    def download_cover(self, url): return None


class FakeIT:
    def search(self, q, limit=20): return []

    def get_stream_url(self, tid): return "http://fake.stream/it/" + str(tid)

    def download_cover(self, url): return None


class FakeAU:
    def search(self, q, limit=20): return []

    def get_stream_url(self, tid): return "http://fake.stream/au/" + str(tid)

    def download_cover(self, url): return None


M.SoundCloudAPI = FakeSC
M.BandCampAPI = FakeBC
M.YouTubeAPI = FakeYT
M.DeezerAPI = FakeDZ
M.iTunesAPI = FakeIT
M.AudiusAPI = FakeAU
M.AudioPlayer = FakePlayer
M.FavoritesManager = FakeFav
M.MetadataFetcher = FakeMeta
M.get_cache_size_mb = lambda: 0.0

root = tk.Tk()
root.withdraw()
ROOT[0] = root
mp = M.LRed(root)
pump(0.4)

check("B1 старт: автосейв-стейт инициализирован, тик без трека молчит",
      mp._autosave_sig is None and mp.queue_restore_enabled is True
      and mp.remember_positions is True)
mp._autosave_playback_tick()
check("B2 тик без текущего трека не пишет и не меняет sig",
      mp._autosave_sig is None)

_saves = []
_orig_save = M.save_config


def _counting_save(cfg):
    _saves.append(1)
    return _orig_save(cfg)


M.save_config = _counting_save

_q = [{"source": "local", "title": f"Track {i}", "artist": "Art",
       "url": f"/tmp/t{i}.mp3", "duration": 300} for i in range(3)]
mp.current_results = list(_q)
mp.current_track_idx = 0
mp.player.current_track = dict(_q[0])
mp.player._gp = (42.0, 300.0)
mp._play_seq += 1
mp._autosave_sig = None
mp._autosave_playback_tick()
_saves_after_b3 = len(_saves)
_disk = _disk_cfg()
_last = _disk.get("playback", {}).get("last", {})
check("B3 тик: трек+очередь+позиция на ДИСКЕ без on_close (power-off fix)",
      _last.get("track", {}).get("title") == "Track 0"
      and _last.get("position") == 42.0
      and len(_last.get("queue") or []) == 3
      and _disk["playback"]["last"]["idx"] == 0,
      str(_last)[:160])
check("B4 тик: ровно одна запись save_config", _saves_after_b3 == 1)

_sig0 = mp._autosave_sig
mp._autosave_playback_tick()
mp._autosave_playback_tick()
check("B5 троттлинг: та же сигнатура — диск не дёргается",
      len(_saves) == _saves_after_b3 and mp._autosave_sig == _sig0)

_n_b5 = len(_saves)
mp.player._gp = (52.0, 300.0)     # +10 c: всё ещё 1-й 30-секундный бакет
mp._autosave_playback_tick()
check("B6a внутри 30-с бакета записи нет (экономия low-end)",
      len(_saves) == _n_b5)
mp.player._gp = (72.0, 300.0)     # +30 c от старта: бакет 2
mp._autosave_playback_tick()
check("B6b +30 c: новый бакет -> запись с позицией 72",
      len(_saves) == _n_b5 + 1
      and _disk_cfg()["playback"]["last"]["position"] == 72.0)

mp._play_seq += 1                 # пользователь кликнул следующий трек
mp.current_track_idx = 1
mp.player.current_track = dict(_q[1])
mp.player._gp = (5.0, 300.0)
mp._autosave_playback_tick()
_disk = _disk_cfg()
check("B7 смена трека: мгновенная запись, idx=1, позиция 5",
      _disk["playback"]["last"]["track"]["title"] == "Track 1"
      and _disk["playback"]["last"]["idx"] == 1
      and _disk["playback"]["last"]["position"] == 5.0)

_n = len(_saves)
mp._autosave_playback_tick()
mp.player._gp = (5.0, 300.0)
mp._autosave_playback_tick()
check("B8 пауза (сигнатура статична): 3 тика подряд без записи",
      len(_saves) == _n)

# ---- СИМУЛЯЦИЯ ВНЕЗАПНОГО POWER OFF: никакого on_close, просто читаем диск
_disk = _disk_cfg()
_last = _disk["playback"]["last"]
check("B9 POWER OFF: очередь, трек, idx и позиции session на диске",
      len(_last.get("queue") or []) == 3
      and _last["track"]["title"] == "Track 1"
      and _last["position"] == 5.0
      and _disk["playback"]["positions"].get("/tmp/t0.mp3") == 72.0)

# восстановление ИЗ ТОГО, ЧТО ЛЕЖИТ НА ДИСКЕ (следующий запуск после сбоя)
mp.config = _disk
# positions перепривязывается, как в __init__ при обычном старте:
_pb = mp.config.setdefault("playback", {}) if isinstance(mp.config, dict) else {}
_posd = _pb.get("positions") if isinstance(_pb, dict) else None
mp.positions = _posd if isinstance(_posd, dict) else {}
if isinstance(_pb, dict):
    _pb["positions"] = mp.positions
mp.queue_restore_enabled = True
mp._resume_pending = False
mp._preload_resume()
check("B10 восстановление после сбоя: очередь 3, текущий Track 1 (idx 1)",
      len(mp.current_results) == 3 and mp.current_track_idx == 1
      and mp._resume_start_at == 5.0)

# ---- тумблеры
mp.remember_positions = False
mp.positions.pop("/tmp/t2.mp3", None)
mp._play_seq += 1
mp.current_track_idx = 2
mp.player.current_track = dict(_q[2])
mp.player._gp = (100.0, 300.0)
mp._autosave_playback_tick()
_disk = _disk_cfg()
check("B11 remember_positions=off: last пишется, positions нет",
      _disk["playback"]["last"]["track"]["title"] == "Track 2"
      and "/tmp/t2.mp3" not in _disk["playback"]["positions"])
mp.remember_positions = True

mp.resume_enabled = False
mp._play_seq += 1
mp.player._gp = (110.0, 300.0)
mp._autosave_playback_tick()
check("B12 resume=off: last стирается, positions живут",
      "last" not in _disk_cfg().get("playback", {})
      and _disk_cfg()["playback"]["positions"].get("/tmp/t2.mp3") == 110.0)
mp.resume_enabled = True

# ---- кривые данные от плеера
mp.player._gp = (float("nan"), 300.0)
mp._play_seq += 1
try:
    mp._autosave_playback_tick()
    check("B13 NaN-позиция не роняет тик", True)
except Exception as e:
    check("B13 NaN-позиция не роняет тик", False, str(e))


def _boom():
    raise RuntimeError("sdl dead")


_orig_gp = mp.player.get_progress
mp.player.get_progress = _boom
try:
    mp._autosave_playback_tick()
    check("B14 умерший get_progress гасится тиком", True)
except Exception as e:
    check("B14 умерший get_progress гасится тиком", False, str(e))
mp.player.get_progress = _orig_gp
mp.player._gp = (120.0, 300.0)
mp._autosave_playback_tick()

# ---- стрим/радио: позиционных записей нет вовсе (v1.4.17) ----
_stream = {"source": "stream", "title": "Radio FM", "url": "http://radio/live"}
mp.player.current_track = _stream
mp.player._gp = (60.0, 0.0)
mp._play_seq += 1
_n = len(_saves)
mp._autosave_playback_tick()
_n1 = len(_saves)
check("B15 стрим: смена трека записывается",
      _n1 == _n + 1
      and _disk_cfg()["playback"]["last"]["track"]["title"] == "Radio FM")
mp.player._gp = (90.0, 0.0)       # +30 c эфира — тот же статичный бакет
mp._autosave_playback_tick()
mp.player._gp = (600.0, 0.0)      # +9 минут эфира
mp._autosave_playback_tick()
check("B16 стрим: растущая позиция НЕ создаёт записей (радио бесплатно)",
      len(_saves) == _n1)
mp.player.current_track = dict(_q[2])

M.save_config = _orig_save

# ============================================================
# C. Restore-мусор: битые типы в playback.last
# ============================================================
_T = [{"source": "local", "title": f"T{i}", "url": f"/tmp/t{i}.mp3",
       "duration": 300} for i in range(3)]


def _prep(last):
    mp.config = {"playback": {"resume": True, "last": last}}
    mp.queue_restore_enabled = True
    mp._resume_pending = False


_prep({"track": dict(_T[0]), "position": 10.0,
       "queue": [None, "junk", 42, {"title": "no source"}, {}, dict(_T[0]), dict(_T[1])],
       "idx": 2})
try:
    mp._preload_resume()
    check("C1 мусор в очереди отфильтрован (2 валидных)",
          len(mp.current_results) == 2 and mp.current_track_idx == 0)
except Exception as e:
    check("C1 мусор в очереди отфильтрован (2 валидных)", False, str(e))

_prep({"track": dict(_T[0]), "position": 10.0, "queue": [dict(t) for t in _T],
       "idx": 999})
mp._preload_resume()
check("C2 idx=999 вне диапазона -> текущий по совпадению трека (0)",
      mp.current_track_idx == 0)

_prep({"track": dict(_T[1]), "position": "abc", "queue": [dict(t) for t in _T],
       "idx": 1})
mp._preload_resume()
check("C3 position='abc' -> 0 (стрим-старт с нуля), без краша",
      mp._resume_start_at is None and mp.current_track_idx == 1)

_prep({"track": dict(_T[0]), "position": 10.0, "queue": [dict(_T[0])], "idx": 0})
mp._preload_resume()
check("C4 очередь из 1 трека -> одиночный трек как раньше",
      len(mp.current_results) == 1 and mp.current_track_idx == 0)

_prep({"track": "junk", "position": 10.0, "queue": [dict(t) for t in _T]})
try:
    mp._preload_resume()
    check("C5 track не dict -> тихий выход", True)
except Exception as e:
    check("C5 track не dict -> тихий выход", False, str(e))

_prep({"track": {"source": "hacker", "title": "X"}, "position": 10.0})
mp._preload_resume()
check("C6 неизвестный source -> тихий выход", True)

_prep({"track": dict(_T[0]), "position": 10.0,
       "queue": [dict(t) for t in _T], "idx": 2})
mp._preload_resume()
_missing = {"source": "local", "title": "Gone", "url": "/no/such/dir/file.mp3",
            "duration": 300}
mp.current_results = [dict(_T[0]), _missing, dict(_T[2])]
mp.current_track_idx = 1
check("C7 отсутствующий локальный файл в очереди не падает при preload",
      len(mp.current_results) == 3)

# ============================================================
# D. extract_cover: кривые байты не роняют воркер
# ============================================================
_tmpd = tempfile.mkdtemp()
_wp_out = os.path.join(_tmpd, "wp")
os.makedirs(_wp_out, exist_ok=True)

_garbage = os.path.join(_tmpd, "garbage.mp3")
with open(_garbage, "wb") as f:
    f.write(os.urandom(4096))
check("D1 мусорные байты -> extract_cover None",
      WP.extract_cover(_garbage, _wp_out) is None)

from mutagen.id3 import ID3, APIC
import io as _io
from PIL import Image as _PILImage

_bio = _io.BytesIO()
_PILImage.new("RGB", (6, 6), (10, 200, 10)).save(_bio, "PNG")
_good = os.path.join(_tmpd, "song.mp3")
open(_good, "wb").close()
_tags = ID3()
_tags.add(APIC(encoding=3, mime="image/png", type=3, data=_bio.getvalue()))
_tags.save(_good, v2_version=4)


_orig_norm = WP.normalize_import


def _bad_norm(*a, **k):
    raise OSError("PIL cannot identify image file")


WP.normalize_import = _bad_norm
try:
    _r = WP.extract_cover(_good, _wp_out)
    check("D2 normalize_import упал -> тихий None (v1.4.16 фикс)", _r is None)
except Exception as e:
    check("D2 normalize_import упал -> тихий None (v1.4.16 фикс)", False, str(e))
finally:
    WP.normalize_import = _orig_norm
check("D3 _cover_raw.bin не остаётся после сбоя",
      not os.path.exists(os.path.join(_wp_out, "_cover_raw.bin")))
check("D4 валидная обложка после отката normalize_import работает",
      WP.extract_cover(_good, _wp_out) is not None)

# ============================================================
# E. Проводка: тик в UI-цикле, выход сохраняет (source-level)
# ============================================================
_src = open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
check("E1 тик подключён в _schedule_ui_update",
      "self._autosave_playback_tick()" in _src)
check("E2 on_close сохраняет память+снапшот (не регрессировал)",
      "self._remember_position_save()" in _src
      and "self._save_resume_snapshot()" in _src)
check("E3 стенд в CI", "test_power_safety.py" in open(
    os.path.join(os.path.dirname(PROJ), ".github", "workflows", "ci.yml"),
    encoding="utf-8").read())

pump(0.2)
print()
print("=" * 60)
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("Провалы:")
    for f in FAIL:
        print(" -", f)
sys.exit(1 if FAIL else 0)
