"""Визуальная проверка обоев: окно LRed с включённой картинкой, скриншот
через ffmpeg x11grab, сравнение с состоянием без обоев — пиксели в зоне
внутренних отступов страницы обязаны измениться (картинка видна)."""
import os
import sys
import time
import json as _json
import tempfile
import shutil
import subprocess

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

_cfg_path = os.path.join(PROJ, "config.json")
_bak = tempfile.mktemp(suffix=".json")
if os.path.exists(_cfg_path):
    shutil.copy2(_cfg_path, _bak)
    atexit_ok = True
else:
    atexit_ok = False

import atexit


def _restore():
    if atexit_ok:
        shutil.copy2(_bak, _cfg_path)
    else:
        try:
            os.remove(_cfg_path)
        except OSError:
            pass


atexit.register(_restore)

cur = _json.load(open(_cfg_path, encoding="utf-8")) if os.path.exists(_cfg_path) else {}
cur.setdefault("ui", {})["theme"] = "dark"
cur["setup_done"] = True
with open(_cfg_path, "w", encoding="utf-8") as f:
    _json.dump(cur, f, ensure_ascii=False)

import tkinter as tk
import main as M
import wallpaper as WP
from PIL import Image

_tmp = tempfile.mkdtemp()
img_path = os.path.join(_tmp, "wp.png")
img = Image.new("RGB", (900, 700))
for x in range(0, 897, 3):
    for y in range(0, 697, 3):
        img.putpixel((x, y), (255, 0, 0))
        img.putpixel((x + 1, y + 1), (0, 255, 0))
img.save(img_path)


class Fake:
    client_id = None


class FakeSC(Fake):
    def search(self, q, limit=20): return []
    def get_stream_url(self, tid): return "http://f/" + str(tid)
    def download_cover(self, url): return None


class FakeBC(FakeSC):
    def get_stream_url(self, url): return "http://f/bc"


class FakeYT(Fake):
    def search(self, q, limit=15): return []
    def download_track(self, *a, **k): return None


class FakeDZ(FakeSC):
    pass


class FakeIT(FakeSC):
    pass


class FakeAU(FakeSC):
    pass


class FakeFav:
    def get_all(self): return []
    def is_favorite(self, t): return False
    def add(self, t): return True
    def remove(self, i): return True
    def remove_by_track(self, t): return True


class FakeMeta:
    def fetch(self, *a, **k): return {}


class FakePlayer:
    def __init__(self):
        self.cache_dir = tempfile.mkdtemp()
        self.is_playing = False; self.is_paused = False
        self.current_track = None; self.on_track_end = None
        self.volume = 0.7; self.duration = 0; self.position = 0
    def play_file(self, *a): return True
    def play_url(self, *a, **k): return True
    def pause(self): pass
    def stop(self): pass
    def set_volume(self, v): pass
    def seek(self, p): pass
    def get_progress(self): return 0.0, 0.0
    def get_position(self): return 0.0
    def get_progress_str(self): return "0:00 / 0:00"
    def cleanup_all(self): pass
    def cleanup(self): pass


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
root.geometry("1000x680+0+0")
mp = M.LRed(root)


def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def shot(name):
    subprocess.run(["ffmpeg", "-y", "-f", "x11grab", "-video_size", "1000x680",
                    "-i", ":99", "-frames:v", "1", name],
                   capture_output=True, timeout=30)
    return Image.open(name)


root.deiconify()
pump(1.2)
before = shot("/tmp/wp_before.png")

mp._wp["path"] = img_path
mp._wp["dim"] = 10          # почти чистая картинка — красно-зелёная
mp._wp["tint"] = 0
mp._set_theme("dark", save=False)
pump(1.0)
after = shot("/tmp/wp_after.png")

# зона внутренних отступов страницы: правый край поисковой строки (gap)
w, h = before.size
diff = 0
for x in range(8, w - 8, 7):
    for y in range(120, h - 120, 9):
        if before.getpixel((x, y)) != after.getpixel((x, y)):
            diff += 1
print("изменённых пикселей:", diff)
print("WALLPAPER VISIBLE" if diff > 200 else "WALLPAPER NOT VISIBLE")
root.destroy()
