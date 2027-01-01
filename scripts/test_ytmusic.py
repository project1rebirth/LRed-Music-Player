# -*- coding: utf-8 -*-
"""Стенд v1.4.8/1.4.9 — YouTube Music как основной поиск + JS-рантайм yt-dlp.

Офлайн-часть (без сети, batch1/ci.yml):
  A. Парсер InnerTube-выдачи на РЕАЛЬНОМ фиксёре (scripts/fixtures/
     ytm_search_fixture.json — живой ответ music.youtube.com на
     «radiohead creep», 32 элемента): треки/фильтры не-видео/артист с
     каналом/длительность/обложка/source-backend.
  A15+. Ре-рейтинг v1.4.9: полки из выдачи исчезли, плоский список —
     Song-строки каталога наверх, видео-каверы ниже, не-музыка в хвост.
  B. Цепочка поиска: YTM -> воркер yt-dlp -> in-process, без лишних
     запусков воркера; requests-падение не роняет поиск.
  C. Бот-стена: все клиенты «not a bot» -> last_fail_kind == "bot_wall";
     обычная ошибка -> None; main.py честно показывает yt_bot_wall.
  D. JS-рантайм воркера: js_runtimes из бандла, опция пользователя
     ценнее, версия рантайма для ⚙.
  E. Метки UI: источник «YouTube Music», ключ «youtube» не менялся
     (совместимость config/избранного/кэша), VERSION.

Живая часть (сеть; при её отсутствии — SKIP, не FAIL):
  F. Реальный InnerTube-поиск: EN + кириллица, артист-каналы, длительности.
"""
import io
import json
import os
import stat
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "music_player"))

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


import youtube_api as ya  # noqa: E402
import yt_worker  # noqa: E402

FIXTURE = os.path.join(BASE, "scripts", "fixtures", "ytm_search_fixture.json")

# ============================================================
print("--- A. Парсер InnerTube на реальном фиксёре ---")
with open(FIXTURE, "r", encoding="utf-8") as f:
    fx = json.load(f)
items = fx.get("items") or []
check("A1. фиксёр содержит >= 20 элементов выдачи", len(items) >= 20, str(len(items)))

tracks = [t for t in (ya._ytm_item_to_track(it) for it in items) if t]
check("A2. распарсено >= 12 треков (32 элемента: минус альбомы/каналы/плейлисты)",
      len(tracks) >= 12, str(len(tracks)))

_bad_id = [t["id"] for t in tracks
           if len(t["id"]) != 11 or t["id"].startswith(("UC", "PL", "VL", "RD", "MPRE", "OL", "OE"))]
check("A3. ни одного не-видео id в треках", not _bad_id, str(_bad_id[:4]))
check("A4. у всех треков непустой title", all(t["title"] for t in tracks))

with_artist = [t for t in tracks if t["artist"]]
check("A5. артист заполнен у >= 80%", len(with_artist) >= 0.8 * len(tracks),
      f"{len(with_artist)}/{len(tracks)}")
with_chn = [t for t in with_artist if t["artist_id"].startswith("UC")]
check("A6. канал артиста (UC...) у >= 75% с артистом", len(with_chn) >= 0.75 * len(with_artist),
      f"{len(with_chn)}/{len(with_artist)}")
with_dur = [t for t in tracks if t["duration"] > 0]
check("A7. длительность у >= 15% (видео; у Song её нет в выдаче)",
      len(with_dur) >= 0.15 * len(tracks), f"{len(with_dur)}/{len(tracks)}")
check("A8. duration_str согласован с duration",
      all((t["duration"] > 0 and ":" in t["duration_str"]) or t["duration_str"] == "0:00"
          for t in tracks))
with_art = [t for t in tracks if str(t.get("artwork_url", "")).startswith("http")]
check("A9. обложка-URL у >= 50%", len(with_art) >= 0.5 * len(tracks),
      f"{len(with_art)}/{len(tracks)}")
check("A10. source=youtube и backend=ytmusic у всех",
      all(t["source"] == "youtube" and t.get("backend") == "ytmusic" for t in tracks))

_durs = {"m:ss": 0, "h:mm:ss": 0, "zero": 0}
for t in with_dur:
    parts = t["duration_str"].split(":")
    if len(parts) == 2:
        _durs["m:ss"] += 1
    elif len(parts) == 3:
        _durs["h:mm:ss"] += 1
    else:
        _durs["zero"] += 1
check("A11. формат duration_str m:ss или h:mm:ss", _durs["zero"] == 0, str(_durs))

# разбор произвольного дерева: _find_dicts находит элементы на любой глубине
nested = {"a": [1, {"musicResponsiveListItemRenderer": items[0]},
               {"x": {"musicResponsiveListItemRenderer": items[1]}}]}
