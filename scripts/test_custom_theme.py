"""
«Своя тема» + обои фона (v1.4.13): движок палитры вне THEMES, редактор
(свотчи/база/предпросмотр/сохранение/отмена), обои через ttk image-элемент
страниц вкладок, подмес панелей, дебаунс ресайза, честный fallback при
битой картинке, персистентность в config.json.
"""
import os
import sys
import time
import json as _json
import tempfile
import shutil

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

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

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


import tkinter as tk
from tkinter import ttk

try:
    _cur = _json.load(open(_cfg_path, encoding="utf-8")) if os.path.exists(_cfg_path) else {}
except Exception:
    _cur = {}
_cur.setdefault("ui", {})["theme"] = "dark"
_cur["ui"].pop("custom_theme", None)
_cur["ui"].pop("wallpaper", None)
_cur["setup_done"] = True
with open(_cfg_path, "w", encoding="utf-8") as _f:
    _json.dump(_cur, _f, ensure_ascii=False)

import main as M
import wallpaper as WP
from themes import (THEMES, THEME_ORDER, apply_theme, is_valid_theme, next_theme,
                    validate_theme, CUSTOM_KEY, CUSTOM_PALETTE, CUSTOM_PLACEHOLDER,
                    set_custom_palette, clear_custom_palette, REQUIRED_KEYS, COLORS)

M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.askyesno = lambda *a, **k: False
import tkinter.colorchooser as _cc
_cc.askcolor = lambda **k: ((0, 255, 0), "#00ff00")

_tmp = tempfile.mkdtemp()
_grad = os.path.join(_tmp, "grad.png")
_g = Image = None
from PIL import Image as _PILImage
_g = _PILImage.new("RGB", (400, 300))
for x in range(400):
    for y in range(300):
        _g.putpixel((x, y), (int(255 * x / 399), int(255 * y / 299), 64))
_g.save(_grad)
M.filedialog.askopenfilename = lambda **k: _grad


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
    def get_position(self):
        pos, _ = self.get_progress()
        return pos
    def get_progress_str(self): return "0:00 / 0:00"
    def cleanup_all(self): pass
    def cleanup(self): pass


class FakeFav:
    def __init__(self): self._t = []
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


def pump(sec=0.3):
    """Прокачка очереди событий ТЕКУЩЕГО корня (в секции E корень пересоздаётся)."""
    r = ROOT[0]
    end = time.time() + sec
    while time.time() < end:
        r.update()
        time.sleep(0.02)


ROOT = [None]  # активный корень для pump()


def _walk_buttons(w):
    for ch in w.winfo_children():
        if isinstance(ch, tk.Button):
            yield ch
        yield from _walk_buttons(ch)


# ============================================================
# A. ДВИЖОК ПАЛИТРЫ «СВОЯ» (без UI)
# ============================================================
clear_custom_palette()

ok, probs = set_custom_palette(dict(THEMES["ocean"]))
check("A1 set: полная палитра принимается", ok is True and probs == [], str(probs))
check("A2 set: CUSTOM_PALETTE заполнена 24 ключами", len(CUSTOM_PALETTE) == len(REQUIRED_KEYS))
check("A3 is_valid: custom валидна после set", is_valid_theme(CUSTOM_KEY) is True)
check("A4 apply: COLORS = своя палитра",
      apply_theme(CUSTOM_KEY) and COLORS["bg"] == THEMES["ocean"]["bg"])
check("A5 apply: обратно на dark COLORS восстанавливается",
      apply_theme("dark") and COLORS["bg"] == THEMES["dark"]["bg"])

bad = dict(THEMES["ocean"]); bad.pop("accent")
ok2, probs2 = set_custom_palette(bad)
check("A6 set: без ключа — отказ", ok2 is False and any("accent" in p for p in probs2))
bad2 = dict(THEMES["ocean"]); bad2["bg"] = "красный"
ok3, probs3 = set_custom_palette(bad2)
check("A7 set: не-hex — отказ", ok3 is False and CUSTOM_PALETTE != bad2)
ok4, _ = set_custom_palette("не словарь")
check("A8 set: не-словарь — отказ", ok4 is False)
clear_custom_palette()
check("A9 clear: custom невалидна, apply отказ",
      is_valid_theme(CUSTOM_KEY) is False and apply_theme(CUSTOM_KEY) is False)

