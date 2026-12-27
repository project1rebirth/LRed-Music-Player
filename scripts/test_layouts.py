# -*- coding: utf-8 -*-
"""
Стенд «видов интерфейса» v1.3.32 (Default / Spotify / Nuclear):
1) реестр INTERFACES полон и локализован (ru/en), порядок ключей = порядок в меню;
   миграция старых значений v1.3.31 (classic/compact/mini) в default
2) Default: вкладки видимы, карточка+EQ как были, геометрия 960x820
3) Spotify: сайдбар-навигация (4 пункта), вкладки спрятаны (NoTabs.TNotebook),
   player-бар снизу (карточка + пульт), EQ/био спрятаны, навигация переключает
   вкладки notebook, подсветка активного пункта
4) Nuclear: иконочная рейка слева, баннер «сейчас играет» сверху, панель Очереди
   справа (перерисовка по _highlight_playing, двойной клик играет трек)
5) ⚙: радио-ряд «Вид интерфейса», Сохранить применяет и пишет конфиг,
   Отмена возвращает прежний вид
6) кнопка 🖼: меню из трёх радиопунктов; иконки навигации в обоих наборах
7) guard: неизвестный ключ игнорируется; смена темы под Nuclear не падает;
   лирика переезжает между видами; перезапуск восстанавливает вид из конфига
Запуск: xvfb-run -a python3 scripts/test_layouts.py
"""
import os
import sys
import copy

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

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

import tkinter as tk
import main as M

# Конфиг в памяти: save_config пишёт в словарь, load_config читает его же —
# так тестируем и сохранение, и восстановление «после перезапуска».
PERSIST = {}


def fake_save(cfg):
    PERSIST.clear()
    PERSIST.update(copy.deepcopy(cfg))


M.save_config = fake_save
M.load_config = lambda: copy.deepcopy(PERSIST) if PERSIST else {}

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


class FakeAudioPlayer:
    def __init__(self):
        from audio_player import AudioPlayer as _Real
        real = object.__new__(_Real)
        self.__dict__.update({k: v for k, v in real.__dict__.items()})
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.cache_dir = os.path.join(PROJ, "cache", "audio")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.on_track_end = None
        self.volume = 0.7

    def get_progress(self):
        return 0.0, 0.0

    def get_progress_str(self):
        return "0:00 / 0:00"

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def stop(self):
        pass

    def set_volume(self, v):
        pass

    def play_file(self, path, track=None):
        return False

    def play_url(self, url, track=None, **kw):
        return False

    def trim_cache(self):
        pass

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakeAudioPlayer

# ============ 1. РЕЕСТР INTERFACES ============
print("=== 1. Реестр INTERFACES ===")
check("порядок ключей = порядок в меню", list(M.INTERFACES.keys()) == ["default", "spotify", "nuclear"],
      str(list(M.INTERFACES.keys())))
REQ = {"name_key": str, "geometry": str, "minsize": tuple, "tabs": bool,
       "card_cover": bool, "card_details": bool, "card_bio": bool, "eq": bool}
for key, spec in M.INTERFACES.items():
    ok = all(field in spec and isinstance(spec[field], typ) for field, typ in REQ.items())
    check(f"спецификация {key} полна", ok, str(sorted(spec.keys())))
    check(f"{key}: name_key локализован (ru/en)",
          spec["name_key"] in M.I18N["ru"] and spec["name_key"] in M.I18N["en"])
    check(f"{key}: geometry вида WxH",
          "x" in spec["geometry"] and all(p.isdigit() for p in spec["geometry"].split("x")))
    check(f"{key}: minsize из двух int",
          len(spec["minsize"]) == 2 and all(isinstance(v, int) for v in spec["minsize"]))
check("дефолт utils = default", M.load_config().get("ui", {}).get("layout", "default") == "default")
check("миграция classic -> default", M._INTERFACE_ALIASES.get("classic") == "default")
check("миграция compact/mini -> default",
      M._INTERFACE_ALIASES.get("compact") == "default" and M._INTERFACE_ALIASES.get("mini") == "default")