found = ya._find_dicts(nested, "musicResponsiveListItemRenderer")
check("A12. _find_dicts находит элементы на любой глубине по порядку", len(found) == 2)
check("A13. порядок обхода _find_dicts = порядок документа",
      found[0] is items[0] and found[1] is items[1])

# мусорные item не роняют парсер
for junk in ({}, {"flexColumns": None}, {"playlistItemData": {"videoId": "UC123"}},
             {"playlistItemData": {"videoId": "ok12345678"}, "flexColumns": []},
             {"flexColumns": [{"musicResponsiveListItemFlexColumnRenderer": {}}]}):
    try:
        ya._ytm_item_to_track(junk)
        ok = True
    except Exception as e:
        ok = False
        last_err = repr(e)
check("A14. битые items не роняют парсер (без исключений)", ok, locals().get("last_err", ""))

# --- v1.4.9: ре-рейтинг — Song наверх (полки из выдачи исчезли) ---
seen_ids = set()
pairs = []
for it in items:
    t = ya._ytm_item_to_track(it)
    if t and t["id"] not in seen_ids:
        seen_ids.add(t["id"])
        pairs.append((ya._ytm_rank(it), t))
pairs.sort(key=lambda x: x[0])
order = [t for _, t in pairs]
ranks = [r for r, _ in pairs]
n_song = sum(1 for r in ranks if r == 0)
check("A15. в фиксёре есть >= 2 Song-строки каталога", n_song >= 2, str(n_song))
check("A16. ре-рейтинг: Song-строки (rank 0) идут раньше Video (rank 1+) в порядке документа",
      ranks[:n_song] == [0] * n_song and all(r >= 1 for r in ranks[n_song:]))
check("A17. Song-строки без длительности (новая структура YTM)",
      all(order[i]["duration"] == 0 for i in range(n_song)),
      str([order[i]["duration"] for i in range(n_song)]))
_conan = next((i for i, t in enumerate(order) if t["id"] == "J_sH-GrUeUw"), None)
check("A18. видео-карточка «Conan O'Brien live» (бывший №1) ушла ниже песен",
      _conan is None or _conan >= n_song, f"pos={_conan}, songs={n_song}")
check("A19. у Song-строк есть канал артиста",
      all(order[i]["artist_id"].startswith("UC") for i in range(n_song)))

# ============================================================
print("--- B. Цепочка поиска: YTM -> воркер -> in-process ---")
_worker_calls, _inproc_calls = [], []
_YT_TRACK = {"id": "w123456789", "title": "Worker Track", "source": "youtube"}


class FakeAPI(ya.YouTubeAPI):
    def _run_worker(self, params, cancel_check=None, progress_callback=None, timeout=0):
        _worker_calls.append(params.get("cmd"))
        if params.get("cmd") == "search":
            return ({"status": "ok", "tracks": [_YT_TRACK], "backend": "web",
                     "ytdlp_version": "2026.12.12"}, False)
        return {"status": "ok", "tracks": []}, False

    def _run_inprocess(self, params, progress_callback=None):
        _inproc_calls.append(params.get("cmd"))
        return {"status": "ok", "tracks": [dict(_YT_TRACK, id="ip123456789")]}


api = FakeAPI()
api._ytdlp_warned = True

_ytm_backup = ya._ytmusic_search
_ytm_ok = [{"id": "ytm1234567", "title": "YTM Song", "source": "youtube",
            "backend": "ytmusic", "artist": "A", "artist_id": "UCx",
            "duration": 1, "duration_str": "0:01", "artwork_url": "", "url": "u"}]
ya._ytmusic_search = lambda q, limit=15, timeout=15: [dict(_ytm_ok[0]) for _ in range(min(limit, 1))]
res = api.search("query", limit=5)
check("B1. YTM-треки возвращены напрямую", res and res[0]["id"] == "ytm1234567", str(res[:1]))
check("B2. воркер при живом YTM не запускался", _worker_calls == [], str(_worker_calls))

ya._ytmusic_search = lambda q, limit=15, timeout=15: []
res = api.search("query", limit=5)
check("B3. YTM пуст -> фолбэк в воркер", bool(res) and res[0]["id"] == "w123456789",
      str(res[:1]))
check("B4. воркер вызван ровно один раз (search)", _worker_calls == ["search"],
      str(_worker_calls))

FakeAPI._run_worker = lambda self, params, **kw: (None, False)  # воркер не смог подняться
_inproc_calls = []
res = api.search("query", limit=5)
check("B5. воркер None -> in-process fallback", bool(res) and res[0]["id"] == "ip123456789",
      str(res[:1]))
check("B6. in-process вызван ровно один раз", _inproc_calls == ["search"], str(_inproc_calls))

