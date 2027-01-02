"""Визуальная проба v1.4.18: мастер (шаг 1 — язык), редактор в простом
режиме, окно профиля артиста с кнопками и фильтром. Кадры через x11grab."""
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
cfg = {"lang": "ru", "ui": {"theme": "dark", "icon_mode": "emoji"}, "setup_done": True}
json.dump(cfg, open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False)

import main as M
from PIL import Image

M.SoundCloudAPI = type("F", (), {"client_id": None, "search": lambda s, q, limit=20: [],
                                 "get_related": lambda s, t, limit=5: [],
                                 "get_stream_url": lambda s, t: "x", "download_cover": lambda s, u: None})
M.BandCampAPI = type("F", (), {"search": lambda s, q, limit=20: [],
                               "get_stream_url": lambda s, u: "x", "download_cover": lambda s, u: None})
M.YouTubeAPI = type("F", (), {"search": lambda s, q, limit=15: [],
                              "download_track": lambda s, u, p, **k: None})
M.DeezerAPI = type("F", (), {"search": lambda s, q, limit=20: [],
                             "get_stream_url": lambda s, t: "x", "download_cover": lambda s, u: None})
M.iTunesAPI = type("F", (), {"search": lambda s, q, limit=20: [],
                             "get_stream_url": lambda s, t: "x", "download_cover": lambda s, u: None})
M.AudiusAPI = type("F", (), {"search": lambda s, q, limit=20: [],
                             "get_stream_url": lambda s, t: "x", "download_cover": lambda s, u: None})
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
M.AudioPlayer = FakePlayer
M.FavoritesManager = type("F", (), {"__init__": lambda s: None, "get_all": lambda s: [],
                                    "is_favorite": lambda s, t: False, "add": lambda s, t: True})
M.MetadataFetcher = type("F", (), {"fetch": lambda s, *a, **k: {}})
M.get_cache_size_mb = lambda: 0.0

root = tk.Tk()
mp = M.LRed(root)
root.update()


def grab(name, win):
    win.update()
    time.sleep(0.6)
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    out = f"/tmp/render/{name}.png"
    os.makedirs("/tmp/render", exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab",
                    "-video_size", f"{w}x{h}", "-i", f":99+{x},{y}",
                    "-frames:v", "1", out], check=False)
    print(name, "->", out, os.path.exists(out))


# 1. редактор в простом режиме
mp._open_custom_theme_editor()
ed = mp._cust_win
ed.geometry("+40+40")
root.update()
grab("v1418_editor_quick", ed)

# 2. редактор с раскрытой сеткой
def walk(w):
    for ch in w.winfo_children():
        yield ch
        yield from walk(ch)
cb = [w for w in walk(ed) if isinstance(w, tk.Checkbutton) and "24" in str(w.cget("text"))][0]
cb.invoke()
root.update()
grab("v1418_editor_advanced", ed)
mp._cust_win.destroy()

# 3. окно профиля артиста
TRACKS = [{"id": f"v{i}", "source": "youtube", "title": f"Song number {i} — Radiohead",
           "artist": "Radiohead", "duration": 120000, "duration_str": "2:00"}
          for i in range(6)]
mp.artist_profiles.get_tracks = lambda track, limit=50: (list(TRACKS), None)
mp._open_artist_profile({"source": "youtube", "artist": "Radiohead",
                         "artist_id": "UCx", "title": "Creep", "id": "v1"})
root.update()
time.sleep(0.8)
aw = mp._artist_win["window"]
aw.geometry("+60+60")
root.update()
grab("v1418_artist_window", aw)

# фильтр активен
en = [w for w in walk(aw) if isinstance(w, tk.Entry)][0]
en.insert(0, "Song 3")
root.update()
time.sleep(0.4)
grab("v1418_artist_filtered", aw)
aw.destroy()

root.destroy()
if _bak is not None:
    open(CONFIG, "wb").write(_bak)
print("done")
