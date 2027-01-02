#!/usr/bin/env python3
"""Тесты v1.4.11 — всё, что вошло в релиз:

  A. YTM-парсер: артист из accessibility-лейбла (InnerTube дек-2026 убрал
     имена из колонок: «Song • 5:02» вместо артиста) + stop-list тип-слов
  B. iTunes: get_artist_songs ходит в /lookup (раньше — /search, профиль
     артиста не работал никогда)
  C. Поиск: api_map из реестра SOURCES (фикс «YouTube Music») + авто-поиск
     по всем источникам с круглосменным слиянием
  D. Кнопка 🔁: 4 режима (выкл/трек/список/радио) + индексы gapless
  E. replay_current: мгновенный повтор без перезагрузки файла
  F. gapless: EQ на предзагруженном файле, повтор трека тем же файлом
  G. Импорт любимых/плейлистов из старой установки (merge с дедупом)
  H. Рекомендации: Deezer related/чарт + iTunes-хвост
  I. i18n-полнота и версия
  J. Жанры ленты: реестр FEED_GENRES (78 жанров, три маршрута:
     Audius-тренды / категория HearThis / keyword-поиск), совместимость
     старых конфигов, комбобокс ru/en, категорийная лента HearThis

Запуск: DISPLAY=:99 python3 scripts/test_v1411.py
"""
import json
import os
import sys
import tempfile
import types

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MP_SETUP", "0")

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra else ""), flush=True)


# ---------------------------------------------------------------- A. YTM
import youtube_api as YT


def ytm_item(title, col1_runs, play_label=None, uc_channel=None):
    """Собрать musicResponsiveListItemRenderer по живой структуре дек-2026."""
    col1 = [{"text": t} for t in col1_runs]
    if uc_channel:
        col1[0] = {"text": uc_channel[0],
                   "navigationEndpoint": {"browseEndpoint": {"browseId": uc_channel[1]}}}
    it = {
        "flexColumns": [
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": [{"text": title}]}}},
            {"musicResponsiveListItemFlexColumnRenderer": {"text": {"runs": col1}}},
        ],
        "thumbnail": {"musicThumbnailRenderer": {"thumbnail": {"thumbnails": [
            {"url": "http://art/120.jpg", "width": 120}]}}},
    }
    if play_label:
        it["overlay"] = {"musicItemThumbnailOverlayRenderer": {"content": {
            "musicPlayButtonRenderer": {
                "playNavigationEndpoint": {"watchEndpoint": {"videoId": "dQw4w9WgXcQ"}},
                "accessibilityPlayData": {"accessibilityData": {"label": play_label}},
            }}}}
        it["playlistItemData"] = {"videoId": "dQw4w9WgXcQ"}
    else:
        it["playlistItemData"] = {"videoId": "abcdefghijk"}
    return it


t1 = YT._ytm_item_to_track(ytm_item("Smells Like Teen Spirit",
                                    ["Song", " • ", "5:02"],
                                    play_label="Play Smells Like Teen Spirit - Nirvana"))
check("A1 YTM: артист из accessibility-лейбла", t1 and t1["artist"] == "Nirvana",
      str((t1 or {}).get("artist")))

t2 = YT._ytm_item_to_track(ytm_item("Come As You Are", ["Song", " • ", "3:39"],
                                    play_label="Pause Come As You Are - Nirvana"))
check("A2 YTM: pause-лейбл тоже читается", t2 and t2["artist"] == "Nirvana",
      str((t2 or {}).get("artist")))

t3 = YT._ytm_item_to_track(ytm_item("Love Buzz", ["Song", " • ", "3:36"]))
check("A3 YTM: без лейбла «Song» не становится артистом",
      t3 and t3["artist"] not in ("Song",), str((t3 or {}).get("artist")))

t4 = YT._ytm_item_to_track(ytm_item("Lithium", ["Nirvana - Topic", " • ", "4:16"],
                                    uc_channel=("Nirvana - Topic", "UC123456789")))
check("A4 YTM: UC-канал по-прежнему главный источник артиста",
      t4 and t4["artist"] == "Nirvana - Topic" and t4["artist_id"] == "UC123456789",
      str((t4 or {}).get("artist")))

t5 = YT._ytm_item_to_track(ytm_item("Some Video", ["Video", " • ", "2:00", "1M views"]))
check("A5 YTM: «Video» не артист", t5 and t5["artist"] not in ("Video",),
      str((t5 or {}).get("artist")))

t6 = YT._ytm_item_to_track(ytm_item("A - B", ["Song", " • ", "3:00"],
                                    play_label="Play A - B - Real Artist"))
check("A6 YTM: название с « - » не съедает артиста", t6 and t6["artist"] == "Real Artist",
      str((t6 or {}).get("artist")))

# ---------------------------------------------------------------- B. iTunes
import itunes_api as IT

