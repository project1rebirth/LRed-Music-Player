"""
v1.4.15 «Обложка-фон + память сессии»: извлечение встроенных обложек
(mp3 APIC / flac pictures / m4a covr / ogg metadata_block_picture),
авто-обои из обложки играющего трека, восстановление всей очереди при
перезапуске, память позиций треков («продолжить с 37:12» для подкастов).
"""
import os
import sys
import time
import io
import base64
import json as _json
import tempfile
import shutil

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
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
_cur.pop("playback", None)
with open(_cfg_path, "w", encoding="utf-8") as _f:
    _json.dump(_cur, _f, ensure_ascii=False)

import tkinter as tk

import main as M
import wallpaper as WP
from PIL import Image as _PILImage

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


def _png_bytes():
    bio = io.BytesIO()
    _PILImage.new("RGB", (6, 6), (200, 10, 10)).save(bio, "PNG")
    return bio.getvalue()


# ============================================================
# A. wallpaper.py: extract_cover + dest_name
# ============================================================
_tmp = tempfile.mkdtemp()
_wp_out = os.path.join(_tmp, "wp_out")
os.makedirs(_wp_out, exist_ok=True)

_grad = os.path.join(_tmp, "grad.png")
_g = _PILImage.new("RGB", (400, 300))
for x in range(0, 400, 4):
    for y in range(0, 300, 4):
        _g.putpixel((x, y), (255 * x // 399, 255 * y // 299, 64))
_g.save(_grad)

dest_user = WP.normalize_import(_grad, _wp_out)
check("A1 normalize_import: имя по умолчанию wallpaper.png",
      dest_user is not None and os.path.basename(dest_user) == "wallpaper.png")

dest_auto = WP.normalize_import(_grad, _wp_out, "_auto_cover.png")
check("A2 normalize_import: dest_name=_auto_cover.png не затирает wallpaper.png",
      dest_auto is not None and os.path.basename(dest_auto) == "_auto_cover.png"
      and os.path.exists(dest_user))

# A3: mp3 со встроенной обложкой (ID3 APIC) — реальный файл
from mutagen.id3 import ID3, APIC, TIT2

_mp3_cov = os.path.join(_tmp, "song_cover.mp3")
open(_mp3_cov, "wb").close()
_tags = ID3()
_tags.add(APIC(encoding=3, mime="image/png", type=3, data=_png_bytes()))
_tags.add(TIT2(encoding=3, text=["Test"]))
_tags.save(_mp3_cov, v2_version=4)
_c1 = WP.extract_cover(_mp3_cov, _wp_out)
check("A3 extract_cover: mp3 APIC -> _auto_cover.png",
      _c1 is not None and os.path.basename(_c1) == "_auto_cover.png"
      and os.path.exists(_c1))
try:
    _img = _PILImage.open(_c1) if _c1 else None
    check("A3a извлечённый PNG открывается PIL", _img is not None and _img.size == (6, 6))
except Exception as e:
    check("A3a извлечённый PNG открывается PIL", False, str(e))

_mp3_bare = os.path.join(_tmp, "song_bare.mp3")
open(_mp3_bare, "wb").close()
_tags2 = ID3()
_tags2.add(TIT2(encoding=3, text=["NoArt"]))
_tags2.save(_mp3_bare, v2_version=4)
check("A4 extract_cover: mp3 без обложки -> None", WP.extract_cover(_mp3_bare, _wp_out) is None)
check("A5 extract_cover: несуществующий файл -> None",
      WP.extract_cover(os.path.join(_tmp, "nope.mp3"), _wp_out) is None)

# A6-A8: ветки flac/m4a/ogg — через подмену mutagen.File (без сети/ffmpeg)
import mutagen as _mut

_orig_file = _mut.File


class _FakePic:
    def __init__(self, data):
        self.data = data


class _FakeFlac:
    pictures = [_FakePic(_png_bytes())]


class _FakeMP4Tags:
    def get(self, key):
        return [_png_bytes()] if key == "covr" else None


class _FakeMP4:
    tags = _FakeMP4Tags()
    pictures = []


class _FakeVorbTags:
    def getall(self, k):
        return []

    def get(self, k):
        if k == "metadata_block_picture":
            from mutagen.flac import Picture as _P
            pic = _P()
            pic.mime = "image/png"
            pic.data = _png_bytes()
            return [base64.b64encode(pic.write()).decode("ascii")]
        return None


class _FakeVorb:
    tags = _FakeVorbTags()
    pictures = []


try:
    _mut.File = lambda p: _FakeFlac()
    _c2 = WP.extract_cover("fake.flac", _wp_out)
    check("A6 extract_cover: flac pictures -> PNG", _c2 is not None and os.path.exists(_c2))

    _mut.File = lambda p: _FakeMP4()
    _c3 = WP.extract_cover("fake.m4a", _wp_out)
    check("A7 extract_cover: m4a covr -> PNG", _c3 is not None and os.path.exists(_c3))

    _mut.File = lambda p: _FakeVorb()
    _c4 = WP.extract_cover("fake.ogg", _wp_out)
    check("A8 extract_cover: ogg metadata_block_picture -> PNG",
          _c4 is not None and os.path.exists(_c4))
finally:
    _mut.File = _orig_file

check("A9 extract_cover: пользовательский wallpaper.png не затёрт авто-обложкой",
      os.path.basename(dest_user) == "wallpaper.png" and os.path.exists(dest_user))

# ============================================================
# B. Приложение: дефолты, ключи, память позиций
# ============================================================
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
pump(0.3)

check("B1 старт: дефолты v1.4.15 (очередь/позиции включены, память пуста)",
      mp.queue_restore_enabled is True and mp.remember_positions is True
      and mp.positions == {} and mp._pos_resume_hint is None)

check("B2 _pos_key: url приоритетен",
      mp._pos_key({"url": "u1", "source": "local"}) == "u1")
check("B3 _pos_key: без url — source|artist|title",
      mp._pos_key({"source": "local", "artist": "A", "title": "T"})
      == "local|A|T")
check("B4 _pos_key: мусор -> None",
      mp._pos_key(None) is None and mp._pos_key({}) is None)

_pod = {"source": "local", "title": "Podcast #17", "url": "/tmp/p17.mp3"}
mp.player.current_track = _pod
mp.player._gp = (100.0, 300.0)
mp._remember_position_save()
check("B5 память: 100s из 300 сохраняется",
      mp.positions.get("/tmp/p17.mp3") == 100.0)

mp.player._gp = (10.0, 300.0)
mp._remember_position_save()
check("B6 память: <30 сек — запись стирается", "/tmp/p17.mp3" not in mp.positions)

mp.player._gp = (295.0, 300.0)
mp.positions["/tmp/p17.mp3"] = 295.0
mp._remember_position_save()
check("B7 память: >95% дослушан — запись стирается", "/tmp/p17.mp3" not in mp.positions)

mp.player.current_track = {"source": "stream", "title": "Radio", "url": "http://x"}
mp.player._gp = (120.0, 0.0)
mp._remember_position_save()
check("B8 память: стрим игнорируется", len(mp.positions) == 0)

mp.player.current_track = _pod
mp.player._gp = (120.0, 300.0)
for i in range(205):
    mp.positions[f"fill{i}"] = float(i)
mp._remember_position_save()
check("B9 память: LRU-потолок 200 записей",
      len(mp.positions) == 200 and "/tmp/p17.mp3" in mp.positions)

_tr = {"source": "local", "title": "Podcast #17", "url": "/tmp/p17.mp3", "duration": 300}
mp.current_results = [_tr]
check("B10 выбор позиции: сохранённая возвращается",
      mp._remember_position_for(0) == 120.0)
mp._resume_pending = True
check("B11 выбор позиции: ⏵-возобновление приоритетнее (None)",
      mp._remember_position_for(0) is None)
mp._resume_pending = False
mp.positions["/tmp/p17.mp3"] = 295.0
check("B12 выбор позиции: >95% не возвращается", mp._remember_position_for(0) is None)
mp.positions["/tmp/p17.mp3"] = 120.0
mp.remember_positions = False
check("B13 выбор позиции: тумблер выключен -> None", mp._remember_position_for(0) is None)
mp.remember_positions = True

# ============================================================
# C. Снапшот: очередь целиком + сохранение ключей playback
# ============================================================
tracks = [{"source": "local", "title": f"Track {i}", "artist": "Art",
           "url": f"/tmp/t{i}.mp3", "duration": 200 + i} for i in range(60)]
mp.current_results = list(tracks)
mp.current_track_idx = 5
mp.player.current_track = tracks[5]
mp.player._gp = (100.0, 300.0)
mp.config.setdefault("playback", {})["gapless"] = True
mp._save_resume_snapshot()
_last = mp.config.get("playback", {}).get("last", {})
check("C1 снапшот: очередь пишется (потолок 50)",
      len(_last.get("queue") or []) == 50)
check("C2 снапшот: idx текущего трека сохранён", _last.get("idx") == 5)
check("C3 снапшот: позиция сохранена", _last.get("position") == 100.0)
check("C4 снапшот: чужие ключи playback не затираются (фикс)",
      mp.config.get("playback", {}).get("gapless") is True)

mp.config.setdefault("playback", {})["last"] = {
    "track": dict(tracks[3]), "position": 42.0,
    "queue": [dict(t) for t in tracks[:10]], "idx": 3}
mp._resume_pending = False
mp.queue_restore_enabled = True
mp._preload_resume()
pump(0.2)
check("C5 preload: очередь восстановлена целиком",
      len(mp.current_results) == 10 and mp._resume_pending is True)
check("C6 preload: текущий — трек, игравший при выходе (idx 3)",
      mp.current_track_idx == 3 and mp._resume_start_at == 42.0)

mp.config.setdefault("playback", {})["last"] = {
    "track": dict(tracks[3]), "position": 42.0,
    "queue": [dict(t) for t in tracks[:10]], "idx": 3}
mp.queue_restore_enabled = False
mp._resume_pending = False
mp._preload_resume()
check("C7 preload: тумблер выключен — одиночный трек как раньше",
      len(mp.current_results) == 1 and mp.current_track_idx == 0)

mp.positions["persist_probe"] = 55.5
check("C8 positions живёт в config.playback (персистентность)",
      mp.config.get("playback", {}).get("positions", {}).get("persist_probe") == 55.5)

# ============================================================
# D. Обложка-фон: эффективный путь + авто-применение
# ============================================================
mp._wp["path"] = dest_user
mp._wp["auto"] = False
mp._wp["auto_path"] = ""
check("D1 путь: авто выключено -> пользовательская картинка",
      mp._wp_effective_path() == dest_user)
mp._wp["auto"] = True
check("D2 путь: авто включено, обложки нет -> пользовательская",
      mp._wp_effective_path() == dest_user)
mp._wp["auto_path"] = dest_auto
check("D3 путь: авто + обложка готова -> обложка",
      mp._wp_effective_path() == dest_auto)

mp._wp["auto_path"] = ""
mp._wp["auto"] = True
mp._play_seq = getattr(mp, "_play_seq", 0) + 1
_auto_track = {"source": "local", "title": "Song", "url": _mp3_cov, "artist": "A"}
mp._wallpaper_auto_apply(_auto_track)
_deadline = time.time() + 4
while time.time() < _deadline and not mp._wp.get("auto_path"):
    pump(0.15)
check("D4 авто-обои: локальный mp3 с APIC ставит обои-обложку",
      bool(mp._wp.get("auto_path")) and os.path.exists(mp._wp["auto_path"])
      and os.path.basename(mp._wp["auto_path"]) == "_auto_cover.png")

mp._wallpaper_auto_apply({"source": "local", "title": "Bare", "url": _mp3_bare})
pump(0.5)
check("D5 авто-обои: трек без обложки обои не трогает",
      bool(mp._wp.get("auto_path")))

_saved = mp._wp.get("auto_path")
mp._wallpaper_auto_set("/no/such/file.png")
check("D6 авто-обои: битый путь игнорируется",
      mp._wp.get("auto_path") == _saved)
mp._wp["auto"] = False
mp._wallpaper_auto_set(dest_user)
check("D7 авто-обои: тумблер выключен — auto_path не пишется",
      mp._wp.get("auto_path") == _saved)
mp._wp["auto"] = True

# ============================================================
# E. Настройки и переводы
# ============================================================
ru = io.open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
for key in ("wp_auto", "wp_auto_active", "wp_auto_hint", "set_qrestore",
            "set_posmem", "pos_resume"):
    check(f"E1 i18n: ключ {key} в RU и EN",
          ru.count(f'"{key}"') >= 2)

for key in ("wp_auto", "set_qrestore", "set_posmem", "pos_resume"):
    check(f"E2 t(): {key} не отдаёт голый ключ", mp.t(key) != key)

check("E3 редактор: чекбокс «Фон из обложки» входит в редактор темы",
      "_wp_auto_toggle" in ru and "wp_auto_row" in ru)
check("E4 настройки: чекбоксы очереди и позиций в диалоге ⚙",
      "var_qrestore" in ru and "var_posmem" in ru)

print()
print("=" * 60)
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("Провалы:")
    for f in FAIL:
        print(" -", f)
sys.exit(1 if FAIL else 0)
