"""
v1.4.18: удобные профили + кликабельная карточка трека.

A. derive_simple_palette (чистая логика, без UI): полный набор ключей,
   валидный hex, контраст производных на тёмной/светлой тройке, фолбэк
   мусорных аргументов, кламп mix_hex.
B. Карточка трека: клик по альбому/жанру запускает поиск (запрос в поле,
   вкладка Поиск), клик по артисту открывает профиль.
C. Окно профиля: кнопки «Играть всё»/«В перемешку», фильтр по названию
   (строки фильтруются, но теги хранят ИСХОДНЫЙ индекс — двойной клик
   играет тот трек, что виден), счётчик «N (M)».

Запуск: DISPLAY=:99 SDL_AUDIODRIVER=dummy python3 scripts/test_profiles_meta.py
"""
import json as _json
import os
import sys
import tempfile
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


import tkinter as tk

_cfg_path = os.path.join(PROJ, "config.json")
_cfg_backup = None
if os.path.exists(_cfg_path):
    _cfg_backup = tempfile.mktemp(suffix=".json")
    with open(_cfg_path, "rb") as f, open(_cfg_backup, "wb") as g:
        g.write(f.read())

_cur = {}
try:
    _cur = _json.load(open(_cfg_path, encoding="utf-8"))
except Exception:
    _cur = {}
_cur.setdefault("ui", {})["theme"] = "dark"
_cur["ui"].pop("custom_theme", None)
_cur["ui"].pop("wallpaper", None)
_cur["setup_done"] = True
with open(_cfg_path, "w", encoding="utf-8") as f:
    _json.dump(_cur, f, ensure_ascii=False)

import themes
from themes import REQUIRED_KEYS, validate_theme, mix_hex, derive_simple_palette

# ============================================================
# A. derive_simple_palette — чистая логика
# ============================================================
print("--- A: derive_simple_palette ---")
p = derive_simple_palette("#101820", "#e8f0f8", "#4db6e2")
check("A1 полный набор 24 ключей", set(p) == set(REQUIRED_KEYS))
check("A2 все значения — валидный hex",
      all(isinstance(v, str) and v.startswith("#") and len(v) == 7 for v in p.values()))
check("A3 тёмная тройка проходит валидатор контраста", validate_theme(p) == [],
      str(validate_theme(p)))
p2 = derive_simple_palette("#f7f7f8", "#1c1e22", "#ff5500")
check("A4 светлая тройка проходит валидатор", validate_theme(p2) == [], str(validate_theme(p2)))
check("A5 тройка передана как есть", (p["bg"], p["fg"], p["accent"]) ==
      ("#101820", "#e8f0f8", "#4db6e2"))
bad = derive_simple_palette("мусор", None, 42)
check("A6 мусорные аргументы -> значения Тёмной темы",
      bad["bg"] == themes.THEMES["dark"]["bg"] and bad["accent"] == themes.THEMES["dark"]["accent"])
check("A7 mix_hex: k=0 -> c1, k=1 -> c2",
      mix_hex("#000000", "#ffffff", 0) == "#000000"
      and mix_hex("#000000", "#ffffff", 1) == "#ffffff")
check("A8 mix_hex: k вне [0,1] клампится",
      mix_hex("#000000", "#ffffff", 9) == "#ffffff"
      and mix_hex("#000000", "#ffffff", -9) == "#000000")
# сложный случай: фон и текст близки по светлоте — приглушённый текст
# обязан упасть до чистого fg, иначе «контраст» warnings у всех пар
hard = derive_simple_palette("#3a3f45", "#4a5058", "#ff5500")
check("A9 сложная тройка: fg_secondary не светлее fg",
      hard["fg_secondary"] in ("#4a5058",) or
      themes.contrast_ratio(hard["fg_secondary"], "#3a3f45") >=
      themes.contrast_ratio("#4a5058", "#3a3f45") - 0.5)
check("A10 текст на акценте — чёрный или белый",
      p["accent_fg"] in ("#111111", "#ffffff"))
check("A11 светлый фон -> затемнённые бейджи light-темы",
      p2["accent_dz"] == themes.THEMES["light"]["accent_dz"])