calls = []


class _Api(IT.iTunesAPI):
    def _fetch(self, params, endpoint=None):
        calls.append((params, endpoint or self.BASE))
        return {"results": [
            {"wrapperType": "artist", "artistId": 112018, "artistName": "Nirvana"},
            {"wrapperType": "track", "trackId": 1, "trackName": "Lithium",
             "artistName": "Nirvana", "artistId": 112018, "trackTimeMillis": 257000,
             "artworkUrl100": "http://a/100x100.jpg", "previewUrl": "http://p/1.m4a"},
        ]}


api = _Api()
songs = api.get_artist_songs(112018, limit=10)
check("B1 iTunes: get_artist_songs ходит в /lookup",
      calls and calls[0][1] == IT.iTunesAPI.LOOKUP and calls[0][0].get("id") == 112018,
      str(calls[:1]))
check("B2 iTunes: карточка артиста не попадает в треки",
      len(songs) == 1 and songs[0]["title"] == "Lithium", str(len(songs)))
check("B3 iTunes: трек нормализован (id/str, превью, обложка 1000)",
      songs[0]["source"] == "itunes" and "1000x1000" in songs[0]["artwork_url"]
      and songs[0]["preview_url"] == "http://p/1.m4a")

# ---------------------------------------------------------------- C. поиск
import main as M
from types import SimpleNamespace as NS


def src_api(key, n):
    """API-заглушка: возвращает n треков с id key-0..n-1."""
    def search(q, limit=15):
        return [{"id": f"{key}-{i}", "source": key, "title": f"{q} {key} {i}",
                 "artist": "Ar", "duration": 100, "duration_str": "0:01"} for i in range(n)]
    return NS(search=search)


class _App:  # голый LRed без UI: только нужные атрибуты
    pass


app = _App()
for k in ("sc", "bc", "yt", "dz", "it", "au", "hh", "ccm"):
    setattr(app, f"{k}_api", src_api(k, 3))
app.yt_api = src_api("youtube", 3)
amap = M.LRed._search_api_map(app)
check("C1 api_map: «YouTube Music» находится (главный фикс v1.4.11)",
      amap.get("YouTube Music") is app.yt_api)
check("C2 api_map: старый ключ «YouTube» тоже жив", amap.get("YouTube") is app.yt_api)
check("C3 api_map: все источники реестра SOURCES",
      all(disp in amap for disp, _, _ in M.SOURCES), str([d for d, _, _ in M.SOURCES if d not in amap]))

app._search_seq = app._play_seq = 1
app._song_key = M.LRed._song_key.__get__(app)
app._norm_song_text = M.LRed._norm_song_text
app._search_api_map = M.LRed._search_api_map.__get__(app)
res = M.LRed._search_auto(app, "q", 6, 1, 1)
merged, ok_sources = res
check("C4 авто: круглосменное слияние — по одному от источника",
      [t["source"] for t in merged] == ["sc", "bc", "youtube", "au", "hh", "ccm"][:6],
      str([t["source"] for t in merged]))
check("C5 авто: капа по лимиту", len(merged) == 6)

app2 = _App()
app2.sc_api = NS(search=lambda q, limit=15: (_ for _ in ()).throw(RuntimeError("net")))
app2.bc_api = src_api("bandcamp", 2)
app2.yt_api = src_api("youtube", 2)
app2.dz_api = src_api("deezer", 2)
app2.it_api = src_api("itunes", 2)
app2.au_api = src_api("audius", 2)
app2.hh_api = src_api("hearthis", 2)
app2.ccm_api = src_api("ccmixter", 2)
app2._search_seq = app2._play_seq = 1
app2._song_key = M.LRed._song_key.__get__(app2)
app2._norm_song_text = M.LRed._norm_song_text
app2._search_api_map = M.LRed._search_api_map.__get__(app2)
merged2, ok2 = M.LRed._search_auto(app2, "q", 10, 1, 1)
check("C6 авто: упавший источник не ломает остальные",
      ok2 == 7 and len(merged2) == 10 and all(t["source"] != "soundcloud" for t in merged2),
      f"ok={ok2} n={len(merged2)}")

# дедуп по song_key (одна песня с разных источников)
app3 = _App()
dup = [{"id": "a", "source": "soundcloud", "title": "Same Song", "artist": "Same Artist"},
       {"id": "b", "source": "audius", "title": "Same Song", "artist": "Same Artist"}]
