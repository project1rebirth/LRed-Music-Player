"""Визуальная проба v1.4.19: поиск видом «Обложки» + пустое состояние."""
import json
import os
import subprocess
import sys
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import tkinter as tk
from PIL import Image, ImageDraw

CONFIG = os.path.join(PROJ, "config.json")
_bak = open(CONFIG, "rb").read() if os.path.exists(CONFIG) else None
json.dump({"lang": "ru", "ui": {"theme": "dark", "icon_mode": "emoji"},
           "cache_limit_mb": 500, "setup_done": True},
          open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False)

import main as M


class FakePlayer:
    def __init__(self):
        self.is_playing = False; self.is_paused = False
        self.current_track = None; self.on_track_end = None
        self.eq_enabled = False; self.eq_preset = "Off"
        self.volume = 0.7; self.duration = 0; self.position = 0
    def play_file(self, path, track): return True
    def play_url(self, url, track, progress_callback=None, cancel_check=None): return True
    def pause(self): pass
    def stop(self): pass
    def set_volume(self, v): pass
    def seek(self, p): pass
    def get_progress(self): return 0.0, 0.0
    def get_position(self): return 0.0
    def get_progress_str(self): return "0:00 / 0:00"
    def cleanup_all(self): pass
    def cleanup(self): pass


for name in ("SoundCloudAPI", "BandCampAPI", "YouTubeAPI", "DeezerAPI",
             "iTunesAPI", "AudiusAPI"):
    setattr(M, name, type("F", (), {"client_id": None,
                                    "search": lambda s, q, limit=20: [],
                                    "get_related": lambda s, t, limit=5: [],
                                    "get_stream_url": lambda s, t: "x",
                                    "download_cover": lambda s, u: None,
                                    "download_track": lambda s, u, p, **k: None}))
M.AudioPlayer = FakePlayer
M.FavoritesManager = type("F", (), {"__init__": lambda s: None, "get_all": lambda s: [],
                                    "is_favorite": lambda s, t: False, "add": lambda s, t: True})
M.MetadataFetcher = type("F", (), {"fetch": lambda s, *a, **k: {}})
M.get_cache_size_mb = lambda: 0.0

root = tk.Tk()
mp = M.LRed(root)
root.update()
root.geometry("960x820+30+30")
root.update()
time.sleep(0.5)
root.update()


def grab(name):
    root.update()
    time.sleep(0.5)
    root.update()
    x, y, w, h = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
    os.makedirs("/tmp/render", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab",
                    "-video_size", f"{w}x{h}", "-i", f":99+{x},{y}",
                    "-frames:v", "1", f"/tmp/render/{name}.png"], check=False)
    print("saved", name)


# 1. пустое состояние (список)
grab("v1419_empty_list")

# 2. сетка с результатами и локальными обложками
os.makedirs("/tmp/render/covers", exist_ok=True)
tracks = []
colors = [(210, 90, 40), (60, 120, 200), (80, 170, 90), (180, 70, 150),
          (200, 170, 60), (90, 90, 180), (60, 160, 170), (170, 90, 90)]
for i, c in enumerate(colors):
    p = f"/tmp/render/covers/c{i}.png"
    im = Image.new("RGB", (300, 300), c)
    d = ImageDraw.Draw(im)
    d.ellipse([60, 60, 240, 240], outline=(255, 255, 255), width=8)
    im.save(p)
    tracks.append({"id": f"v{i}", "source": "youtube", "title": f"Track {i} — Something Long Enough To Wrap",
                   "artist": f"Artist {i}", "duration": 120000, "duration_str": "2:00",
                   "artwork_url": f"http://fake/{i}", "_local_cover": p})
mp._resolve_cover_path = lambda tr: tr.get("_local_cover")
mp._show_results(tracks, "Test")
mp._toggle_search_view()   # list -> grid
root.update()
time.sleep(1.2)            # воркеры обложек + UI-очередь
root.update()
grab("v1419_grid")

# 3. выделение карточки кликом
mp._grid_click(2)(None)
root.update()
grab("v1419_grid_selected")

root.destroy()
if _bak is not None:
    open(CONFIG, "wb").write(_bak)
print("done")