check("A12 тёмный фон -> бейджи dark-темы",
      p["accent_dz"] == themes.THEMES["dark"]["accent_dz"])

# ============================================================
# Хост-приложение с фейками (как в test_custom_theme)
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


class FakeFav:
    def add(self, tr): return True
    def remove(self, i): return True
    def remove_by_track(self, tr): return True
    def get_all(self): return []
    def is_favorite(self, tr): return False


class FakeMeta:
    def fetch(self, *a, **k): return {}


import main as M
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
M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.askyesno = lambda *a, **k: False


def pump(sec=0.3):
    r = ROOT[0]
    end = time.time() + sec
    while time.time() < end:
        r.update()
        time.sleep(0.02)


ROOT = [None]
root = tk.Tk()
# НЕ прячем root: event_generate по кликам на лейблах доходит только до
# замапленных виджетов (транзиентные окна над скрытым root не маппятся)
ROOT[0] = root
mp = M.LRed(root)
pump()

# ============================================================
# B. Кликабельная карточка трека
# ============================================================
print("--- B: карточка трека ---")
meta = {"album": "OK Computer", "year": "1997", "tags": ["Alt Rock", "Britpop"]}
mp._apply_metadata(meta, with_cover=False)
check("B1 _meta_album_name сохранён", mp._meta_album_name == "OK Computer")
check("B2 _meta_genre_first = первый жанр", mp._meta_genre_first == "Alt Rock")
check("B3 альбом-лейбл с курсором hand2",
      str(mp.meta_album_label.cget("cursor")) == "hand2")

search_calls = []
_orig_do_search = mp.do_search
mp.do_search = lambda: search_calls.append(mp.search_var.get())
mp.meta_album_label.event_generate("<Button-1>", x=2, y=2)
pump(0.15)
check("B4 клик по альбому: запрос в поле поиска",
      mp.search_var.get() == "OK Computer", mp.search_var.get())
check("B5 клик по альбому: поиск запущен", len(search_calls) == 1
      and search_calls[0] == "OK Computer", str(search_calls))

mp.search_var.set("")
search_calls.clear()
mp.meta_genre_label.event_generate("<Button-1>", x=2, y=2)
pump(0.15)
check("B6 клик по жанру: поиск первого жанра",
      mp.search_var.get() == "Alt Rock" and len(search_calls) == 1,
      f"{mp.search_var.get()} {search_calls}")

profile_calls = []
mp._open_artist_profile = lambda tr: profile_calls.append(tr)
mp.player.current_track = {"source": "youtube", "artist": "Radiohead",
                           "artist_id": "UCx", "title": "Creep", "id": "v1"}
mp.artist_label.event_generate("<Button-1>", x=2, y=2)
pump(0.15)
check("B7 клик по артисту открывает профиль текущего трека",
      len(profile_calls) == 1 and profile_calls[0].get("artist") == "Radiohead")
# пустые поля — клик ничего не делает
mp._meta_album_name = ""
search_calls.clear()
mp.meta_album_label.event_generate("<Button-1>", x=2, y=2)
pump(0.15)
check("B8 клик по пустому альбому не запускает поиск", search_calls == [])

# ============================================================
# C. Окно профиля: кнопки, фильтр, честные индексы
# ============================================================
print("--- C: окно профиля ---")
TRACKS = [{"id": f"v{i}", "source": "youtube", "title": f"Song {i}",
           "artist": "Radiohead", "duration": 120000, "duration_str": "2:00"}
          for i in range(6)]
mp.artist_profiles.get_tracks = lambda track, limit=50: (list(TRACKS), None)
mp._open_artist_profile = M.LRed._open_artist_profile.__get__(mp)
mp._open_artist_profile({"source": "youtube", "artist": "Radiohead",
                         "artist_id": "UCx", "title": "Creep", "id": "v1"})
pump(0.6)
st = getattr(mp, "_artist_win", None)
check("C1 окно профиля открылось и треки загружены",
      st is not None and len(st.get("tracks") or []) == 6,
      str(len(st.get("tracks") or []) if st else 0))


def walk(w):
    for ch in w.winfo_children():
        yield ch
        yield from walk(ch)