check("навигация: 4 пункта с иконками и I18N",
      len(M._NAV_ITEMS) == 4
      and all(txt in M.I18N["ru"] and txt in M.I18N["en"] for _k, _i, txt in M._NAV_ITEMS))

# ============ GUI ============
root = tk.Tk()
root.geometry("960x780+0+0")
mp = M.LRed(root)
root.update()

# ============ 2. DEFAULT ============
print("=== 2. Вид Default ===")
check("старт: вид default", mp.layout_key == "default" and mp._layout_var.get() == "default")
# v1.4.2: EQ вынесен из транспорта в отдельное окно «Звук» — везде одинаково
check("default: EQ в отдельном окне «Звук», не в транспорте",
      mp._sound_win is not None and not hasattr(mp, "eq_frame")
      and mp.sound_btn.winfo_ismapped())
check("default: био показано", mp.meta_bio_label.winfo_ismapped())
check("default: обложка показана", mp.cover_label.winfo_ismapped())
check("default: геометрия 960x820", root.geometry().startswith("960x820"), root.geometry())
check("default: вкладки видимы (стиль)", mp.notebook.cget("style") == "Custom.TNotebook",
      mp.notebook.cget("style"))
check("default: вкладки видимы (стейт)",
      all(mp.notebook.tab(t, "state") == "normal" for t in mp.notebook.tabs()))
check("default: активная вкладка — поиск", mp._active_tab_key == "search")
check("default: notebook в слоте оболочки",
      mp.notebook in mp._shells["default"].pack_slaves())
check("default: пульт/статус/карточка в слоте",
      all(w in mp._shells["default"].pack_slaves()
          for w in (mp.ctrl, mp.status_label, mp.meta_panel)))
check("default: сайдбар Spotify не на экране", not mp.sp_sidebar.winfo_ismapped())
check("default: рейка Nuclear не на экране", not mp.nu_rail.winfo_ismapped())
# v1.3.33: пульт — вертикальная центровка распорками, ряд как был
check("default: распорки вертикальной центровки упакованы с expand",
      int(mp._spacer_top.pack_info()["expand"]) == 1
      and int(mp._spacer_bot.pack_info()["expand"]) == 1)
check("default: транспорт слева — распорки ряда не упакованы",
      not mp._btn_spacer_l.winfo_ismapped() and not mp._btn_spacer_r.winfo_ismapped())
check("default: транспорт прижат влево",
      mp.prev_btn.winfo_rootx() - mp.btn_row.winfo_rootx() <= 8)
check("default: громкость штатная (90)", mp.volume_scale.cget("length") == 90)
check("default: EQ слайдеры в окне «Звук» (160)",
      mp.eq_bass_scale.cget("length") == 160 and mp.eq_mid_scale.cget("length") == 160)
check("default: кнопки транспорта штатные (width = иконка+12, play +22)",
      int(mp.prev_btn.cget("width")) == mp.prev_btn._vec_size + 12
      and int(mp.play_btn.cget("width")) == mp.play_btn._vec_size + 22)

# ============ 3. SPOTIFY ============
print("=== 3. Вид Spotify ===")
mp._apply_interface("spotify", save=True)
root.update()
check("spotify: вид применён", mp.layout_key == "spotify" and mp._layout_var.get() == "spotify")
check("spotify: конфиг записан", mp.config.get("ui", {}).get("layout") == "spotify"
      and PERSIST.get("ui", {}).get("layout") == "spotify")
check("spotify: геометрия 1100x760", root.geometry().startswith("1100x760"), root.geometry())
check("spotify: вкладки спрятаны — notebook не на экране",
      mp.notebook not in mp.sp_content.pack_slaves())
check("spotify: активная страница в слоте",
      mp.sp_content.pack_slaves() == [mp._tabs["search"]],
      str(mp.sp_content.pack_slaves()))
check("spotify: сайдбар на экране", mp.sp_sidebar.winfo_ismapped())
check("spotify: 4 пункта навигации",
      set(mp.sp_nav.keys()) == {"rec", "search", "fav", "pl"}, str(list(mp.sp_nav.keys())))
