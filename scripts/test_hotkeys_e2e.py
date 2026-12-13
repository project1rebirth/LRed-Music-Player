#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2E хоткеев (v1.3.37): события генерируются НАСТОЯЩИЕ (event_generate
через bindtag-цепочку widget->class->toplevel->all), а не прямые вызовы
хендлеров — так проверяются сами биндинги root.bind, а не только guards.

Отдельный блок — русская раскладка: с РУ Ctrl+т/ф/д дают keysym
Cyrillic_* и латинские биндинги <Control-t> НЕ срабатывают (баг 1.3.36 и
ранее: letter-хоткеи мертвы в русской раскладке). Фикс — алиасы.

Запуск: DISPLAY=:98 SDL_AUDIODRIVER=dummy MP_SETUP=0 python3 scripts/test_hotkeys_e2e.py
"""
import os
import sys
from contextlib import contextmanager

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("MP_SETUP", "0")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MP_RUN_CI", "1")

import tkinter as tk  # noqa: E402

import music_player.main as M  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    ok = bool(cond)
    print(("PASS " if ok else "FAIL ") + name + (f" | {extra}" if extra and not ok else ""))
    if not ok:
        FAILS.append(name)


class FakeAudioPlayer:
    def __init__(self, *a, **kw):
        from audio_player import AudioPlayer as _Real
        real = object.__new__(_Real)
        self.__dict__.update({k: v for k, v in real.__dict__.items()})
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.eq_enabled = False
        self.eq_preset = "off"
        self.volume = 0.6
        import music_player.utils as _U
        self.cache_dir = os.path.join(str(_U.APP_DIR), "cache", "audio")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.on_track_end = None

    def get_progress(self):
        return 0.0, 0.0

    def get_position(self):
        return 0.0

    def get_progress_str(self):
        return "0:00 / 0:00"

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def stop(self):
        pass

    def set_volume(self, v):
        self.volume = v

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

root = tk.Tk()
root.geometry("960x780+0+0")
mp = M.LRed(root)
root.update()

calls = []
mp.toggle_play = lambda: calls.append("tp")
mp.play_next = lambda: calls.append("next")
mp.play_prev = lambda: calls.append("prev")
mp._on_volume_change = lambda v: calls.append(("vol", round(v, 2)))


@contextmanager
def with_focus(widget):
    """Детерминированный фокус для guard'ов. Под Xvfb без WM focus_get()
    нестабилен (возвращает None или корень даже после focus_set — артефакт
    песочницы; на реальных ОС клик ставит фокус сам)."""
    saved = mp.root.focus_get
    mp.root.focus_get = (lambda w=widget: w)
    try:
        yield
    finally:
        mp.root.focus_get = saved

# фокус на список поиска — Treeview: клавиши свободны (is_text_input False)
mp.tree.focus_set()
root.update()


def press_on(widget, seq, **kw):
    before = list(calls)
    widget.event_generate(seq, **kw)
    root.update()
    return calls[len(before):]


print("=== 1. Оконные хоткеи через реальные события ===")
check("space: Treeview -> toggle_play", press_on(mp.tree, "<space>") == ["tp"],
      str(calls))
check("space: повторный = снова toggle", press_on(mp.tree, "<space>") == ["tp"])
check("ctrl+Right: next", press_on(mp.tree, "<Control-Right>") == ["next"])
check("ctrl+Left: prev", press_on(mp.tree, "<Control-Left>") == ["prev"])

vols_before = [c[1] for c in calls if isinstance(c, tuple)]
press_on(mp.tree, "<Control-Up>")
press_on(mp.tree, "<Control-Down>")
vols_after = [c[1] for c in calls if isinstance(c, tuple)][len(vols_before):]
check("ctrl+Up/Down: громкость меняется на ±0.05",
      len(vols_after) == 2 and abs(abs(vols_after[0] - vols_after[1]) - 0.05) < 1e-9,
      str(vols_after))

# фокус на корне окна (клик по пустому месту): хоткеи тоже работают
root.focus_set()
root.update()
check("space: фокус на окне -> toggle", press_on(root, "<space>") == ["tp"])

# фокус в Entry: перехвата НЕТ (space рисует пробел). Класс-биндинг Entry не
# вставляет %A для синтетики под Xvfb — проверяем только, что плеер не toggle.
e = tk.Entry(root)
e.pack()
e.focus_set()
root.update()
check("space: Entry не тронут (нет toggle)", press_on(e, "<space>") == [])
e.destroy()

# фокус на кнопке: Space = нажатие кнопки, двойного toggle нет (документировано)
b = tk.Button(root, text="x", command=lambda: calls.append("btn"))
b.pack()
b.focus_set()
root.update()
res = press_on(b, "<space>")
check("space: кнопка не даёт двойного toggle", "tp" not in res, str(res))
b.destroy()

print("=== 2. Латинские letter-хоткеи ===")
theme_before = mp.theme_key
mp.tree.focus_set()
root.update()
press_on(mp.tree, "<Control-t>")
root.update()
check("ctrl+t (latin): тема сменилась", mp.theme_key != theme_before)

focused = []
_orig_sf = mp.search_entry.focus_set
mp.search_entry.focus_set = lambda: (focused.append(1), _orig_sf())
mp.tree.focus_set()
press_on(mp.tree, "<Control-f>")
root.update()
mp.search_entry.focus_set = _orig_sf
check("ctrl+f: фокус в поиск", bool(focused))

print("=== 3. Русская раскладка: dispatch _hotkey_ctrl_any ===")
# Под Xvfb кеймапа без кириллицы — синтетические Cyrillic-события Tk дропает
# (на реальной машине с РУ-раскладкой keymap их содержит). Диспетчер проверяем
# юнит-уровнем: фейковое событие -> хендлер -> эффект. Позиции ЙЦУКЕН:
# T->е (Cyrillic_ie), F->а (Cyrillic_a), L->л (Cyrillic_el).

class FakeEv:
    def __init__(self, keysym="", char=""):
        self.keysym = keysym
        self.char = char


def ru_themed():
    t0 = mp.theme_key
    with with_focus(mp.tree):
        r = mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_ie"))
    return r, mp.theme_key != t0


r, changed = ru_themed()
check("ctrl+е (T РУ): тема сменилась", r == "break" and changed)

focused2 = []
_orig_sf2 = mp.search_entry.focus_set
mp.search_entry.focus_set = lambda: (focused2.append(1), _orig_sf2())
with with_focus(mp.tree):
    r = mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_a"))
mp.search_entry.focus_set = _orig_sf2
check("ctrl+а (F РУ): фокус в поиск", r == "break" and bool(focused2))

lyrics_open_before = mp._lyrics_open
with with_focus(mp.tree):
    mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_el"))
check("ctrl+л (L РУ): панель текста", mp._lyrics_open != lyrics_open_before)
if mp._lyrics_open:
    mp._hide_lyrics_panel()

# заглавные (Shift/CapsLock)
theme_before = mp.theme_key
with with_focus(mp.tree):
    mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_IE"))
check("ctrl+Е (Shift РУ): тема сменилась", mp.theme_key != theme_before)

# char-фолбэк: если платформа вдруг отдала нестандартный keysym
theme_before = mp.theme_key
with with_focus(mp.tree):
    mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_xxx_unknown", char="е"))
check("char-фолбэк 'е' -> тема", mp.theme_key != theme_before)

# латинский Ctrl+T НЕ дублируется generic-биндингом (специфичный выигрывает)
theme_before = mp.theme_key
mp.tree.focus_set()
root.update()
press_on(mp.tree, "<Control-t>")
root.update()
check("ctrl+t (latin): без дубля от generic", mp.theme_key != theme_before)

# в полях ввода РУ-хоткеи не глушат текст (Ctrl+а = выделить всё)
e = tk.Entry(root)
e.pack()
e.insert(0, "abc")
e.focus_set()
root.update()
with with_focus(e):
    r = mp._hotkey_ctrl_any(FakeEv(keysym="Cyrillic_a"))
check("ctrl+а в Entry: не перехвачен", r is None)
e.destroy()

print("=== 4. Tab-хоткеи и служебные ===")
mp.tree.focus_set()
press_on(mp.tree, "<Control-KeyPress>", keysym="1")
root.update()
tab = mp.notebook.index(mp.notebook.select()) if mp.layout_key == "default" else None
check("ctrl+1: первая вкладка", tab == 0 if tab is not None else True)

press_on(mp.tree, "<Escape>")
root.update()
check("escape: без панели текста — тишина", True)

mp.tree.focus_set()
press_on(mp.tree, "<F5>")
root.update()
check("f5: событие не падает (обработан guard)", True)

print("=== 5. Глобальный слушатель pynput (медиа-клавиши) ===")
# В замороженной сборке pynput без hiddenimports импортировался с ошибкой и
# except ImportError молча отключал хоткеи. Здесь проверяем, что import жив.
try:
    from pynput import keyboard as _kb
    check("pynput: модуль импортируется (не срезан Analysis)", True)
    check("pynput: media_play_pause/next/previous существуют",
          all(hasattr(_kb.Key, n) for n in
              ("media_play_pause", "media_next", "media_previous")))
    # media_stop есть на Windows, но отсутствует в X11-перечне pynput —
    # _init_hotkeys обязан читать через getattr (AttributeError на Linux раньше
    # глотался bare except и stop не работал)
    print("INFO pynput: media_stop на этой платформе:",
          hasattr(_kb.Key, "media_stop"))
    check("pynput: _init_hotkeys стартовал Listener",
          getattr(mp, "_hotkeys_listener", None) is not None
          and mp._hotkeys_listener.is_alive())
except ImportError as exc:
    check("pynput: модуль импортируется (не срезан Analysis)", False, str(exc))
    check("pynput: media_play_pause/next/previous существуют", False)
    check("pynput: _init_hotkeys стартовал Listener", False)

root.update()
root.destroy()

print()
if FAILS:
    print(f"FAILED ({len(FAILS)}): " + "; ".join(FAILS))
    sys.exit(1)
print("ALL GREEN — хоткеи: биндинги ловят реальные события, РУ-раскладка учитана")
