"""Скриншоты v1.4.5 для README — без сети, на фейковых данных, английский UI.

Генерирует docs/screenshots/: main_dark, main_cyber, lyrics_dark, recs_dark,
themes_dark, artist_dark, wizard_theme, playlists_dark, pl_dialog_dark
+ layout_default / layout_spotify / layout_nuclear (три вида интерфейса).

Запуск: DISPLAY=:98 SDL_AUDIODRIVER=dummy python3 scripts/shot_v145.py
Нюанс песочницы: Tk-9 core fonts отдают families() в lowercase-XLFD, поэтому
ui_family() падает в TkDefaultFont; фиксируем icons._UI_FAMILY = "DejaVu Sans".
"""
import os
import sys
import json
import time

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
os.chdir(MUSIC)
os.environ["SDL_AUDIODRIVER"] = "dummy"

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)

import icons
icons._UI_FAMILY = "DejaVu Sans"

import tkinter as tk
import main as M
import wizard as W
import lyrics as LY
from recommendations import RecommendationsFeed

# --- бэкапы пользовательских файлов ---
CFG = os.path.join(MUSIC, "config.json")
FAV = os.path.join(MUSIC, "favorites.json")
HIST = os.path.join(MUSIC, "history.json")
PL = os.path.join(MUSIC, "playlists.json")
PLBAK = PL + ".bak"
baks = {}
for p in (CFG, FAV, HIST, PL, PLBAK):
    baks[p] = open(p, "rb").read() if os.path.exists(p) else None


def write_cfg():
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump({"lang": "en", "ui": {"theme": "dark", "icon_mode": "plain"},
                   "volume": 72, "cache_limit_mb": 500, "setup_done": True,
                   "metadata": {"source": "off"}}, f)


for p in (FAV, HIST):
    with open(p, "w", encoding="utf-8") as f:
        f.write("[]")
write_cfg()

import requests
from soundcloud_api import SoundCloudAPI
from audius_api import AudiusAPI


def _sc_stub(self):
    self.client_id = None
    self.s = requests.Session()


def _au_stub(self):
    self._active_endpoint = None


SoundCloudAPI._init_client_id = _sc_stub
AudiusAPI._select_endpoint = _au_stub


class FakeAudioPlayer(M.AudioPlayer):
    def __init__(self):
        real = object.__new__(M.AudioPlayer)
        self.__dict__.update({k: v for k, v in real.__dict__.items()})
        self.current_track = None
        self.is_playing = True
        self.is_paused = False
        self.cache_dir = os.path.join(MUSIC, "cache", "audio")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.on_track_end = None
        self.volume = 0.72
        self.duration = 272.0

    def get_progress(self):
        return 42.7, 272.0

    def get_position(self):
        return 42.7

    def get_progress_str(self):
        return "0:42 / 4:32"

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


def shot(widget, name):
    widget.update_idletasks()
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    w_, h_ = widget.winfo_width(), widget.winfo_height()
    img = ImageGrab.grab(xdisplay=os.environ.get("DISPLAY", ":98"),
                         bbox=(x, y, x + w_, y + h_))
    img.save(os.path.join(OUT, name))
    print("shot:", name, img.size)


pump(0.5)

# ---------- демо-выдача поиска (8 источников) ----------
def trk(i, src, artist, title, dur_str):
    return {"id": f"demo{i}", "source": src, "title": title, "artist": artist,
            "artist_id": 555, "duration": 180000, "duration_str": dur_str,
            "artwork_url": ""}


results = [
    trk(1, "soundcloud", "Raphael Lake", "You Know It", "3:43"),
    trk(2, "youtube", "Aurora Skies", "Northern Lights (Official Video)", "4:05"),
    trk(3, "audius", "Nordlight", "Midnight Drive", "3:28"),
    trk(4, "hearthis", "DJ Volt", "Summer Nights (Club Remix)", "5:12"),
    trk(5, "bandcamp", "Vieta Cloud", "Paper Planes", "3:54"),
    trk(6, "ccmixter", "Snowflake", "City Rain (CC Mix)", "4:47"),
    trk(7, "deezer", "Lena Volna", "Морем быть", "3:31"),
    trk(8, "itunes", "Aaron Levy", "Golden Hour", "3:16"),
]
mp.current_results = results
lbl_map = M.SOURCE_LABELS
for i, t in enumerate(results, 1):
    heart = M.FA["fav_add"] if i <= 2 else M.FA["fav_remove"]
    mp.tree.insert("", tk.END, values=(i, t["artist"], t["title"],
                                       t["duration_str"],
                                       lbl_map.get(t["source"], "?"), heart))
