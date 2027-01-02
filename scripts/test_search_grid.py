"""
v1.4.19: поиск видом «Обложки» (сетка карточек) + пустое состояние.

A. Статика: иконки grid/list в реестре, i18n-ключи, метод в исходнике.
B. UI: тумблер список<->сетка (pack-менеджеры, сохранение в конфиг),
   построение карточек из выдачи, синхронизация выделения с деревом,
   двойной клик играет правильный индекс, загрузка обложек из локального
   файла (PIL-миниатюра -> PhotoImage в главном потоке), кэш миниатюр,
   раскладка по колонкам, устаревшее поколение не трогает новые карточки,
   пустое состояние (оверлей списка и строка сетки) гаснет при вводе.
C. Персистентность: конфиг с search_view=grid стартует сеткой.

Запуск: DISPLAY=:99 SDL_AUDIODRIVER=dummy python3 scripts/test_search_grid.py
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


def _write_cfg(view=None):
    cur = {"lang": "ru", "ui": {"theme": "dark"}, "cache_limit_mb": 500, "setup_done": True}
    if view:
        cur["ui"]["search_view"] = view
    with open(_cfg_path, "w", encoding="utf-8") as f:
        _json.dump(cur, f, ensure_ascii=False)


_write_cfg()

# ============================================================
# A. Статика
# ============================================================
print("--- A: статика ---")
import icons
from icons import _VEC_DRAW
check("A1 иконка grid в реестре", "grid" in _VEC_DRAW)
check("A2 иконка list в реестре", "list" in _VEC_DRAW)
src = open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
check("A3 i18n: ключи вида поиска в main.py",
      all(f'"{k}"' in src for k in ("view_grid", "view_list", "search_empty_hint",
                                    "tooltip_view_grid")))
check("A4 метод загрузки обложек в исходнике", "_grid_load_covers" in src)

import main as M
from PIL import Image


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
M.messagebox.showerror = lambda *a, **k: None

ROOT = [None]


def pump(sec=0.4):
    r = ROOT[0]
    end = time.time() + sec
    while time.time() < end:
        r.update()
        time.sleep(0.02)


root = tk.Tk()
ROOT[0] = root
mp = M.LRed(root)
pump()

# ============================================================
# B. UI
# ============================================================
print("--- B: UI ---")
check("B1 дефолт: вид «Список»", mp._search_view == "list")
check("B2 тумблер вида существует", hasattr(mp, "view_btn"))
check("B3 список упакован, сетка скрыта",
      mp.search_list_frame.winfo_manager() == "pack"
      and mp.search_grid_frame.winfo_manager() == "")
# пустое состояние: оверлей списка с подсказкой
check("B4 пустое состояние: подсказка в списке",
      mp._list_empty.winfo_manager() == "place"
      and mp._list_empty.cget("text") == mp.t("search_empty_hint"),
      f'{mp._list_empty.winfo_manager()} {mp._list_empty.cget("text")!r}')
# печать гасит подсказку
mp.search_var.set("abc")
pump(0.2)
check("B5 ввод запроса гасит подсказку", mp._list_empty.winfo_manager() == "")
mp.search_var.set("")
mp.search_entry.insert(0, mp.t("search_placeholder"))
pump(0.2)

# выдача + переключение в сетку
tracks = [{"id": f"v{i}", "source": "youtube", "title": f"Песня {i}",
           "artist": f"Артист {i}", "duration": 120000, "duration_str": "2:00",
           "artwork_url": f"http://fake/{i}"} for i in range(6)]
mp._show_results(tracks, "Test")
pump(0.3)
check("B6 подсказка погасла при выдаче", mp._list_empty.winfo_manager() == "")
mp._toggle_search_view()
pump(0.5)
check("B7 тумблер: сетка показана, список скрыт",
      mp.search_grid_frame.winfo_manager() == "pack"
      and mp.search_list_frame.winfo_manager() == "")
check("B8 конфиг: search_view = grid",
      _json.load(open(_cfg_path, encoding="utf-8"))["ui"]["search_view"] == "grid")
check("B9 карточек построено 6", len(mp._grid_cards) == 6, str(len(mp._grid_cards)))
check("B10 дерево тоже содержит 6 строк (единая выдача)",
      len(mp.tree.get_children()) == 6)
titles = [c._title_lbl.cget("text") for c in mp._grid_cards.values()]
check("B11 подписи карточек = названия треков",
      titles == [t["title"] for t in tracks], str(titles))
check("B12 в сетке подсказки-оверлея нет",
      mp._grid_empty.winfo_manager() == "" or not mp._grid_cards)

# выделение карточки синхронизирует дерево
mp._grid_click(3)(None)
pump(0.2)
check("B13 клик по карточке 3: выделение сетки", mp._grid_sel == 3)
check("B14 клик по карточке 3: выделение дерева синхронизировано",
      len(mp.tree.selection()) == 1
      and str(mp.tree.item(mp.tree.selection()[0])["tags"][0]) == "3",
      str(mp.tree.selection()))
check("B15 обводка выбранной = fg_secondary",
      mp._grid_cards[3].cget("highlightbackground") == M.COLORS["fg_secondary"])

# двойной клик играет исходный индекс
played = []
mp.play_track = lambda idx, **k: played.append(idx)
mp._grid_play(3)
check("B16 двойной клик: играет индекс 3", played == [3], str(played))

# обложки из локальных файлов
_cover = os.path.join(tempfile.mkdtemp(), "c.png")
Image.new("RGB", (300, 300), (200, 80, 40)).save(_cover)
mp._resolve_cover_path = lambda tr: _cover
mp._rebuild_grid()
pump(1.0)
with_covers = sum(1 for c in mp._grid_cards.values() if str(c._cover.cget("image")))
check("B17 обложки загрузились в карточки", with_covers == 6, str(with_covers))
check("B18 кэш миниатюр заполнился", len(mp._grid_photos) >= 1, str(len(mp._grid_photos)))
check("B19placeholder-текст «♪» убран с обложки",
      all(str(c._cover.cget("text")) == "" for c in mp._grid_cards.values()))
_photo_sample = next(iter(mp._grid_photos.values()))

# раскладка: 3 колонки при ширине холста 500
mp._grid_canvas.winfo_width = lambda: 500
mp._grid_layout()
info3 = mp._grid_cards[3].grid_info()
check("B20 раскладка: при 500px карточка 3 во второй строке",
      int(info3["row"]) == 1 and int(info3["column"]) == 0, str(info3))

# устаревшее поколение не трогает новые карточки (новая выдача —
# без обложек, чтобы loader не заполнил карточку честным путём)
old_gen = mp._grid_gen
mp._resolve_cover_path = lambda tr: None
mp._grid_photos.clear()                 # и кэш миниатюр тоже честно пустой
mp._show_results(tracks[:2], "Test2")   # сетка перестроится (gen+1)
pump(0.3)
mp._grid_set_cover(0, _photo_sample, old_gen)   # должны проигнорировать
check("B21 устаревший gen не ставит обложку",
      str(mp._grid_cards[0]._cover.cget("text")) == "♪")
check("B22 после новой выдачи 2 карточки", len(mp._grid_cards) == 2)

# ПКМ по карточке: контекст меню + синхронизация
popups = []
mp.search_context.tk_popup = lambda x, y: popups.append((x, y))
mp.search_context.grab_release = lambda: None
ev = type("E", (), {"x_root": 10, "y_root": 20})()
mp._grid_context(1)(ev)
pump(0.2)
check("B23 ПКМ по карточке: меню открыто", len(popups) == 1)
check("B24 ПКМ: _ctx_last_track = трек 1",
      mp._ctx_last_track is mp.current_results[1])
check("B25 ПКМ: выделение дерева на строке 1",
      str(mp.tree.item(mp.tree.selection()[0])["tags"][0]) == "1")

# обратно в список
mp._toggle_search_view()
pump(0.3)
check("B26 тумблер назад: список показан",
      mp.search_list_frame.winfo_manager() == "pack"
      and mp.search_grid_frame.winfo_manager() == "")
check("B27 конфиг: search_view = list",
      _json.load(open(_cfg_path, encoding="utf-8"))["ui"]["search_view"] == "list")
check("B28 иконка тумблера показывает переход в сетку",
      mp.view_btn._vec_name == "grid", str(getattr(mp.view_btn, "_vec_name", None)))
root.destroy()

# ============================================================
# C. Персистентность: старт сеткой
# ============================================================
print("--- C: старт с сохранённой сеткой ---")
_write_cfg("grid")
root2 = tk.Tk()
ROOT[0] = root2
mp2 = M.LRed(root2)
pump()
check("C1 конфиг search_view=grid -> старт сеткой", mp2._search_view == "grid")
check("C2 сетка упакована на старте", mp2.search_grid_frame.winfo_manager() == "pack")
check("C3 иконка тумблера: переход в список", mp2.view_btn._vec_name == "list")
root2.destroy()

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