app3.sc_api = NS(search=lambda q, limit=15: dup[:1])
app3.bc_api = NS(search=lambda q, limit=15: [])
app3.yt_api = NS(search=lambda q, limit=15: [])
app3.dz_api = NS(search=lambda q, limit=15: [])
app3.it_api = NS(search=lambda q, limit=15: dup[1:])
app3.au_api = NS(search=lambda q, limit=15: [])
app3.hh_api = NS(search=lambda q, limit=15: [])
app3.ccm_api = NS(search=lambda q, limit=15: [])
app3._search_seq = app3._play_seq = 1
app3._song_key = M.LRed._song_key.__get__(app3)
app3._norm_song_text = M.LRed._norm_song_text
app3._search_api_map = M.LRed._search_api_map.__get__(app3)
merged3, _ = M.LRed._search_auto(app3, "q", 10, 1, 1)
check("C7 авто: одна песня с двух источников не дублируется", len(merged3) == 1, str(len(merged3)))

# ---------------------------------------------------------------- D. режимы 🔁
import favorites_manager as FM
import playlist_manager as PM

appR = _App()
appR.repeat_one = False
appR.loop_enabled = False
appR.recommend_on_end = False
check("D1 режим: выводится off", M.LRed._repeat_mode(appR) == "off")
appR.repeat_one = True
check("D2 режим: repeat_one приоритетнее", M.LRed._repeat_mode(appR) == "one")
appR.repeat_one = False
appR.loop_enabled = True
check("D3 режим: цикл списка", M.LRed._repeat_mode(appR) == "all")
appR.loop_enabled = False
appR.recommend_on_end = True
check("D4 режим: радио", M.LRed._repeat_mode(appR) == "radio")

appT = _App()
appT.repeat_one = False
appT.loop_enabled = False
appT.recommend_on_end = False
appT.config = {}
appT._apply_repeat_btn = lambda: None
appT._repeat_mode = M.LRed._repeat_mode.__get__(appT)
appT._REPEAT_MODES = M.LRed._REPEAT_MODES
appT._toggle_repeat = M.LRed._toggle_repeat.__get__(appT)
appT._ui_set_status = lambda *a, **k: None
# v1.4.12: смена режима обязана пересобирать gapless-очередь (иначе SDL
# сыграет старый queued-файл). Стаб-счётчик вместо реальной пересборки.
_rebuild_calls = {"n": 0}
appT._rebuild_gapless_queue = lambda: _rebuild_calls.__setitem__("n", _rebuild_calls["n"] + 1)
appT.t = lambda k, *a: k
import copy as _copy
_saved = []
_real_save = M.save_config
M.save_config = lambda cfg: _saved.append(_copy.deepcopy(cfg))
try:
    seq_modes = []
    for _ in range(4):
        seq_modes.append(M.LRed._repeat_mode(appT))
        M.LRed._toggle_repeat(appT)
    seq_modes.append(M.LRed._repeat_mode(appT))
finally:
    M.save_config = _real_save
check("D5 кнопка 🔁 цикл: off -> one -> all -> radio -> off",
      seq_modes == ["off", "one", "all", "radio", "off"], str(seq_modes))
_q3 = _saved[2].get("queue", {}) if len(_saved) >= 3 else {}
check("D6 кнопка 🔁 пишет все три флага в config.queue (шаг «радио»)",
      _q3.get("repeat_one") is False and _q3.get("loop") is False
      and _q3.get("recommend_on_end") is True
      and _saved[-1].get("queue", {}).get("recommend_on_end") is False, str(_q3))
# v1.4.12: каждый из 4 кликов 🔁 пересобирает gapless-очередь (4 toggles)
check("D6.1 кнопка 🔁 пересобирает gapless-очередь при каждом клике",
      _rebuild_calls["n"] == 4, str(_rebuild_calls["n"]))

appG = _App()
appG.current_results = [{"id": i} for i in range(3)]
appG.shuffle_mode = False
appG.repeat_one = True
appG.current_track_idx = 1
check("D7 gapless: повтор трека -> текущий индекс",
      M.LRed._gapless_next_index(appG) == 1)
appG.repeat_one = False
appG.current_track_idx = 2
appG.loop_enabled = True
check("D8 gapless: цикл с последнего на первый", M.LRed._gapless_next_index(appG) == 0)
appG.loop_enabled = False
check("D9 gapless: конец без цикла -> None", M.LRed._gapless_next_index(appG) is None)
appG.shuffle_mode = True
check("D10 gapless: перемешивание -> None", M.LRed._gapless_next_index(appG) is None)

import icons as IC
vec_ok = hasattr(IC, "_vec_repeat_one") and "repeat_one" in IC._VEC_DRAW and "radio" in IC._VEC_DRAW
check("D11 иконка repeat_one зарегистрирована", vec_ok)

# ---------------------------------------------------------------- E. replay
import audio_player as AP
import subprocess

try:
    from imageio_ffmpeg import get_ffmpeg_exe
    FFMPEG = get_ffmpeg_exe()
except Exception:
    FFMPEG = "ffmpeg"