# сеть упала — настоящий _ytmusic_search обязан вернуть [], а не бросить
_bak_url = ya.YTM_INNERTUBE_URL
ya.YTM_INNERTUBE_URL = "http://127.0.0.1:1/youtubei/v1/search"
try:
    res = ya._ytmusic_search("query", limit=5)
    ok = (isinstance(res, list) and res == [])
    _err = "" if ok else f"res={res}"
except Exception as e:
    ok, _err = False, repr(e)
ya.YTM_INNERTUBE_URL = _bak_url
check("B7. недоступная сеть в YTM -> пустой список без исключения", ok, _err)

ya._ytmusic_search = _ytm_backup

# ============================================================
print("--- C. Бот-стена: честный last_fail_kind ---")
_wall = "ERROR: [youtube] x: Sign in to confirm you're not a bot. Use --cookies-from-browser"


class WallAPI(ya.YouTubeAPI):
    def __init__(self):
        super().__init__()
        self.err = _wall

    def _run_worker(self, params, cancel_check=None, progress_callback=None, timeout=0):
        return {"status": "error", "err": self.err}, False

    def _run_inprocess(self, params, progress_callback=None):
        return {"status": "error", "err": self.err}


wapi = WallAPI()
out = wapi.download_track("https://www.youtube.com/watch?v=x1234567890",
                          "/tmp/ytm_test_nonexistent.mp3")
check("C1. бот-стена на всех клиентах -> None", out is None, str(out))
check("C2. last_fail_kind == bot_wall", wapi.last_fail_kind == "bot_wall",
      str(wapi.last_fail_kind))

wapi.err = "ERROR: [youtube] x: requested format is not available"
out = wapi.download_track("https://www.youtube.com/watch?v=x1234567890",
                          "/tmp/ytm_test_nonexistent.mp3")
check("C3. обычная ошибка -> None и kind не bot_wall",
      out is None and wapi.last_fail_kind is None, f"{out}/{wapi.last_fail_kind}")

main_src = open(os.path.join(BASE, "music_player", "main.py"), encoding="utf-8").read()
check("C4. main.py показывает yt_bot_wall по last_fail_kind",
      'last_fail_kind", "") == "bot_wall"' in main_src and "yt_bot_wall" in main_src)

# ============================================================
print("--- D. JS-рантайм воркера ---")
opts = yt_worker.js_runtime_opts({})
check("D1. без qjs opts не меняются (нет js_runtimes)", "js_runtimes" not in opts, str(opts))

_yt_worker_file_backup = yt_worker.__file__
_fake_dir = os.path.join(BASE, "scripts", "_tmp_qjs_probe")
os.makedirs(_fake_dir, exist_ok=True)
fake_qjs = os.path.join(_fake_dir, "qjs")
with open(fake_qjs, "w") as f:
    f.write("#!/bin/sh\necho 'QuickJS-ng version 0.18.0'\necho 'usage: qjs [options]'\n")
os.chmod(fake_qjs, os.stat(fake_qjs).st_mode | stat.S_IEXEC)
yt_worker.__file__ = os.path.join(_fake_dir, "yt_worker.py")
yt_worker._QJS_CACHE = {"path": None, "checked": False}
p = yt_worker._qjs_path()
check("D2. _qjs_path нашёл qjs рядом с модулем", p == fake_qjs, str(p))

opts = yt_worker.js_runtime_opts({"format": "ba"})
check("D3. js_runtimes подмешан с путём бандла",
      opts.get("js_runtimes") == {"quickjs": {"path": fake_qjs}}, str(opts.get("js_runtimes")))

user_opts = {"js_runtimes": {"quickjs": {"path": "/custom/qjs"}}}
opts2 = yt_worker.js_runtime_opts(user_opts)
check("D4. пользовательская опция ценнее бандла",
      opts2.get("js_runtimes") == user_opts["js_runtimes"], str(opts2))

ver = yt_worker._qjs_version()
check("D5. версия рантайма читается ('QuickJS-ng version 0.18.0')",
      "QuickJS-ng" in ver and "0.18.0" in ver, str(ver))

# D8: cmd_download ДОЛЖЕН подмешивать js_runtimes в opts перед yt_dlp —
# проверяем через фейковый yt_dlp, ловящий opts конструктора
import types  # noqa: E402
_captured = {}


class _FakeYDL:
    def __init__(self, opts, *a, **kw):
        _captured.update(opts or {})

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def extract_info(self, url, download=True):
        raise RuntimeError("stop-here")


sys.modules["yt_dlp"] = types.SimpleNamespace(YoutubeDL=_FakeYDL)
yt_worker._QJS_CACHE = {"path": fake_qjs, "checked": True}
try:
    res = yt_worker.cmd_download({"url": "https://www.youtube.com/watch?v=x1234567890",
                                  "base_path": "/tmp/ytm_fake_dl", "opts": {}})
    ok = (_captured.get("js_runtimes") == {"quickjs": {"path": fake_qjs}})