mp.tree.selection_set(mp.tree.get_children()[0])
mp.current_track_idx = 0
mp.player.current_track = results[0]
mp._apply_metadata({"artist": "Raphael Lake", "title": "You Know It",
                    "album": "Demo Sessions", "genre": "Alt Rock",
                    "year": "2024"}, with_cover=False)
mp.track_label.configure(text="Raphael Lake — You Know It")
mp.artist_label.configure(text="SoundCloud · 4:32 · 0:42 / 4:32")
pump(0.6)
shot(root, "main_dark.png")

mp._set_theme("cyber")
pump(0.5)
shot(root, "main_cyber.png")
mp._set_theme("dark")
pump(0.4)

# ---------- панель текста песни ----------
try:
    mp._lyrics_maybe_fetch = lambda: None  # без сети: фетч не перетирает демо-текст
    mp._show_lyrics_panel()
    pump(0.5)
    demo_lines = [
        (0.0, "♪ Синие фонари ♪"),
        (4.5, "По шпалам ночь летит"),
        (9.0, "Вагон качает в такт"),
        (13.5, "И песня сама с собой"),
        (18.0, "Летит в обратный путь"),
        (22.5, "Синие фонари"),
        (27.0, "Провожают меня вдаль"),
        (31.5, "Станция — рассвет"),
        (36.0, "И утро догонит нас"),
    ]
    mp.lyrics_panel.set_result({"kind": LY.K_SYNCED, "source": "lrclib",
                                "lines": demo_lines, "plain": None})
    mp.lyrics_panel.update_position(14.0)
    pump(0.5)
    shot(root, "lyrics_dark.png")
finally:
    mp._hide_lyrics_panel()
    pump(0.3)

# ---------- лента рекомендаций ----------
class MyAU:
    def trending(self, genre=None, time_range="week", limit=20):
        return [
            trk(101, "audius", "Nordlight", "Midnight Drive", "3:28"),
            trk(102, "audius", "Vieta Cloud", "Paper Planes", "3:54"),
            trk(103, "audius", "Kaimo Air", "Neon Streets", "4:11"),
            trk(104, "audius", "Sunwave", "Первый снег", "3:37"),
            trk(105, "audius", "Lucid Drift", "Slow Motion", "4:52"),
            trk(106, "audius", "Mira Vale", "Тихий берег", "3:05"),
            trk(107, "audius", "Raphael Lake", "Golden Hour", "3:16"),
            trk(108, "audius", "Snowflake", "City Rain (CC Mix)", "4:47"),
        ][:limit]

    def underground(self, limit=10):
        return [trk(201, "audius", "Ilya Nox", "Без слов", "2:58"),
                trk(202, "audius", "Kotovasya", "Vibe 04", "3:22")][:limit]

    def search(self, q, limit=20):
        return []


class MySC:
    client_id = "demo"

    def get_related(self, track_id, limit=5):
        return [trk(301, "soundcloud", "Aaron Levy", "Golden Hour (Live)", "4:02"),
                trk(302, "soundcloud", "Vieta Cloud", "Paper Planes (Acoustic)", "3:41")][:limit]


mp.fav_mgr.add(trk(1, "soundcloud", "Raphael Lake", "You Know It", "3:43"))
mp.rec_feed = RecommendationsFeed(au_api=MyAU(), sc_api=MySC())
mp._feed_loaded = False
mp._feed_seq = 0
mp._feed_refreshing = False
mp.notebook.select(2)
mp._on_tab_changed()
pump(1.2)
shot(root, "recs_dark.png")
mp.notebook.select(0)
pump(0.3)

# ---------- галерея тем ----------
before = set(map(str, root.winfo_children()))
mp._open_theme_picker()
pump(0.5)
tops = [w for w in root.winfo_children()
        if isinstance(w, tk.Toplevel) and str(w) not in before]
if tops:
    gal = max(tops, key=lambda w: w.winfo_width() * w.winfo_height())
    shot(gal, "themes_dark.png")
    gal.destroy()
else:
    shot(root, "themes_dark.png")
pump(0.3)