tmp = tempfile.mkdtemp()
sine = os.path.join(tmp, "sine.mp3")
subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi",
                "-i", "sine=frequency=440:duration=30", "-b:a", "128k", sine],
               capture_output=True, timeout=60)
check("E0 ffmpeg сгенерировал mp3 (>=100 KB порога кэша)",
      os.path.exists(sine) and os.path.getsize(sine) > 100 * 1024)

player = AP.AudioPlayer()
check("E1 replay без файла -> False", player.replay_current() is False)
ok = player.play_file(sine, {"title": "sine", "source": "local"})
gen0 = player._gen
import time as _t
_t.sleep(1.0)
pos_before = player.get_position()
ok2 = player.replay_current()
check("E2 replay играющего -> True и позиция сброшена",
      ok and ok2 and player.is_playing and player.get_position() < pos_before,
      f"pos {player.get_position():.1f} < {pos_before:.1f}")
check("E3 replay поднял поколение (старые колбэки гаснут)", player._gen == gen0 + 1)
player.pause()
ok3 = player.replay_current()
check("E4 replay с паузы снимает паузу", ok3 and not player.is_paused and player.is_playing)
loop_ok = all(player.replay_current() for _ in range(3))
check("E5 replay работает по кругу много раз", loop_ok)
player.stop()

# ---------------------------------------------------------------- F. gapless prepare
q_calls = []


class _PStub:
    loaded_file = None
    _current_file = None
    current_track = None  # v1.4.12: метаданные повтора берутся из играющего трека

    def speed_enabled(self):
        return False

    def queue_next(self, p, t):
        q_calls.append((p, t))


appF = _App()
appF.gapless_enabled = True
# v1.4.12 регресс «скип после смены поиска»: в results[0] — ЧУЖОЙ трек нового
# поиска, а играет старый (id x). Метаданные повтора должны прийти из
# player.current_track, а не из results[idx].
appF.current_results = [{"id": "new_search_stranger", "source": "soundcloud", "title": "Stranger"}]
appF.current_track_idx = 0
appF.repeat_one = True
appF.shuffle_mode = False
appF.loop_enabled = False
appF._failed_keys = set()
appF._play_seq = 1
appF._track_key = M.LRed._track_key.__get__(appF)
appF.player = _PStub()
same_file = os.path.join(tmp, "same.mp3")
open(same_file, "wb").write(b"x" * 200000)
appF.player.loaded_file = same_file
appF.player._current_file = same_file
appF.player.current_track = {"id": "x", "source": "soundcloud", "title": "T"}
appF._ui = lambda fn: fn()
appF._gapless_next_index = M.LRed._gapless_next_index.__get__(appF)
appF._pf_download_track = lambda *a, **k: (_ for _ in ()).throw(AssertionError("сеть!"))
M.LRed._gapless_prepare_next(appF, {"id": "x"}, 1)
check("F1 gapless: повтор трека ставит ТОт же файл без сети",
      q_calls and q_calls[-1][0] == same_file, str(q_calls[-1:] if q_calls else None))
check("F1.1 v1.4.12 метаданные повтора — играющий трек, а не results[idx]",
      q_calls and q_calls[-1][1].get("id") == "x",
      str(q_calls[-1:] if q_calls else None))

# следующий трек + EQ: предзагрузка должна прогнать EQ и поставить обработанный
q_calls.clear()
eq_out = os.path.join(tmp, "eq_out.mp3")
open(eq_out, "wb").write(b"x" * 200000)


class _PStub2(_PStub):
    eq_enabled = True

    def apply_eq(self, path):
        return eq_out


appF2 = _App()
appF2.gapless_enabled = True
appF2.current_results = [{"id": "a", "source": "soundcloud", "title": "A"},
                         {"id": "b", "source": "soundcloud", "title": "B"}]
appF2.current_track_idx = 0
appF2.repeat_one = False
appF2.shuffle_mode = False
appF2.loop_enabled = False
appF2._failed_keys = set()
appF2._play_seq = 1
appF2._track_key = M.LRed._track_key.__get__(appF2)
appF2.player = _PStub2()
raw_next = os.path.join(tmp, "raw_next.mp3")
open(raw_next, "wb").write(b"x" * 200000)
appF2._ui = lambda fn: fn()
appF2._gapless_next_index = M.LRed._gapless_next_index.__get__(appF2)
appF2._pf_download_track = lambda *a, **k: raw_next
M.LRed._gapless_prepare_next(appF2, {"id": "a"}, 1)
check("F2 gapless: EQ применяется к предзагруженному следующему",
      q_calls and q_calls[-1][0] == eq_out, str(q_calls[-1:] if q_calls else None))