except Exception as e:
    ok, _err = False, repr(e)
finally:
    sys.modules.pop("yt_dlp", None)
    yt_worker._QJS_CACHE = {"path": None, "checked": False}
check("D8. cmd_download подмешивает js_runtimes в opts воркера", ok,
      str(_captured.get("js_runtimes")) + locals().get("_err", ""))

os.remove(fake_qjs)
os.rmdir(_fake_dir)
yt_worker.__file__ = _yt_worker_file_backup
yt_worker._QJS_CACHE = {"path": None, "checked": False}
check("D6. qjs удалён -> _qjs_path снова None (без PATH-обмана)", yt_worker._qjs_path() is None,
      str(yt_worker._qjs_path()))

cv = yt_worker.cmd_version({})
check("D7. cmd_version отдаёт и yt-dlp, и js_runtime ключи",
      "version" in cv and "js_runtime" in cv, str(sorted(cv.keys())))

# ============================================================
print("--- E. Метки UI и совместимость ключа источника ---")
check("E1. SOURCES: ('YouTube Music', 'youtube', 'YTM')",
      '("YouTube Music", "youtube", "YTM")' in main_src)
check("E2. бейдж карточки — YouTube Music",
      '"youtube": ("YouTube Music"' in main_src)
check("E3. ключ источника не переименован (cache/избранное совместимы)",
      'f"youtube_{tid}"' in main_src and '"youtube": ("YouTube Music", COLORS["accent_yt"]' in main_src)
check("E4. set_js_ok/set_js_missing в RU и EN (+ использование в ⚙)",
      main_src.count('"set_js_ok":') == 2 and main_src.count('"set_js_missing":') == 2
      and 'set_js_ok", js_runtime' in main_src,
      str(main_src.count('"set_js_ok":')))
check("E5. VERSION == 1.4.15", 'VERSION = "1.4.15"' in main_src)

req_src = open(os.path.join(BASE, "requirements.txt"), encoding="utf-8").read()
check("E6. requirements содержит yt-dlp-ejs==0.9.0", "yt-dlp-ejs==0.9.0" in req_src)
spec_src = open(os.path.join(BASE, "packaging", "music_player.spec"), encoding="utf-8").read()
check("E7. спека собирает yt_dlp_ejs и qjs",
      '"yt_dlp_ejs"' in spec_src and 'packaging", "qjs"' in spec_src)

# ============================================================
print("--- F. Живой InnerTube-поиск (сеть; нет сети — SKIP) ---")
live_ok = True
try:
    res_en = ya._ytmusic_search("abba dancing queen", limit=15)
    if not res_en:
        live_ok = False
        print("SKIP: живая выдача YTM пуста (сеть/стена) — живая часть пропущена")
except Exception as e:
    live_ok = False
    print(f"SKIP: сеть недоступна ({str(e)[:60]}) — живая часть пропущена")
if live_ok:
    check("F1. EN-запрос: >= 5 треков", len(res_en) >= 5, str(len(res_en)))
    ids_ok = all(len(t["id"]) == 11 and not t["id"].startswith(("UC", "PL", "MPRE")) for t in res_en)
    check("F2. все id — видео", ids_ok)
    n_chn = sum(1 for t in res_en if t["artist_id"].startswith("UC"))
    check("F3. канал артиста у >= 60%", n_chn >= 0.6 * len(res_en), f"{n_chn}/{len(res_en)}")
    n_dur = sum(1 for t in res_en if t["duration"] > 0)
    if n_dur == 0 and len(res_en) > 0:
        # v1.4.13: YTM иногда отдаёт вариант выдачи из одних Song-строк, у тех
        # НЕТ длительности вообще (v1.4.9 зафиксировал: там «N plays»). Такой
        # ответ — легальное поведение бэкенда, а не регресс кода: как и
        # пустая выдача, честно SKIP'ается, чтобы живой чек не флейтил в CI.
        print("SKIP: выдача без длительностей (вариант ответа YTM) — F4 пропущен")
    else:
        check("F4. длительность у >= 2 треков", n_dur >= 2, str(n_dur))
    res_ru = ya._ytmusic_search("кино звезда по имени солнце", limit=10)
    check("F5. кириллический запрос: >= 3 треков", len(res_ru) >= 3, str(len(res_ru)))
    ru_ok = all(t["source"] == "youtube" for t in res_ru)
    check("F6. кириллические результаты — source youtube", ru_ok)

# ============================================================
print(f"\n=== ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} ===")
if FAIL:
    print("Провалены:")
    for name in FAIL:
        print("  -", name)
sys.exit(1 if FAIL else 0)