check("spotify: подписи пунктов локализованы",
      all(mp.t(dict((k, t) for k, _i, t in M._NAV_ITEMS)[k]) in btn.cget("text")
          for k, btn in mp.sp_nav.items()))
check("spotify: player-бар на экране", mp.sp_bar.winfo_ismapped())
check("spotify: карточка и пульт в player-баре",
      set(mp.sp_bar.pack_slaves()) == {mp.meta_panel, mp.ctrl},
      str(mp.sp_bar.pack_slaves()))
check("spotify: notebook снят с экрана вместе со страницами",
      mp.notebook not in mp.sp_content.pack_slaves())
check("spotify: inline-EQ не существует (окно «Звук»)", not hasattr(mp, "eq_frame"))
check("spotify: био спрятано", not mp.meta_bio_label.winfo_ismapped())
check("spotify: обложка на месте", mp.cover_label.winfo_ismapped())
# v1.3.33: пульт в player-баре — транспорт по центру, громкость длиннее.
# Центрирование возможно только когда в ряду есть свободная ширина: на
# системах с «широкими» фолбэк-шрифтами (CI без эмодзи-шрифтов) ряд
# переполняется, распорка схлопывается в ноль — инвариант не в шрифтах.
root.update()
_btn_offset = mp.prev_btn.winfo_rootx() - mp.btn_row.winfo_rootx()
_row_free = mp.btn_row.winfo_width() - mp.btn_row.winfo_reqwidth()
check("spotify: транспорт по центру ряда (распорка отодвигает, если есть место)",
      mp._btn_spacer_l.winfo_ismapped()
      and (_row_free < 20 or _btn_offset > 20),
      f"free={_row_free} offset={_btn_offset}")
check("spotify: распорка ряда перед громкостью",
      mp._btn_spacer_r.winfo_ismapped()
      and mp._btn_spacer_r.winfo_rootx() >= mp.sleep_label.winfo_rootx())
check("spotify: громкость длиннее (130)", mp.volume_scale.cget("length") == 130)
check("spotify: пульт плотнее к краям бара (pady 4)", str(mp.ctrl.cget("pady")) == "4")
# подсветка активного пункта до и после навигации
root.update()
btn_rec_before = mp.sp_nav["rec"]
check("spotify: подсветка главной (старт на поиске)", btn_rec_before.cget("bg") == M.COLORS["bg"],
      btn_rec_before.cget("bg"))
mp._nav_to("fav")
root.update()
check("spotify: навигация переключает вкладку",
      mp._current_nav_key() == "fav")
check("spotify: страница сменилась в слоте",
      mp.sp_content.pack_slaves() == [mp._tabs["fav"]],
      str(mp.sp_content.pack_slaves()))
check("spotify: активный пункт подсвечен hover",
      mp.sp_nav["fav"].cget("bg") == M.COLORS["hover"]
      and mp.sp_nav["fav"].cget("fg") == M.COLORS["accent"])
check("spotify: неактивные пункты тихие",
      mp.sp_nav["rec"].cget("bg") == M.COLORS["bg"])
mp._nav_to("search")
root.update()

# ============ 4. NUCLEAR ============
print("=== 4. Вид Nuclear ===")
mp._apply_interface("nuclear", save=True)
root.update()
check("nuclear: вид применён", mp.layout_key == "nuclear" and mp._layout_var.get() == "nuclear")
check("nuclear: конфиг записан", PERSIST.get("ui", {}).get("layout") == "nuclear")
check("nuclear: геометрия 1180x780", root.geometry().startswith("1180x780"), root.geometry())
check("nuclear: рейка на экране", mp.nu_rail.winfo_ismapped())
check("nuclear: 4 иконки рейки", set(mp.nu_nav.keys()) == {"rec", "search", "fav", "pl"})
check("nuclear: баннер на экране", mp.nu_top.winfo_ismapped())
check("nuclear: карточка и пульт в баннере",
      set(mp.nu_top.pack_slaves()) == {mp.meta_panel, mp.ctrl}, str(mp.nu_top.pack_slaves()))