# ---------------------------------------------------------------- G. импорт
fav_real, bak_real = FM.FAVORITES_FILE, FM.FAVORITES_BACKUP
fav_tmp = tempfile.mkdtemp()
FM.FAVORITES_FILE = os.path.join(fav_tmp, "favorites.json")
FM.FAVORITES_BACKUP = os.path.join(fav_tmp, "favorites.json.bak")
try:
    fm = FM.FavoritesManager()
    fm.add({"id": 1, "source": "soundcloud", "title": "A", "artist": "X"})
    added, dup = fm.merge_tracks([
        {"id": 1, "source": "soundcloud", "title": "A", "artist": "X"},   # дубль
        {"id": 2, "source": "youtube", "title": "B", "artist": "Y"},      # новый
        None, "мусор", {"no_id": True},                                   # мусор
        {"id": "2", "source": "youtube", "title": "B", "artist": "Y"},    # дубль по str(id)
    ])
    check("G1 merge_tracks: считает новые/дубли",
          added == 1 and dup == 2, f"added={added} dup={dup}")
    fm2 = FM.FavoritesManager()
    check("G2 merge_tracks: персистентность (новый трек в файле)",
          len(fm2.get_all()) == 2 and fm2.get_all()[1]["title"] == "B")
finally:
    FM.FAVORITES_FILE, FM.FAVORITES_BACKUP = fav_real, bak_real

pl_tmp = os.path.join(tempfile.mkdtemp(), "playlists.json")
pm = PM.PlaylistManager(path=pl_tmp)
pm.create("Мой микс", [{"artist": "A", "title": "T1"}], source="manual")
created, entries, dup = pm.merge_playlists([
    {"name": "мой микс", "entries": [  # тот же плейлист (регистр не важен)
        {"artist": "a", "title": "t1"},          # дубль по ключу
        {"artist": "A", "title": "T2"},          # новый пункт
    ]},
    {"name": "Новый", "entries": [{"artist": "B", "title": "T9"}]},
    {"name": "", "entries": []},                  # мусор
])
check("G3 merge_playlists: новый создан, в старый дописано, дубли посчитаны",
      created == 1 and entries == 1 and dup == 1, f"c={created} e={entries} d={dup}")
pls = pm.get_all()
by_name = {p["name"]: p for p in pls}
check("G4 merge_playlists: имена схлопнулись, пункты на месте",
      len(pls) == 2 and len(by_name["Мой микс"]["entries"]) == 2
      and by_name["Новый"]["entries"][0]["title"] == "T9")

# сам метод импорта: папка со старой установкой
import tkinter as tk
import tkinter.filedialog as _fd
import tkinter.messagebox as _mb
root = tk.Tk()
root.withdraw()
old_dir = tempfile.mkdtemp()
old_sub = os.path.join(old_dir, "_internal")
os.makedirs(old_sub, exist_ok=True)
with open(os.path.join(old_sub, "favorites.json"), "w", encoding="utf-8") as f:
    json.dump([{"id": 77, "source": "audius", "title": "Old", "artist": "Z"}], f)
with open(os.path.join(old_dir, "playlists.json"), "w", encoding="utf-8") as f:
    json.dump([{"name": "Из старой версии", "entries": [{"artist": "Q", "title": "W"}]}], f)

appI = _App()
appI.t = lambda k, *a: k
appI.root = root
appI.config = {}
fav_file2 = os.path.join(tempfile.mkdtemp(), "favorites.json")
FM.FAVORITES_FILE, FM.FAVORITES_BACKUP = fav_file2, fav_file2 + ".bak"
appI.fav_mgr = FM.FavoritesManager()
pl_file2 = os.path.join(tempfile.mkdtemp(), "playlists.json")
appI.pl_mgr = PM.PlaylistManager(path=pl_file2)
appI.refresh_favorites = lambda: None
appI.refresh_playlists = lambda: None
appI._refresh_search_hearts = lambda: None
appI._ui_set_status = lambda *a, **k: None
msgs = []
_fd.askdirectory = lambda **kw: old_dir
_mb.showinfo = lambda *a, **kw: msgs.append(a)
try:
    M.LRed._import_legacy_data(appI)
finally:
    FM.FAVORITES_FILE, FM.FAVORITES_BACKUP = fav_real, bak_real
check("G5 _import_legacy_data: нашёл данные в _internal и влил",
      len(appI.fav_mgr.get_all()) == 1 and appI.fav_mgr.get_all()[0]["title"] == "Old"
      and len(appI.pl_mgr.get_all()) == 1, str(msgs[:1]))
check("G6 _import_legacy_data: показал отчёт", len(msgs) == 1)
root.destroy()

# ---------------------------------------------------------------- H. рекомендации
import recommendations as RC