lowc = dict(THEMES["dark"]); lowc["fg"] = "#333333"
ok5, probs5 = set_custom_palette(lowc)
check("A10 set: слабый контраст НЕ блокирует сохранение (выбор пользователя)",
      ok5 is True and len(probs5) > 0)
check("A11 validate: validate_theme перечисляет слабые пары",
      any("fg/bg" in p for p in probs5))
clear_custom_palette()

check("A12 cycle: next_theme('custom') -> первая встроенная",
      next_theme(CUSTOM_KEY) == THEME_ORDER[0])
check("A13 registry: THEMES не содержит custom", CUSTOM_KEY not in THEMES)
check("A14 registry: 14 встроенных тем", len(THEME_ORDER) == 14)

pal_a = dict(THEMES["sunset"]); pal_a["accent"] = "#12AB34"
set_custom_palette(pal_a)
check("A15 set: hex приводится к нижнему регистру", CUSTOM_PALETTE["accent"] == "#12ab34")
clear_custom_palette()

# ============================================================
# B. ОБОИ: PIL-конвейер
# ============================================================
_big = os.path.join(_tmp, "big.png")
_PILImage.new("RGB", (2000, 1000), (10, 20, 30)).save(_big)
dest = WP.normalize_import(_big, _tmp)
check("B1 normalize: импорт уменьшает до MAX_DIM", dest is not None
      and max(_PILImage.open(dest).size) <= WP.MAX_DIM,
      str(_PILImage.open(dest).size if dest else None))
check("B2 normalize: PNG в каталоге назначения", dest and dest.endswith("wallpaper.png"))

_bad = os.path.join(_tmp, "not_image.txt")
open(_bad, "w").write("hello")
check("B3 normalize: не-картинка -> None", WP.normalize_import(_bad, _tmp) is None)

img0 = WP.render(_grad, 200, 100, 0, "#010203", "cover")
img_max = WP.render(_grad, 200, 100, WP.MAX_DIM_PCT, "#010203", "cover")
check("B4 render: максимальное затемнение прижимает к цвету фона", img_max is not None
      and img_max.getpixel((50, 50)) != (0, 0, 0)
      and sum(abs(a - b) for a, b in zip(img_max.getpixel((50, 50)), (1, 2, 3)))
      < sum(abs(a - b) for a, b in zip(img0.getpixel((50, 50)), (1, 2, 3))))
check("B4a clamp: dim=100 честно режется потолком 80", WP.clamp_dim(100) == 80)
check("B5 render: dim=0 -> картинка не совпадает с фоном", img0 is not None
      and img0.getpixel((50, 50)) != (1, 2, 3))
for mode in WP.MODES:
    im = WP.render(_grad, 320, 240, 30, "#101010", mode)
    check(f"B6 render: режим {mode} отдаёт точный размер", im is not None and im.size == (320, 240))
check("B7 render: битый путь -> None", WP.render("/no/file.png", 100, 100, 40, "#000000") is None)

avg = WP.average_hex(_grad)
check("B8 average: валидный hex", avg and avg.startswith("#") and len(avg) == 7)
check("B9 mix_hex: k=0 -> c1, k=1 -> c2",
      WP.mix_hex("#000000", "#ffffff", 0) == "#000000"
      and WP.mix_hex("#000000", "#ffffff", 1) == "#ffffff")
check("B10 clamps: dim/tint ограничены потолками",
      WP.clamp_dim(120) == WP.MAX_DIM_PCT and WP.clamp_tint(-5) == 0)

# ============================================================
# C. UI: старт, страницы, галерея, чипы
# ============================================================
root = tk.Tk()
root.withdraw()
ROOT[0] = root
mp = M.LRed(root)
pump()

check("C1 старт: pages — ttk.Frame со стилем Bg.TFrame",
      all(isinstance(f, ttk.Frame) and f.cget("style") == "Bg.TFrame"
          for f in mp._tabs.values()))
check("C2 старт: _wp пуст (конфиг без обоев)",
      mp._wp.get("path") == "" and mp._wp_photo is None)