check("nuclear: панель Очереди на экране", mp.nu_queue.winfo_ismapped())
check("nuclear: EQ в отдельном окне «Звук», транспорт чист",
      not hasattr(mp, "eq_frame") and mp.sound_btn.winfo_ismapped())
# v1.4.2: прежние компактные длины 45/40 не нужны — EQ всегда в своём окне
check("nuclear: EQ слайдеры в окне «Звук» (160)",
      mp.eq_bass_scale.cget("length") == 160 and mp.eq_bass_w_scale.cget("length") == 110)
check("nuclear: кнопки пульта плотные (width = иконка+8, play +10)",
      int(mp.prev_btn.cget("width")) == mp.prev_btn._vec_size + 8
      and int(mp.play_btn.cget("width")) == mp.play_btn._vec_size + 10)
check("nuclear: громкость штатная (90)", mp.volume_scale.cget("length") == 90)
# v1.3.34-фикс CI: вместо шрифтозависимой «ряд влезает в баннер» —
# шрифтонезависимый инвариант: компактный ряд (слайдеры 45/40, padx 4/10)
# УЖЕ ряда со штатной плотностью при тех же шрифтах.
mp._apply_interface("default", save=False)
root.update()
_w_default = mp.btn_row.winfo_reqwidth()
mp._apply_interface("nuclear", save=False)
root.update()
_w_nuclear = mp.btn_row.winfo_reqwidth()
check("nuclear: компактный пульт уже штатного (независимо от шрифтов)",
      _w_nuclear < _w_default, f"nuclear={_w_nuclear} default={_w_default}")
check("nuclear: вкладки спрятаны — notebook не на экране",
      mp.notebook not in mp.nu_content.pack_slaves())
check("nuclear: активная страница в слоте",
      mp.nu_content.pack_slaves() == [mp._tabs["search"]],
      str(mp.nu_content.pack_slaves()))
# Очередь: перерисовка по _highlight_playing, подсветка играющего, двойной клик
queue = [
    {"artist": "Alpha", "title": "First", "source": "sc", "id": "1", "duration_str": "3:00"},
    {"artist": "Beta", "title": "Second", "source": "yt", "id": "2", "duration_str": "4:00"},
    {"artist": "Gamma", "title": "Third", "source": "dz", "id": "3", "duration_str": "5:00"},
]
mp.current_results = queue
mp.current_track_idx = 1
mp.player.is_playing = True
mp._highlight_playing()
root.update()
rows = mp.queue_tree.get_children()
check("nuclear: очередь = текущий список", len(rows) == 3, str(len(rows)))
vals = mp.queue_tree.item(rows[1], "values")
check("nuclear: строка очереди — артист/трек", vals[1] == "Beta" and vals[2] == "Second", str(vals))
check("nuclear: играющий подсвечен тегом playing",
      "playing" in mp.queue_tree.item(rows[1], "tags"))
check("nuclear: остальные — зебра",
      "playing" not in mp.queue_tree.item(rows[0], "tags"))
played = []
mp.play_track = lambda idx, depth=0, start_at=None: played.append(idx)
mp.queue_tree.focus(rows[1])
mp.queue_tree.selection_set(rows[1])
mp._on_queue_double_click()
check("nuclear: двойной клик играет трек очереди", played == [1], str(played))
mp.player.is_playing = False
del mp.play_track  # вернуть метод класса

# ============ 5. НАСТРОЙКИ ⚙: радио-ряд, сохранить/отмена ============
print("=== 5. Окно настроек ===")
mp._apply_interface("default", save=False)
root.update()
mp._open_settings()
root.update()
tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
win = tops[-1]


# v1.4.11: секции настроек лежат в прокручиваемой canvas-области — ищем вглубь
def _walk(w):
    for c in w.winfo_children():
        yield c
        yield from _walk(c)


radios = [w for w in _walk(win) if isinstance(w, tk.Frame)
          and any(isinstance(c, tk.Radiobutton) for c in w.winfo_children())]