class _Dz:
    def __init__(self, fail=False):
        self.fail = fail

    def search(self, q, limit=5):
        if self.fail:
            raise RuntimeError("geo")
        return [{"id": "1", "source": "deezer", "title": "hit", "artist": q,
                 "artist_id": 42}]

    def get_related_artists(self, aid, limit=3):
        return [{"id": 100, "name": "Related One"}, {"id": 101, "name": "Related Two"}]

    def get_artist_top(self, aid, limit=2):
        return [{"id": f"top{aid}", "source": "deezer", "title": f"top of {aid}",
                 "artist": f"art{aid}"}]

    def get_chart(self, limit=12):
        if self.fail:
            raise RuntimeError("geo")
        return [{"id": "c1", "source": "deezer", "title": "chart hit", "artist": "Star"}]


class _Au:
    def trending(self, genre=None, time_range="week", limit=24):
        return [{"id": "t1", "source": "audius", "title": "trend", "artist": "A"}]

    def underground(self, limit=8):
        return [{"id": "u1", "source": "audius", "title": "under", "artist": "B"}]

    def search(self, q, limit=5):
        return [{"id": "au1", "source": "audius", "title": "au found", "artist": q}]


class _It:
    def search(self, q, limit=5):
        return [{"id": "it1", "source": "itunes", "title": "it found", "artist": q}]


feed = RC.RecommendationsFeed(au_api=_Au(), dz_api=_Dz(), it_api=_It())
cands, reason = feed._seed_candidates({"artist": "Nirvana", "source": "soundcloud", "id": "x"})
check("H1 Deezer related: топ-треки родственных артистов как «похоже»",
      cands and cands[0]["id"] == "top100" and reason == "similar",
      str([c.get("id") for c in cands[:2]] if cands else None))

feed2 = RC.RecommendationsFeed(au_api=_Au(), dz_api=_Dz(fail=True), it_api=_It())
cands2, _ = feed2._seed_candidates({"artist": "Nirvana", "source": "soundcloud", "id": "x"})
check("H2 Deezer упал -> цепочка уходит в Audius",
      cands2 and cands2[0]["source"] == "audius", str([c.get("source") for c in cands2[:1]] if cands2 else None))

feed3 = RC.RecommendationsFeed(it_api=_It())
cands3, _ = feed3._seed_candidates({"artist": "Nirvana"})
check("H3 iTunes-хвост: песни того же артиста", cands3 and cands3[0]["source"] == "itunes")

tracks = feed.get_feed(limit=32, seeds=[], exclude=set())
reasons = {(t.get("reason") or ("", ""))[0] for t in tracks}
chart_in = [t for t in tracks if (t.get("reason") or ("", "")) == ("chart", "")]
check("H4 лента: чарт Deezer вперемешку с трендами Audius",
      "chart" in reasons and "trend" in reasons and chart_in, str(reasons))

feed4 = RC.RecommendationsFeed(au_api=_Au(), dz_api=_Dz(fail=True))
tracks4 = feed4.get_feed(limit=32, seeds=[], exclude=set())
check("H5 лента: чарт упал (гео) -> лента собирается из трендов",
      len(tracks4) > 0 and all((t.get("reason") or ("", ""))[0] != "chart" for t in tracks4))

# ---------------------------------------------------------------- I. i18n/версия
need_keys = ["src_auto_label", "searching_auto", "auto_search_note",
             "tooltip_repeat_off", "tooltip_repeat_one", "tooltip_repeat_all", "tooltip_repeat_radio",
             "repeat_mode_off", "repeat_mode_one", "repeat_mode_all", "repeat_mode_radio",
             "set_import_header", "set_import_btn", "set_import_hint",
             "import_pick_dir", "import_done", "import_nothing", "import_bad_dir",
             "rec_reason_chart"]
missing = [k for k in need_keys
           if k not in M.I18N.get("ru", {}) or k not in M.I18N.get("en", {})]
check("I1 i18n: все новые ключи в RU и EN", not missing, str(missing))
check("I2 VERSION = 1.4.19", M.VERSION == "1.4.19", M.VERSION)
src = open(os.path.join(PROJ, "main.py"), encoding="utf-8").read()
check("I3 комбобокс: «Авто» первой строкой",
      'values=[self.t("src_auto_label")] +' in src)

# ---------------------------------------------------------------- J. жанры ленты
# Запрос пользователя: «у рекомендаций слишком мало жанров (существует
# breakcore, dreamcore, hardtekk, hardbass, phonk и кучи других)».
from recommendations import FEED_GENRES, FEED_GENRE_MAP, genre_routes


class _AuG:
    """Audius-стаб: пишет вызовы trending/search (underground не важен)."""

    def __init__(self, trend=None, fail_trend=False, fail_search=False):
        self.calls = []
        self.trend = trend or [{"id": "t1", "source": "audius", "title": "T", "artist": "A"}]
        self.fail_trend = fail_trend
        self.fail_search = fail_search

    def trending(self, genre=None, time_range="week", limit=24):
        self.calls.append(("trending", genre))
        if self.fail_trend:
            raise RuntimeError("trend down")
        return self.trend

    def search(self, q, limit=24):
        self.calls.append(("search", q))
        if self.fail_search:
            raise RuntimeError("search down")
        return [{"id": "s1", "source": "audius", "title": q, "artist": "KW"}]

    def underground(self, limit=8):
        self.calls.append(("underground",))
        return [{"id": "u1", "source": "audius", "title": "U", "artist": "B"}]


