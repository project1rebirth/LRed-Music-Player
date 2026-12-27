"""Скриншоты v1.4.12 — мандариновая тема «кожура и листик» + починенный мастер.

v1.4.12-фикс: мастер теперь красится при построении (_dereg применяет цвета
сразу) — docs wizard_theme.png прошлых релизов показывал серое окно с чёрными
плашками до первого клика по карточке.

Пишет в docs/screenshots/:
  main_mandarin.png  — главное окно в теме «Мандариновая» (новая палитра)
  wizard_theme.png   — шаг тем мастера (тёмный, покрашенный с первого кадра)
  themes_dark.png    — галерея 14 тем (карточка mandarin в новой палитре)
Плюс контрольный кадр чипов ⚙ в /tmp/settings_chips_v1412.png.

Запуск: DISPLAY=:98 SDL_AUDIODRIVER=dummy python3 scripts/shot_v1412.py
"""
import os
import sys
import json
import time

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
os.chdir(MUSIC)
os.environ["SDL_AUDIODRIVER"] = "dummy"

import icons
icons._UI_FAMILY = "DejaVu Sans"

import tkinter as tk
import main as M
import wizard as W

CFG = os.path.join(MUSIC, "config.json")
FAV = os.path.join(MUSIC, "favorites.json")
HIST = os.path.join(MUSIC, "history.json")
baks = {p: (open(p, "rb").read() if os.path.exists(p) else None) for p in (CFG, FAV, HIST)}
for p in (FAV, HIST):
    with open(p, "w", encoding="utf-8") as f:
        f.write("[]")
with open(CFG, "w", encoding="utf-8") as f:
    json.dump({"lang": "en", "ui": {"theme": "dark", "icon_mode": "plain"},
               "volume": 72, "cache_limit_mb": 500, "setup_done": True,
               "metadata": {"source": "off"}}, f)

import requests
from soundcloud_api import SoundCloudAPI
from audius_api import AudiusAPI

SoundCloudAPI._init_client_id = lambda self: (setattr(self, "client_id", None),
                                              setattr(self, "s", requests.Session()))
AudiusAPI._select_endpoint = lambda self: setattr(self, "_active_endpoint", None)


class FakeAudioPlayer:
    def __init__(self):
        self.current_track = {"id": "demo1", "source": "soundcloud",
                              "title": "You Know It", "artist": "Raphael Lake",
                              "duration": 223000, "duration_str": "3:43",
                              "artwork_url": ""}
        self.is_playing = True
        self.is_paused = False
        self.on_track_end = None
        self.volume = 0.72
        self.duration = 223.0

    def get_progress(self):
        return 42.7, 223.0

    def get_position(self):
        return 42.7

    def get_progress_str(self):
        return "0:42 / 3:43"

    def play_file(self, path, track=None):
        return True

    def play_url(self, url, track=None, **kw):
        return True

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def stop(self):
        pass

    def set_volume(self, v):
        self.volume = v

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakeAudioPlayer

root = tk.Tk()
root.geometry("960x820+20+20")
mp = M.LRed(root)


def pump(sec=0.4):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


from PIL import ImageGrab


def shot(widget, name, to_tmp=False):
    widget.update_idletasks()
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    w_, h_ = widget.winfo_width(), widget.winfo_height()
    img = ImageGrab.grab(xdisplay=os.environ.get("DISPLAY", ":98"),
                         bbox=(x, y, x + w_, y + h_))
    img.save(os.path.join("/tmp" if to_tmp else OUT, name))
    print("shot:", name, img.size)


OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)

pump(0.6)


def trk(i, src, artist, title, dur_str):
    return {"id": f"demo{i}", "source": src, "title": title, "artist": artist,
            "artist_id": 555, "duration": 180000, "duration_str": dur_str,
            "artwork_url": ""}


results = [
    trk(1, "soundcloud", "Raphael Lake", "You Know It", "3:43"),
    trk(2, "youtube", "Aurora Skies", "Northern Lights (Official Video)", "4:05"),
    trk(3, "deezer", "Emma Brammer", "Winter Fields", "3:21"),
    trk(4, "bandcamp", "Snow Signal", "First Snow", "5:12"),
    trk(5, "itunes", "Marina Kotova", "December", "3:55"),
    trk(6, "audius", "Nox Ilya", "Garland", "2:58"),
    trk(7, "hearthis", "DJ Tangerine", "Mandarin Bootleg", "4:44"),
    trk(8, "ccmixter", "Acapella Snow", "Remix of the Year", "3:07"),
]
mp.current_results = results
mp._show_results(results, "Auto (all)")
mp.current_index = 0
mp._highlight_playing()
pump(0.5)

# ---------- главное окно в «Мандариновой» (v1.4.12) ----------
mp._set_theme("mandarin", save=False)
pump(0.6)
shot(root, "main_mandarin.png")
mp._set_theme("dark", save=False)
pump(0.3)

# ---------- галерея тем (14; карточка mandarin в новой палитре) ----------
before = set(map(str, root.winfo_children()))
mp._open_theme_picker()
pump(0.6)
tops = [w for w in root.winfo_children()
        if isinstance(w, tk.Toplevel) and str(w) not in before]
if tops:
    gal = max(tops, key=lambda w: w.winfo_width() * w.winfo_height())
    shot(gal, "themes_dark.png")
    gal.destroy()
pump(0.3)

# ---------- чипы тем в настройках (для verify_v1412) ----------
mp._open_settings()
pump(0.6)
tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
if tops:
    st = max(tops, key=lambda w: w.winfo_width() * w.winfo_height())
    chip = mp._settings_chips.get("garland")
    canv = None
    for c in st.winfo_children():
        if isinstance(c, tk.Frame):
            for g in c.winfo_children():
                if isinstance(g, tk.Canvas):
                    canv = g
    if chip is not None and canv is not None:
        target = chip.winfo_rooty() - st.winfo_rooty() - 60
        try:
            canv.yview_moveto(max(0.0, min(0.99, target / 1200.0)))
        except Exception:
            pass
        pump(0.3)
    shot(st, "settings_chips_v1412.png", to_tmp=True)
    st.destroy()
pump(0.3)

# ---------- мастер: шаг тем (v1.4.12 — покрашен СРАЗУ, тёмный) ----------
try:
    wroot = tk.Tk()
    W.SetupWizard(wroot, app_version="1.4.12")
    pump(0.8)
    shot(wroot, "wizard_theme.png")
    wroot.destroy()
    pump(0.2)
except Exception as e:
    print("wizard fail:", e)

for p, bak in baks.items():
    try:
        if bak is not None:
            open(p, "wb").write(bak)
        elif os.path.exists(p):
            os.remove(p)
    except Exception as e:
        print("restore:", p, e)
root.destroy()
print("DONE")