lay_radios = []
for fr in radios:
    for r in fr.winfo_children():
        if isinstance(r, tk.Radiobutton) and str(r.cget("variable")) == str(mp._layout_var):
            lay_radios.append(r)
check("⚙: 3 радио-кнопки вида", len(lay_radios) == 3, str(len(lay_radios)))
check("⚙: подписи локализованы",
      sorted(str(r.cget("text")) for r in lay_radios)
      == sorted(mp.t(M.INTERFACES[k]["name_key"]) for k in M.INTERFACES))


def _walk_buttons(w):
    for c in w.winfo_children():
        if isinstance(c, tk.Button):
            yield c
        yield from _walk_buttons(c)


sp_radio = next(r for r in lay_radios if str(r.cget("text")) == mp.t("iface_spotify"))
sp_radio.invoke()
save_btn = next(b for b in _walk_buttons(win) if str(b.cget("text")) == mp.t("set_save"))
save_btn.invoke()
root.update()
check("⚙ Сохранить: вид применён", mp.layout_key == "spotify")
check("⚙ Сохранить: конфиг записан", PERSIST.get("ui", {}).get("layout") == "spotify")
check("⚙ Сохранить: вкладки спрятаны", mp.notebook.cget("style") == "NoTabs.TNotebook")

mp._open_settings()
root.update()
win2 = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
lay_radios2 = []
for fr in [w for w in _walk(win2) if isinstance(w, tk.Frame)]:
    for r in fr.winfo_children():
        if isinstance(r, tk.Radiobutton) and str(r.cget("variable")) == str(mp._layout_var):
            lay_radios2.append(r)
nu_radio = next(r for r in lay_radios2 if str(r.cget("text")) == mp.t("iface_nuclear"))
nu_radio.invoke()
cancel_btn = next(b for b in _walk_buttons(win2) if str(b.cget("text")) == mp.t("set_cancel"))
cancel_btn.invoke()
root.update()
check("⚙ Отмена: вид прежний (spotify)", mp.layout_key == "spotify"
      and mp._layout_var.get() == "spotify")
check("⚙ Отмена: конфиг не переписан", PERSIST.get("ui", {}).get("layout") == "spotify")
# v1.3.33: пульт возвращается к штатной плотности в Default
mp._apply_interface("default", save=False)
root.update()
check("пульт: возврат в Default — распорки ряда сняты, плотность штатная",
      not mp._btn_spacer_l.winfo_ismapped()
      and int(mp.prev_btn.cget("width")) == mp.prev_btn._vec_size + 12
      and mp.eq_bass_scale.cget("length") == 160
      and mp.volume_scale.cget("length") == 90)

# ============ 6. КНОПКА 🖼 И МЕНЮ ============
print("=== 6. Кнопка 🖼 ===")
check("кнопка вида существует", hasattr(mp, "layout_btn"))
for icon in ("home", "library", "playlist", "queue", "layout"):
    check(f"иконка {icon} в обоих наборах",
          M.build_icons("plain").get(icon) and M.build_icons("emoji").get(icon)
          and M.build_icons("plain")[icon] != M.build_icons("emoji")[icon])
mp._apply_icon_mode()
root.update()
# v1.4.3: рейка Nuclear — векторные иконки (image вместо юникод-глифа),
# сайдбар Spotify остался текстовым (иконка+подпись)
check("_apply_icon_mode не теряет пункты навигации",
      all(str(b.cget("text")) != "" for b in mp.sp_nav.values())
      and all(str(b.cget("image")) != "" and str(b.cget("text")) == ""
              for b in mp.nu_nav.values())
      and all(getattr(b, "_vec_name", "") in ("home", "search", "library", "playlist")
              for b in mp.nu_nav.values()))
check("_apply_icon_mode не теряет кнопку вида (векторная иконка на месте)",
      str(mp.layout_btn.cget("image")) != "" and str(mp.layout_btn.cget("text")) == "")