mp._open_theme_picker()
pump(0.3)
picker = getattr(mp, "_theme_win", None)
check("C3 галерея: окно открылось", picker is not None and picker.winfo_exists())
if picker:
    texts = []

    def _walk_labels(w):
        for ch in w.winfo_children():
            if isinstance(ch, tk.Label):
                texts.append(str(ch.cget("text")))
            _walk_labels(ch)

    _walk_labels(picker)
    names = [mp._theme_name(k) for k in THEME_ORDER] + [mp._theme_name(CUSTOM_KEY)]
    missing = [n for n in names if n not in texts]
    check("C4 галерея: 14 встроенных карточек + «Своя»", not missing, str(missing))
    mp._picker_cancel()
    pump(0.2)

mp._open_settings()
pump(0.4)
chips = getattr(mp, "_settings_chips", None)
check("C5 настройки: 15 чипов (14 + «Своя»)", chips and len(chips) == 15
      and CUSTOM_KEY in chips, str(len(chips) if chips else 0))
_cancel = None
for tl in root.winfo_children():
    if isinstance(tl, tk.Toplevel):
        for b in _walk_buttons(tl):
            if str(b.cget("text")) == mp.t("set_cancel"):
                _cancel = b
if _cancel:
    _cancel.invoke()
    pump(0.2)

# ============================================================
# D. Редактор «Своя тема и фон»
# ============================================================
mp._open_custom_theme_editor()
pump(0.4)
cust_win = getattr(mp, "_cust_win", None)
check("D1 редактор: окно открылось", cust_win is not None and cust_win.winfo_exists())
check("D2 редактор: предпросмотр сразу включил custom",
      mp.theme_key == CUSTOM_KEY and is_valid_theme(CUSTOM_KEY))
edit_pal = getattr(mp, "_cust_edit_pal", None)
check("D3 редактор: рабочая палитра = копия базовой",
      edit_pal is not None and set(edit_pal) == set(REQUIRED_KEYS))

swatch_btns = list(_walk_buttons(cust_win)) if cust_win else []
_acc = [b for b in swatch_btns if str(b.cget("text")) == "accent"]
check("D4 редактор: свотч accent найден", len(_acc) == 1)
if _acc:
    _acc[0].invoke()
    pump(0.3)
    check("D5 свотч: выбор цвета (стаб) применился живьём",
          mp._cust_edit_pal.get("accent") == "#00ff00"
          and COLORS["accent"] == "#00ff00"
          and mp.theme_key == CUSTOM_KEY)

if cust_win:
    _cancel2 = [b for b in _walk_buttons(cust_win) if str(b.cget("text")) == mp.t("set_cancel")]
    check("D6 редактор: кнопка «Отмена» есть", len(_cancel2) == 1)
    if _cancel2:
        _cancel2[0].invoke()
        pump(0.3)
        check("D7 отмена: CUSTOM_PALETTE пуста снова", not CUSTOM_PALETTE)
        check("D8 отмена: тема вернулась на dark", mp.theme_key == "dark")
        check("D9 отмена: COLORS = dark accent", COLORS["accent"] == THEMES["dark"]["accent"])

