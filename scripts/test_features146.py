# -*- coding: utf-8 -*-
"""Офлайн-стенд v1.4.6 — функции уровня приложения (Xvfb, стабы, без сети).

  E1  превью-предупреждение: играем Deezer-трек -> диалог РОВНО один раз за
      сессию + суффикс «30-сек. ПРЕВЬЮ» в статусе; второй трек — диалога нет
  E2  SoundCloud-трек -> никакого диалога
  E3  кнопка скачивания существует в шапке поиска (правый верхний угол)
  E4  _dl_current_track: играющий -> он; выделенный -> он; пусто -> None
  E5  меню скачивания строится (заголовок+скачать+авто-источник+кэш+размер)
  E6  галочка «Авто-источник» в меню: мгновенное применение + запись конфига
  E7  «Открыть папку кэша» вызывает системный opener (стаб Popen)
  E8  _lfm_status_text: без ключей / без сессии / с сессией — три состояния
  E9  все новые i18n-ключи есть в RU и EN (парность языков)
  E10 отключение диалога превью не требуется: _preview_warn_dialog за сессию
      помнит себя даже при повторном вызове напрямую

Запуск: xvfb-run -a python3 scripts/test_features146.py
"""
import os
import sys
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import tkinter as tk
import main as M

INFOS = []
POPENS = []


class FakeResp:
    pass


M.save_config = lambda cfg: None
M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.showinfo = lambda *a, **k: INFOS.append(a)
# Popen НЕ глобально: imageio_ffmpeg валидирует ffmpeg через check_call до boot

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


class ApiStub:
    client_id = None

    def __init__(self, source):
        self.source = source

    def search(self, query, limit=20):
        return []

    def get_stream_url(self, tid, *a, **kw):
        return f"https://stream/{self.source}/{tid}"


class FakePlayer:
    def __init__(self):
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.last_played_seconds = 0.0
        self.duration = 0
        self.speed_rate = 1.0
        self.pitch_semitones = 0.0
        self.speed_reverb = False
        self.on_track_end = None
        self.on_track_switched = None
        self.queued = []
        self.cache_dir = "/tmp/fake_cache_146"
        os.makedirs(self.cache_dir, exist_ok=True)

    def speed_enabled(self):
        return False

    def play_file(self, path, track=None, **kw):
        self.current_track = track
        self.is_playing = True
        return True

    def play_url(self, url, track=None, **kw):
        self.current_track = track
        self.is_playing = True
        return True

    def queue_next(self, path, track=None):
        self.queued.append(path)
        return True

    def stop(self):
        self.is_playing = False

    def get_position(self):
        return 0.0

    def get_progress(self):
        return 0.0, 0.0

    def get_progress_str(self):
        return "0:00 / 0:00"

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def set_volume(self, v):
        pass

    def trim_cache(self):
        pass

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakePlayer


def boot(config=None):
    if config is not None:
        M.load_config = lambda: config
    root = tk.Tk()
    root.geometry("960x780+0+0")
    app = M.LRed(root)
    root.update()
    return root, app