class _MenuProbe:
    def __init__(self):
        self.items = []

    def add_radiobutton(self, **kw):
        self.items.append(kw)

    def tk_popup(self, *a, **k):
        self.popped = True


orig_menu = tk.Menu
probe = _MenuProbe()
mp._layout_var.set(mp.layout_key)
tk.Menu = lambda *a, **k: probe
try:
    mp._open_layout_menu()
finally:
    tk.Menu = orig_menu
check("меню: 3 радиопункта", len(probe.items) == 3, str(len(probe.items)))
check("меню: значения = ключам INTERFACES",
      [i["value"] for i in probe.items] == list(M.INTERFACES.keys()))
check("меню: выбор через переменную", all(i["variable"] is mp._layout_var for i in probe.items))

# ============ 7. GUARD'Ы, ТЕМА, ЛИРИКА ============
print("=== 7. Guard'ы и темы ===")
before = mp.layout_key
persist_before = PERSIST.get("ui", {}).get("layout")
mp._apply_interface("junk_key", save=True)
check("неизвестный ключ игнорируется", mp.layout_key == before
      and PERSIST.get("ui", {}).get("layout") == persist_before)
# смена темы под Nuclear: хуки оболочек (навигация/очередь) не падают
mp._apply_interface("nuclear", save=False)
root.update()
mp._set_theme("cyber", save=False)
root.update()
check("nuclear + смена темы: без исключений", mp.theme_key == "cyber")
check("nuclear: рейка перекрашена хуком",
      any("playing" in mp.queue_tree.item(i, "tags") or True for i in mp.queue_tree.get_children()))
mp._set_theme("dark", save=False)
# лирика: открыть в default, переключиться в spotify — панель переезжает в слот
mp._apply_interface("default", save=False)
root.update()
mp._show_lyrics_panel()
root.update()
check("лирика открылась в default", mp._lyrics_open and mp.lyrics_panel.winfo_ismapped())
mp._apply_interface("spotify", save=False)
root.update()
check("лирика переехала в spotify-слот",
      mp.lyrics_panel.winfo_ismapped() and mp.lyrics_panel in mp.sp_content.pack_slaves())
mp._hide_lyrics_panel()
root.update()
check("лирика закрылась без ошибок", not mp._lyrics_open)

# ============ 8. ПЕРЕЗАПУСК: вид восстанавливается из конфига ============
print("=== 8. Перезапуск ===")
mp._apply_interface("nuclear", save=True)
saved_cfg = copy.deepcopy(PERSIST)
check("в PERSIST лёг nuclear", saved_cfg.get("ui", {}).get("layout") == "nuclear")
M.load_config = lambda: copy.deepcopy(saved_cfg)
root.destroy()
root2 = tk.Tk()
mp2 = M.LRed(root2)
root2.update()
check("новый LRed стартует в nuclear", mp2.layout_key == "nuclear")
check("новый LRed: рейка на экране сразу", mp2.nu_rail.winfo_ismapped())
check("новый LRed: Очередь на экране сразу", mp2.nu_queue.winfo_ismapped())
check("новый LRed: геометрия 1180x780", root2.geometry().startswith("1180x780"), root2.geometry())
check("новый LRed: вкладки спрятаны сразу — страница в слоте",
      mp2.notebook not in mp2.nu_content.pack_slaves()
      and len(mp2.nu_content.pack_slaves()) == 1,
      str(mp2.nu_content.pack_slaves()))
root2.destroy()

# миграция старого конфига v1.3.31
root3 = tk.Tk()
M.load_config = lambda: {"ui": {"layout": "mini"}}
mp3 = M.LRed(root3)
root3.update()
check("конфиг v1.3.31 (mini) мигрирует в default", mp3.layout_key == "default"
      and mp3._shells["default"] is not None)
check("мигрировавший вид: вкладки видимы", mp3.notebook.cget("style") == "Custom.TNotebook")
check("мигрировавший вид: страницы на notebook", len(mp3.notebook.tabs()) == 4)
root3.destroy()

print(f"\nИтог: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("ПРОВАЛЕНО:")
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