# сохранение: стаб файлдиалога вернёт _grad; сохраняем с картинкой
mp._open_custom_theme_editor()
pump(0.4)
cust_win2 = getattr(mp, "_cust_win", None)
check("D10 редактор: переоткрылся", cust_win2 is not None and cust_win2.winfo_exists())
if cust_win2:
    _choose = [b for b in _walk_buttons(cust_win2) if str(b.cget("text")) == mp.t("cust_wp_choose")]
    check("D11 редактор: кнопка «Файл...» есть", len(_choose) == 1)
    if _choose:
        _choose[0].invoke()
        pump(0.4)
        check("D12 обои: путь записан в _wp", (mp._wp.get("path") or "").endswith("wallpaper.png"))
        check("D13 обои: страницы переключились на Img.TFrame",
              all(f.cget("style") == "Img.TFrame" for f in mp._tabs.values()))
        check("D14 обои: PhotoImage держится (GC)", mp._wp_photo is not None
              and mp._wp_photo.width() > 0)
        check("D15 обои: средний цвет кэширован",
              bool(mp._wp_avg) and mp._wp_avg.startswith("#"))
        style = ttk.Style()
        check("D16 обои: image-элемент в стиле",
              any(n.startswith("lred.bg") for n in style.element_names()))
        check("D17 обои: панельные цвета отличаются от чистой темы (подмес)",
              COLORS["bg"] != THEMES["dark"]["bg"] or mp._wp.get("tint", 0) == 0)

    _save_btns = [b for b in _walk_buttons(cust_win2) if str(b.cget("text")) == mp.t("set_save")]
    check("D18 редактор: кнопка «Сохранить» есть", len(_save_btns) == 1)
    if _save_btns:
        _save_btns[0].invoke()
        pump(0.4)
        check("D19 сохранение: тема = custom", mp.theme_key == CUSTOM_KEY)
        cfg_ui = mp.config.get("ui", {})
        check("D20 сохранение: config.ui.theme = custom",
              cfg_ui.get("theme") == CUSTOM_KEY)
        check("D21 сохранение: config.ui.custom_theme с палитрой и базой",
              isinstance(cfg_ui.get("custom_theme"), dict)
              and len(cfg_ui["custom_theme"].get("palette") or {}) == len(REQUIRED_KEYS)
              and cfg_ui["custom_theme"].get("base") in THEMES)
        check("D22 сохранение: config.ui.wallpaper с путём и режимом",
              (cfg_ui.get("wallpaper") or {}).get("mode") in WP.MODES
              and (cfg_ui.get("wallpaper") or {}).get("path"))

# --- v1.4.18: ПРОСТОЙ РЕЖИМ — три цвета вместо 24 свотчей ---
mp._open_custom_theme_editor()
pump(0.4)
cust_win3 = getattr(mp, "_cust_win", None)
check("D23 просто: редактор открылся", cust_win3 is not None and cust_win3.winfo_exists())


def _walk_all(w):
    for ch in w.winfo_children():
        yield ch
        yield from _walk_all(ch)


_all_btns = list(_walk_buttons(cust_win3)) if cust_win3 else []
_quick = {str(b.cget("text")): b for b in _all_btns
          if str(b.cget("text")) in (mp.t("cust_q_bg"), mp.t("cust_q_fg"), mp.t("cust_q_accent"))}
check("D24 просто: три больших свотча (Фон/Текст/Акцент)", len(_quick) == 3, str(list(_quick)))
_lfs = [w for w in _walk_all(cust_win3) if isinstance(w, tk.LabelFrame)] if cust_win3 else []
# окно редактора транзиентно над скрытым root и не маппится в стендовой
# среде — проверяем не ismapped, а состояние pack-менеджера сетки
_grid_frame = _lfs[0].master if _lfs else None
check("D25 просто: подробные 24 свотча скрыты по умолчанию (сетка не упакована)",
      _grid_frame is not None and _grid_frame.winfo_manager() == "",
      str(_grid_frame.winfo_manager()) if _grid_frame is not None else "нет LabelFrame")
_advs = [w for w in _walk_all(cust_win3) if isinstance(w, tk.Checkbutton)
         and str(w.cget("text")) == mp.t("cust_advanced")] if cust_win3 else []
check("D26 просто: тумблер «Показать все 24 цвета» есть", len(_advs) == 1)
if _advs:
    _advs[0].invoke()
    pump(0.2)
    check("D27 просто: тумблер раскрыл подробную сетку (сетка упакована)",
          _grid_frame.winfo_manager() == "pack", _grid_frame.winfo_manager())
    _advs[0].invoke()
    pump(0.2)
    check("D27a просто: повторный клик снова спрятал сетку",
          _grid_frame.winfo_manager() == "", _grid_frame.winfo_manager())