win = st["window"] if st else None
_btns = [w for w in walk(win) if isinstance(w, tk.Button)] if win else []
_texts = [str(b.cget("text")) for b in _btns]
check("C2 кнопка «▶ Играть всё» есть", mp.t("artist_play_all") in _texts, str(_texts))
check("C3 кнопка «🔀 В перемешку» есть", mp.t("artist_shuffle") in _texts)
_entry = [w for w in walk(win) if isinstance(w, tk.Entry)] if win else []
check("C4 поле фильтра есть", len(_entry) >= 1)

played = []
mp.play_track = lambda idx, **k: played.append(idx)
mp._highlight_playing = lambda: None
_play_all = [b for b in _btns if str(b.cget("text")) == mp.t("artist_play_all")]
if _play_all:
    _play_all[0].invoke()
    pump(0.2)
    check("C5 «Играть всё»: очередь = список профиля, старт с 0",
          mp.current_results == TRACKS and played == [0],
          f"{len(mp.current_results)} {played}")
else:
    check("C5 «Играть всё»: кнопка не найдена", False)

played.clear()
_shuf = [b for b in _btns if str(b.cget("text")) == mp.t("artist_shuffle")]
if _shuf:
    _shuf[0].invoke()
    pump(0.2)
    check("C6 «В перемешку»: очередь — перестановка списка",
          sorted(t["id"] for t in mp.current_results) ==
          sorted(t["id"] for t in TRACKS) and played == [0])
else:
    check("C6 «В перемешку»: кнопка не найдена", False)

# фильтр: остаётся 1 строка, тег = исходный индекс
_var = _entry[0].cget("textvariable")
_entry[0].delete(0, tk.END)
_entry[0].insert(0, "Song 3")
pump(0.3)
tree = st["tree"]
rows = tree.get_children()
check("C7 фильтр «Song 3» оставил 1 строку", len(rows) == 1, str(len(rows)))
if rows:
    check("C8 тег отфильтрованной строки = исходный индекс 3",
          str(tree.item(rows[0])["tags"][0]) == "3", str(tree.item(rows[0])["tags"]))
    tree.selection_set(rows[0])
    played.clear()
    mp._artist_win_play()
    check("C9 двойной клик по отфильтрованной строке играет ИСХОДНЫЙ индекс",
          played == [3], str(played))

# счётчик показывает «N (M)» при фильтре
_labels = [str(w.cget("text")) for w in walk(win) if isinstance(w, tk.Label)]
check("C10 счётчик при фильтре показывает «6 треков (1)»",
      any("6" in t and "(1)" in t for t in _labels), str(_labels[:6]))

# очистка фильтра возвращает все строки
_entry[0].delete(0, tk.END)
pump(0.3)
check("C11 пустой фильтр возвращает все 6 строк",
      len(tree.get_children()) == 6, str(len(tree.get_children())))

# закрытие окна чистит состояние
win.destroy()
pump(0.2)
check("C12 после закрытия _artist_win = None", getattr(mp, "_artist_win", None) is None)

mp.do_search = _orig_do_search

# ============================================================
# D. Статические врата
# ============================================================
src = open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
check("D1 i18n: artist_play_all/artist_shuffle/artist_filter в main.py",
      all(f'"{k}"' in src for k in ("artist_play_all", "artist_shuffle", "artist_filter")))
check("D2 проводка: профиль вызывает dedup_by_title",
      "dedup_by_title" in open(os.path.join(PROJ, "artist_profile.py"),
                               encoding="utf-8").read())
wiz = open(os.path.join(PROJ, "wizard.py"), encoding="utf-8").read()
check("D3 мастер: язык первым в STEPS",
      wiz.index('("lang"') < wiz.index('("theme"') < wiz.index('("extra"'))
check("D4 мастер: простой режим редактора — строки есть",
      '"cust_quick"' in wiz and '"cust_advanced"' in wiz)

root.destroy()
if _cfg_backup and os.path.exists(_cfg_backup):
    with open(_cfg_backup, "rb") as f, open(_cfg_path, "wb") as g:
        g.write(f.read())
    os.remove(_cfg_backup)

print()
print("=" * 60)
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("Провалы:")
    for f in FAIL:
        print(" -", f)
sys.exit(1 if FAIL else 0)
