"""Проба главного окна: как выглядит поиск/карточка/пульт сейчас."""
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
time.sleep(0.8)
root.update()
x, y, w, h = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
os.makedirs("/tmp/render", exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab",
                "-video_size", f"{w}x{h}", "-i", f":99+{x},{y}",
                "-frames:v", "1", "/tmp/render/main_now.png"], check=False)
print("saved /tmp/render/main_now.png", w, h)
root.destroy()
if _bak is not None:
    open(CONFIG, "wb").write(_bak)