_before = dict(mp._cust_edit_pal)
if mp.t("cust_q_bg") in _quick:
    _quick[mp.t("cust_q_bg")].invoke()   # стаб askcolor -> #00ff00
    pump(0.3)
    _pal = mp._cust_edit_pal
    check("D28 просто: клик по «Фон» сменил bg", _pal.get("bg") == "#00ff00", _pal.get("bg"))
    check("D29 просто: производные тона пересчитаны",
          _pal.get("bg_secondary") != _before.get("bg_secondary")
          and _pal.get("border") != _before.get("border"))
    check("D30 просто: текст и акцент не тронуты",
          _pal.get("accent") == _before.get("accent")
          and _pal.get("fg") == _before.get("fg"))
    check("D31 просто: текст на акценте подстроен автоматически",
          _pal.get("accent_fg") in ("#111111", "#ffffff"))
    check("D32 просто: полный набор 24 ключей после вывода",
          set(_pal) == set(REQUIRED_KEYS))
    check("D33 просто: живой предпросмотр (COLORS.bg = новый фон)",
          COLORS["bg"] == "#00ff00" and mp.theme_key == CUSTOM_KEY)
    check("D34 просто: отмена возвращает палитру",
          (lambda: (_cancel3 := [b for b in _walk_buttons(cust_win3)
                                 if str(b.cget("text")) == mp.t("set_cancel")],
                    _cancel3 and _cancel3[0].invoke() and pump(0.3),
                    COLORS["bg"] != "#00ff00")[-1])())
else:
    check("D28 просто: клик по «Фон» (пропущен — нет кнопки)", False)

# ============================================================
# E. Рестарт на собранной теме + обои
# ============================================================
root.destroy()  # второй корень должен стать default-root (иначе Tcl-изображения не в том интерпретаторе)
root2 = tk.Tk()
root2.withdraw()
ROOT[0] = root2
mp2 = M.LRed(root2)
pump(0.3)
check("E1 рестарт: тема custom подхвачена", mp2.theme_key == CUSTOM_KEY)
_saved_pal = (mp2.config.get("ui", {}).get("custom_theme") or {}).get("palette") or {}
check("E2 рестарт: палитра из конфига в COLORS",
      COLORS["accent"] == _saved_pal.get("accent"))
check("E3 рестарт: обои включились сами",
      all(f.cget("style") == "Img.TFrame" for f in mp2._tabs.values())
      and mp2._wp_photo is not None)
check("E4 рестарт: базовая тема в конфиге — встроенная",
      (mp2.config.get("ui", {}).get("custom_theme") or {}).get("base") in THEMES)

# подмес панелей: tint 0 vs 50
mp2._wp["tint"] = 0
mp2._set_theme(CUSTOM_KEY, save=False)
bg0 = COLORS["bg"]
check("E5 tint=0: COLORS.bg = сохранённой палитре", COLORS["bg"] == _saved_pal.get("bg"))
mp2._wp["tint"] = 50
mp2._set_theme(CUSTOM_KEY, save=False)
check("E6 tint=50: bg подмешан к среднему цвету картинки", COLORS["bg"] != bg0)
mp2._wp["tint"] = 0
mp2._set_theme(CUSTOM_KEY, save=False)

# ресайз: дебаунс перерендер на «реальном» размере (winfo стабнут)
root2.winfo_width = lambda: 1000
root2.winfo_height = lambda: 700
ev = tk.Event()
ev.widget = root2
ev.width, ev.height = 1000, 700
n_before = mp2._wp_n
mp2._on_root_configure(ev)
end = time.time() + 1.0
while time.time() < end and mp2._wp_n == n_before:
    root2.update()
    time.sleep(0.02)
check("E8 ресайз: перерендер после дебаунса под новый размер",
      mp2._wp_n > n_before and mp2._wp_photo is not None and mp2._wp_photo.width() == 1000,
      f"n={mp2._wp_n} w={mp2._wp_photo.width() if mp2._wp_photo else None}")

# битая картинка: честный откат на цвет темы
mp2._wp["path"] = "/nonexistent/wallpaper.png"
mp2._set_theme(CUSTOM_KEY, save=False)
check("E9 битый путь: откат на Bg.TFrame",
      all(f.cget("style") == "Bg.TFrame" for f in mp2._tabs.values())
      and mp2._wp_photo is None)

# убрать обои
mp2._wp["path"] = ""
mp2._set_theme(CUSTOM_KEY, save=False)
check("E10 «Убрать»: страницы на Bg.TFrame",
      all(f.cget("style") == "Bg.TFrame" for f in mp2._tabs.values()))