class _HhG:
    """HearThis-стаб: пишет вызовы category_feed."""

    def __init__(self, fail=False, empty=False):
        self.calls = []
        self.fail = fail
        self.empty = empty

    def category_feed(self, slug, limit=24):
        self.calls.append(("category", slug))
        if self.fail:
            raise RuntimeError("ht down")
        if self.empty:
            return []
        return [{"id": "h1", "source": "hearthis", "title": "H", "artist": "C"}]


vals = [v for v, *_ in FEED_GENRES]
rus = [r for _, r, *_ in FEED_GENRES]
check("J1 реестр: 78 значений, все уникальны (и ru-подписи тоже)",
      len(vals) == len(set(vals)) == 78 and len(rus) == len(set(rus)), str(len(vals)))
check("J1 реестр: у каждого жанра есть хотя бы один маршрут",
      all(a or h or k for _, _, a, h, k in FEED_GENRES))
old22 = ["Electronic", "Hip-Hop/Rap", "Techno", "House", "Deep House",
         "Drum & Bass", "Dubstep", "Trap", "Lo-Fi", "Rock", "Pop", "Metal",
         "Jazz", "Classical", "Ambient", "R&B/Soul", "Reggae", "Dance",
         "Indie", "Synthwave", "Phonk"]
check("J2 совместимость: все старые значения конфигов на месте",
      all(v in FEED_GENRE_MAP for v in old22),
      str([v for v in old22 if v not in FEED_GENRE_MAP]))
need = ["Hardtekk", "Hardbass", "Breakcore", "Dreamcore", "Phonk",
        "Nightcore", "Frenchcore", "Speedcore", "Hyperpop", "Vaporwave",
        "Psytrance", "Hardcore", "IDM", "Dub Techno", "Melodic House & Techno"]
check("J2 жанры из запроса пользователя присутствуют",
      all(v in FEED_GENRE_MAP for v in need),
      str([v for v in need if v not in FEED_GENRE_MAP]))
check("J3 маршруты: Hardtekk=keyword, Breakcore=категория, Techno=Audius+HT",
      genre_routes("Hardtekk") == (None, None, "hardtekk")
      and genre_routes("Breakcore") == (None, "breakcore", "breakcore")
      and genre_routes("Techno") == ("Techno", "techno", None),
      str((genre_routes("Hardtekk"), genre_routes("Breakcore"), genre_routes("Techno"))))
check("J3 неизвестный жанр -> прежнее поведение (audius-значение)",
      genre_routes("FutureGenreX") == ("FutureGenreX", None, None))

# Routing: Audius-жанр -> trending с enum-значением; HT-категория параллельно
auj, hhj = _AuG(), _HhG()
fj = RC.RecommendationsFeed(au_api=auj, hh_api=hhj)
tj = fj.get_feed(genre="Techno", seeds=[])
check("J4 Techno: trending(Audius) + category_feed(HearThis) оба позваны",
      ("trending", "Techno") in auj.calls and ("category", "techno") in hhj.calls,
      str((auj.calls, hhj.calls)))
keysj = {(t.get("reason") or ("", ""))[0] for t in tj}
check("J4 Techno: тренды и категория в ленте, чарт/андиграунд НЕ примешаны",
      "trend" in keysj and "htcat" in keysj and "chart" not in keysj
      and "underground" not in keysj, str(keysj))

# Routing: HearThis-жанр без enum Audius — trending не дёргается вовсе
auj2, hhj2 = _AuG(), _HhG()
fj2 = RC.RecommendationsFeed(au_api=auj2, hh_api=hhj2)
tj2 = fj2.get_feed(genre="Breakcore", seeds=[])
check("J5 Breakcore: категория HearThis без запроса трендов Audius",
      auj2.calls == [] and ("category", "breakcore") in hhj2.calls, str(auj2.calls))
check("J5 Breakcore: keyword-спасение НЕ сработало (категория жива)",
      not any(c[0] == "search" for c in auj2.calls))

# Routing: keyword-жанр — поиск по слову, причина «Жанр: Hardtekk»
auj3 = _AuG()
fj3 = RC.RecommendationsFeed(au_api=auj3)
tj3 = fj3.get_feed(genre="Hardtekk", seeds=[])
check("J6 Hardtekk: единственный маршрут — поиск Audius по слову",
      ("search", "hardtekk") in auj3.calls and not any(c[0] == "trending" for c in auj3.calls),
      str(auj3.calls))