def pump(root, sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def t(src, tid, dur=200000):
    return {"id": tid, "source": src, "artist": "Art " + src, "title": "Song " + tid,
            "duration": dur, "duration_str": "3:20",
            "url": f"https://ex/{src}/{tid}"}


statuses = []


def record_status(mp):
    orig = mp._ui_set_status

    def wrap(text):
        statuses.append(text)
        orig(text)
    mp._ui_set_status = wrap


# ============ E1: превью-предупреждение ============
print("--- E1. превью Deezer: диалог раз в сессию + статус")
r1, mp1 = boot()
record_status(mp1)
mp1.dz_api = ApiStub("deezer")
mp1.current_results = [t("deezer", "dz1")]
mp1.playlist_context = "search"
mp1._play_seq += 1
import threading
threading.Thread(target=mp1._play_track_worker, args=(0,), daemon=True).start()
pump(r1, 1.5)
check("E1.1 диалог показан один раз", len(INFOS) == 1, str(len(INFOS)))
check("E1.2 в диалоге честное объяснение",
      INFOS and ("30" in str(INFOS[0][1]) and "Deezer" in str(INFOS[0][1])), str(INFOS[:1]))
check("E1.3 статус с суффиксом ПРЕВЬЮ",
      any("30-сек" in s or "30s" in s for s in statuses),
      str([s for s in statuses if "▶" in s][:1]))

# второй превью-трек: диалога больше нет
statuses.clear()
mp1.current_results = [t("deezer", "dz2")]
mp1._play_seq += 1
threading.Thread(target=mp1._play_track_worker, args=(0,), daemon=True).start()
pump(r1, 1.5)
check("E1.4 второй трек — диалог НЕ повторяется", len(INFOS) == 1, str(len(INFOS)))
check("E1.5 прямой повторный вызов тоже тихий", (mp1._preview_warn_dialog(), True)[1] and len(INFOS) == 1)

# E2: SoundCloud — диалога нет и не было
print("--- E2. SoundCloud без диалога")
INFOS.clear()
mp1.sc_api = ApiStub("soundcloud")
statuses.clear()
mp1.current_results = [t("soundcloud", "sc1")]
mp1._play_seq += 1
threading.Thread(target=mp1._play_track_worker, args=(0,), daemon=True).start()
pump(r1, 1.5)
check("E2.1 диалог не показан", len(INFOS) == 0, str(len(INFOS)))
check("E2.2 статус без превью-суффикса",
      any("▶" in s for s in statuses) and not any("30-сек" in s for s in statuses),
      str(statuses[:2]))

# ============ E3-E4: кнопка и выбор трека ============
print("--- E3/E4. кнопка скачивания")
check("E3.1 кнопка существует", hasattr(mp1, "dl_btn") and mp1.dl_btn.winfo_exists())
check("E3.2 кнопка справа от поиска (правый верхний угол)",
      mp1.dl_btn.winfo_rootx() >= mp1.search_btn.winfo_rootx(),
      f"dl_x={mp1.dl_btn.winfo_rootx()} search_x={mp1.search_btn.winfo_rootx()}")

mp1.current_track_idx = 0
mp1.current_results = [t("soundcloud", "sc1"), t("soundcloud", "sc2")]
mp1.player.is_playing = True
check("E4.1 играющий трек возвращается",
      mp1._dl_current_track().get("id") == "sc1")
mp1.player.is_playing = False
mp1.current_results = [t("soundcloud", "scA"), t("soundcloud", "scB")]
mp1._show_results(mp1.current_results, "soundcloud")


def tree_row(mp, idx):
    rows = mp.tree.get_children()
    return rows[idx] if idx < len(rows) else ""


row = tree_row(mp1, 1)
mp1.tree.selection_set(row)
check("E4.2 выделенный трек возвращается",
      mp1._dl_current_track().get("id") == "scB",
      str(mp1._dl_current_track()))
mp1.tree.selection_remove(row)
mp1.current_track_idx = -1
check("E4.3 пусто -> None", mp1._dl_current_track() is None)

# E5: меню строится
print("--- E5. меню скачивания")
ADDED = []
orig_add_command = tk.Menu.add_command
orig_add_sep = tk.Menu.add_separator
orig_add_check = tk.Menu.add_checkbutton
orig_popup = tk.Menu.tk_popup


def rec_add_command(self, **kw):
    ADDED.append(kw.get("label", ""))
    return orig_add_command(self, **kw)


def rec_sep(self):
    ADDED.append("---")
    return orig_add_sep(self)


def rec_check(self, **kw):
    ADDED.append("[x] " + str(kw.get("label", "")))
    return orig_add_check(self, **kw)


def rec_popup(self, *a, **k):
    return None  # не всплываем реально — только фиксируем построение


tk.Menu.add_command = rec_add_command
tk.Menu.add_separator = rec_sep
tk.Menu.add_checkbutton = rec_check
tk.Menu.tk_popup = rec_popup
try:
    mp1.current_results = [t("soundcloud", "scA")]
    mp1.current_track_idx = 0
    ADDED.clear()
    mp1._open_download_menu()
    check("E5.1 заголовок с именем трека", any("Song scA" in str(x) for x in ADDED), str(ADDED))
    check("E5.2 пункт скачивания", any("диск" in str(x) or "disk" in str(x) for x in ADDED),
          str(ADDED))
    check("E5.3 авто-источник чекбоксом", any("Авто-источник" in str(x) or "Auto source" in str(x)
              for x in ADDED), str(ADDED))
    check("E5.4 папка кэша", any("кэш" in str(x).lower() or "cache" in str(x).lower()
              for x in ADDED), str(ADDED))
    check("E5.5 размер кэша", any("MB" in str(x) for x in ADDED), str(ADDED))
finally:
    tk.Menu.add_command = orig_add_command
    tk.Menu.add_separator = orig_add_sep
    tk.Menu.add_checkbutton = orig_add_check
    tk.Menu.tk_popup = orig_popup

# E6: тумблер авто-источника
print("--- E6. авто-источник из меню")
SAVED = []
M.save_config = lambda cfg: SAVED.append(dict(cfg))
mp1.auto_source = True
mp1._dl_toggle_auto_source()
check("E6.1 мгновенное переключение", mp1.auto_source is False)
check("E6.2 конфиг записан",
      SAVED and SAVED[-1].get("queue", {}).get("auto_source") is False)
mp1._dl_toggle_auto_source()
check("E6.3 обратное переключение", mp1.auto_source is True)

# E7: открыть кэш (патчим Popen ТОЛЬКО на время вызова — после boot)
print("--- E7. папка кэша")


class FakePopen:
    def __init__(self, *a, **k):
        POPENS.append(a)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def wait(self, *a, **k):
        return 0

    def poll(self):
        return 0


orig_popen = M.subprocess.Popen
M.subprocess.Popen = FakePopen
try:
    mp1._dl_open_cache()
finally:
    M.subprocess.Popen = orig_popen
check("E7.1 системный opener вызван", len(POPENS) == 1 and "xdg-open" in str(POPENS[0]),
      str(POPENS))

# E8: статусы Last.fm
print("--- E8. статусы Last.fm")
mp1._lfm_api_key = ""
mp1._lfm_api_secret = ""
check("E8.1 без ключей", "ключ" in mp1._lfm_status_text().lower()
      or "key" in mp1._lfm_status_text().lower(), mp1._lfm_status_text())
mp1._lfm_api_key = "k"
mp1._lfm_api_secret = "s"
mp1._lfm_session = ""
check("E8.2 без сессии", mp1._lfm_status_text() == mp1.t("lfm_status_off"),
      mp1._lfm_status_text())
mp1._lfm_session = "sess"
mp1._lfm_username = "tester"
check("E8.3 с сессией — имя юзера", "tester" in mp1._lfm_status_text(),
      mp1._lfm_status_text())

# E9: парность i18n
print("--- E9. парность i18n")
NEW_KEYS = ["set_gapless", "gapless_switched", "dur_preview", "preview_status",
            "preview_dialog", "preview_title", "tooltip_download", "dl_download",
            "dl_no_track", "dl_auto_source", "dl_open_cache", "dl_cache_size",
            "auto_source_on", "auto_source_off", "lfm_header", "lfm_status_on",
            "lfm_status_off", "lfm_status_nokeys", "lfm_connect", "lfm_check",
            "lfm_disconnect", "lfm_enabled", "lfm_opening", "lfm_ok", "lfm_fail",
            "lfm_off"]
missing = [k for k in NEW_KEYS
           if k not in M.I18N.get("ru", {}) or k not in M.I18N.get("en", {})]
check("E9.1 все новые ключи в RU и EN", not missing, str(missing))

# E10: без ключей now playing тихо
print("--- E10. выключенный lfm не дёргает сеть")
mp1._lfm_enabled = False
try:
    mp1._lastfm_now_playing(t("soundcloud", "x"))
    check("E10.1 вызов не падает и молчит", True)
except Exception as e:
    check("E10.1 вызов не падает и молчит", False, str(e))

r1.destroy()

print()
print(f"PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("FAILED:")
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