# ---------- профиль артиста ----------
class ShotProfiles:
    def __init__(self):
        self.tracks = [
            {"id": str(i), "source": "soundcloud", "title": t,
             "artist": "Raphael Lake", "artist_id": 555,
             "duration": 171000 + i * 7000,
             "duration_str": f"{2 + (i // 2)}:{10 + i % 50:02d}", "artwork_url": ""}
            for i, t in enumerate([
                "In The Wild (Official Lyric Video)",
                "Y.O.U. (Official Visualizer)",
                "You Make Me (Official Lyric Video)",
                "Ready", "Vertigo", "Vertigo Lyrics",
                "Golden Hour (feat. Aaron Levy)",
                "All That Is You",
            ])
        ]

    def is_supported(self, track):
        return True

    def get_tracks(self, track, limit=50):
        return list(self.tracks[:limit]), None


mp.artist_profiles = ShotProfiles()
win = mp._open_artist_profile(results[0])
pump(1.0)
shot(win, "artist_dark.png")
win.destroy()
pump(0.3)

# ---------- вкладка Плейлисты + диалог импорта + подбор ----------
PL_JSON = os.path.join(MUSIC, "playlists.json")
try:
    pid = mp.pl_mgr.create("Rock Classics 2025", [
        {"artist": "Daft Punk", "title": "Get Lucky", "duration": 249000, "duration_str": "4:09"},
        {"artist": "Skillet", "title": "Monster", "duration": 192000, "duration_str": "3:12"},
        {"artist": "The Weeknd", "title": "Blinding Lights", "duration": 200000, "duration_str": "3:20"},
        {"artist": "Imagine Dragons", "title": "Bones", "duration": 166000, "duration_str": "2:46"},
        {"artist": "Måneskin", "title": "Zitti e buoni", "duration": 194000, "duration_str": "3:14"},
    ], source="spotify", source_url="https://open.spotify.com/playlist/37i9dQZF1DX0XUsuxWHRQd")
    mp._pl_selected_id = pid
    mp.refresh_playlists()
    mp.notebook.select(3)
    pump(0.3)

    mp._open_pl_import_dialog()
    pump(0.4)
    shot(root, "pl_dialog_dark.png")
    for w in root.winfo_children():
        if isinstance(w, tk.Toplevel):
            w.destroy()
    mp._dialog_themed = []
    pump(0.2)

    class FakeYT:
        FOUND = {
            "Get Lucky": {"id": "yt1", "source": "youtube",
                          "title": "Daft Punk - Get Lucky (Official Audio)",
                          "artist": "Daft Punk", "url": "https://youtu.be/1",
                          "duration": 249000, "duration_str": "4:09", "artwork_url": ""},
            "Monster": {"id": "yt2", "source": "youtube", "title": "Skillet - Monster",
                        "artist": "Skillet", "url": "https://youtu.be/2",
                        "duration": 192000, "duration_str": "3:12", "artwork_url": ""},
            "Blinding Lights": {"id": "yt3", "source": "youtube",
                                "title": "The Weeknd - Blinding Lights",
                                "artist": "The Weeknd", "url": "https://youtu.be/3",
                                "duration": 200000, "duration_str": "3:20", "artwork_url": ""},
        }

        def search(self, q, limit=5):
            for k, v in self.FOUND.items():
                if k.lower() in q.lower():
                    return [v]
            return []

        def download_track(self, url, output_path, **kw):
            return None

    mp.yt_api = FakeYT()
    mp._pl_toggle_match()
    deadline = time.time() + 15
    while mp._pl_matching and time.time() < deadline:
        root.update()
        time.sleep(0.05)
    pump(0.5)
    shot(root, "playlists_dark.png")
    mp.pl_mgr.delete(pid)
    mp.notebook.select(0)
    pump(0.3)
except Exception as e:
    print("playlists part failed:", e)

# ---------- три вида интерфейса ----------
try:
    mp.notebook.select(0)
    mp._apply_interface("default", save=False)
    pump(0.6)
    shot(root, "layout_default.png")
    mp._apply_interface("spotify", save=False)
    pump(0.6)
    shot(root, "layout_spotify.png")
    mp._apply_interface("nuclear", save=False)
    pump(0.6)
    shot(root, "layout_nuclear.png")
    mp._apply_interface("default", save=False)
    pump(0.3)
except Exception as e:
    print("layouts part failed:", e)

# ---------- мастер первого запуска ----------
try:
    wroot = tk.Tk()
    wroot.geometry("780x500+80+80")
    W.SetupWizard(wroot, app_version="1.4.5")
    pump(0.8)
    shot(wroot, "wizard_theme.png")
    wroot.destroy()
    pump(0.2)
except Exception as e:
    print("wizard fail:", e)

# --- восстановление пользовательских файлов ---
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