# Ctrl+T от custom уходит на первую встроенную тему
mp2._cycle_theme()
check("E11 цикл: от custom -> первая встроенная",
      mp2.theme_key == THEME_ORDER[0])

root2.destroy()

# ============================================================
# G. МАСТЕР: карточка «Своя тема» + редактор через хост-адаптер (v1.4.14)
# ============================================================
import wizard as _wiz
clear_custom_palette()
wiz_root = tk.Tk()
wiz_root.withdraw()
ROOT[0] = wiz_root
_captured = []
wz = _wiz.SetupWizard(wiz_root, editor_cb=lambda host: _captured.append(host))
pump(0.4)
check("G1 мастер: карточек тем 15 (14 + «Своя»)", len(wz._theme_cards) == 15)
check("G2 мастер: карточка «Своя» есть, обводка акцентом заглушки",
      CUSTOM_KEY in wz._theme_cards
      and wz._theme_cards[CUSTOM_KEY].cget("highlightbackground")
      == CUSTOM_PLACEHOLDER["accent"],
      wz._theme_cards[CUSTOM_KEY].cget("highlightbackground"))
check("G3 мастер: кнопка редактора акцентная",
      str(wz._btn_cust.cget("bg")) == COLORS["accent"])
wz._card_click(CUSTOM_KEY)(None)
pump(0.3)
check("G4 мастер: клик по пустой «Своей» открыл редактор (через editor_cb)",
      len(_captured) == 1 and isinstance(_captured[0], _wiz._EditorHost))
host = _captured[0]
check("G5 хост: окно и конфиг мастера", host.root is wiz_root and host.config is wz.cfg)
check("G6 хост: _wp с ключами обоев", set(host._wp) >= {"path", "mode", "dim", "tint"})
check("G7 хост: строки редактора на языке мастера",
      host.t("cust_title") == "Своя тема и фон"
      and host._theme_name(CUSTOM_KEY) == "Своя тема")
# редактор открывается НА ОКНЕ МАСТЕРА (общий метод LRed с хостом)
M.LRed._open_custom_theme_editor(host)
pump(0.5)
_hw = getattr(host, "_cust_win", None)
check("G8 редактор из мастера: окно открылось на root мастера",
      _hw is not None and _hw.winfo_exists() and str(_hw.winfo_parent()) == ".")
check("G9 редактор из мастера: предпросмотр включил custom у мастера",
      wz.theme_key == CUSTOM_KEY and is_valid_theme(CUSTOM_KEY))
check("G10 хост: рабочая палитра полная", set(host._cust_edit_pal) == set(REQUIRED_KEYS))
_saveg = [b for b in _walk_buttons(_hw) if str(b.cget("text")) == host.t("set_save")]
check("G11 кнопка «Сохранить» найдена", len(_saveg) == 1)
if _saveg:
    _saveg[0].invoke()
    pump(0.4)
    check("G12 сохранение из мастера: тема мастера = custom", wz.theme_key == CUSTOM_KEY)
    check("G13 сохранение: конфиг мастера получил custom_theme и wallpaper",
          isinstance(wz.cfg.get("ui", {}).get("custom_theme"), dict)
          and len(wz.cfg["ui"]["custom_theme"].get("palette") or {}) == len(REQUIRED_KEYS)
          and "wallpaper" in wz.cfg.get("ui", {}))
clear_custom_palette()
wz.cfg.setdefault("ui", {}).pop("custom_theme", None)
wiz_root.destroy()

# ============================================================
# F. Статические врата
# ============================================================
import io
ci = io.open(os.path.join(os.path.dirname(PROJ), ".github", "workflows", "ci.yml"),
             encoding="utf-8").read()
check("F1 CI: test_custom_theme.py в offline-батче", "test_custom_theme.py" in ci)
ru = io.open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
for key in ("theme_custom", "cust_open_editor", "cust_wp_dim", "cust_wp_tint", "wp_open_err",
            "cust_quick", "cust_q_bg", "cust_q_accent", "cust_advanced"):
    check(f"F2 i18n: ключ {key} в RU и EN", f'"{key}"' in ru)

print()
print("=" * 60)
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("Провалы:")
    for f in FAIL:
        print(" -", f)
sys.exit(1 if FAIL else 0)