check("J6 Hardtekk: причина genre с меткой жанра",
      any((t.get("reason") or ("", "")) == ("genre", "Hardtekk") for t in tj3),
      str({t.get("reason") for t in tj3}))

# Routing: HT упал -> keyword-спасение подхватывает жанр
auj4 = _AuG()
fj4 = RC.RecommendationsFeed(au_api=auj4, hh_api=_HhG(fail=True))
tj4 = fj4.get_feed(genre="Breakcore", seeds=[])
check("J7 Breakcore при упавшем HearThis -> поиск Audius по слову",
      ("search", "breakcore") in auj4.calls and len(tj4) > 0, str(auj4.calls))

# Все жанры -> прежний путь: тренды + андиграунд
auj5 = _AuG()
fj5 = RC.RecommendationsFeed(au_api=auj5)
tj5 = fj5.get_feed(genre="", seeds=[])
check("J8 «Все жанры»: тренды И андиграунд возвращаются",
      ("trending", None) in auj5.calls and ("underground",) in auj5.calls
      and any((t.get("reason") or ("", ""))[0] == "underground" for t in tj5),
      str(auj5.calls))

# category_feed: форма запроса и парсинг (стаб _get)
import hearthis_api as HH


class _HHGet:
    def __init__(self, *a, **k):
        self.calls = []

    def _get(self, endpoint, params=None, timeout=15):
        self.calls.append((endpoint, params))
        return [{"id": "77", "title": "Cat Song", "genre": "Breakcore",
                 "duration": 214, "artwork_url": "http://a/b.jpg",
                 "permalink_url": "https://hearthis.at/x/",
                 "stream_url": "https://hearthis.at/listen/",
                 "user": {"id": 5, "username": "CatDJ"}}]


hhreal = HH.HearThisAPI()
getstub = _HHGet()
hhreal._get = getstub._get
out = hhreal.category_feed("breakcore", limit=10)
check("J9 category_feed: /feed/ c type=popular и слагом категории",
      getstub.calls and getstub.calls[0][0] == "/feed/"
      and getstub.calls[0][1].get("type") == "popular"
      and getstub.calls[0][1].get("category") == "breakcore", str(getstub.calls))
check("J9 category_feed: трек плеера с секундами и источником hearthis",
      out and out[0]["id"] == "77" and out[0]["duration"] == 214
      and out[0]["source"] == "hearthis" and out[0]["artist"] == "CatDJ", str(out[:1]))
check("J9 category_feed: пустой слаг -> без запроса",
      hhreal.category_feed("", limit=5) == [] and len(getstub.calls) == 1)
big = hhreal.category_feed("techno", limit=999)
check("J9 category_feed: лимит запрошен с капой API (50)",
      getstub.calls[-1][1].get("count") == 50, str(getstub.calls[-1][1]))


# Комбобокс main.py: ru/en подписи и обратная мапка
class _GStub:
    lang = "ru"

    def t(self, key, *a):
        d = M.I18N["ru"]
        s = d.get(key, key)
        return s.replace("{}", str(a[0])) if a else s


class _GStubEn(_GStub):
    lang = "en"

    def t(self, key, *a):
        d = M.I18N["en"]
        s = d.get(key, key)
        return s.replace("{}", str(a[0])) if a else s


ru_vals = M.LRed._genre_values(_GStub())
check("J10 комбобокс ru: «Все жанры» + подписи реестра",
      ru_vals[0] == "Все жанры" and "Хардтек" in ru_vals and "Брейккор" in ru_vals,
      str(len(ru_vals) - 1) + " жанров")
check("J10 комбобокс ru: обратная мапка подписи в значение",
      M.LRed._genre_value(_GStub(), "Хардтек") == "Hardtekk"
      and M.LRed._genre_value(_GStub(), "Все жанры") == ""
      and M.LRed._genre_label(_GStub(), "Hardtekk") == "Хардтек")
en_vals = M.LRed._genre_values(_GStubEn())
check("J10 комбобокс en: значение как подпись",
      "Hardtekk" in en_vals and M.LRed._genre_value(_GStubEn(), "Hardtekk") == "Hardtekk")
check("J11 _reason_text: htcat и жанровые причины локализованы",
      M.LRed._reason_text(_GStub(), ("htcat", "")) == "Популярно на HearThis"
      and M.LRed._reason_text(_GStub(), ("genre", "Hardtekk")) == "Жанр: Hardtekk"
      and M.LRed._reason_text(_GStubEn(), ("genre", "Hardtekk")) == "Genre: Hardtekk")

# ---------------------------------------------------------------- итог
print("\n" + "=" * 60)
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("Провалы:")
    for f in FAIL:
        print("  -", f)
print("=" * 60)
sys.exit(1 if FAIL else 0)
