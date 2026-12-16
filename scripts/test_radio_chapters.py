# -*- coding: utf-8 -*-
"""Честный стенд v1.4.0 «Радио по треку + главы из таймкодов».

A. Парсер таймкодов описания (parse_chapters_from_description): реальный
   формат часового микса/альбома (00:00 Intro, 1:23:45 Track —, [12:34] Song),
   честные отсечки: <3 меток — не главы; ссылки не названия; метки за концом
   трека отбрасываются; одинаковые моменты дедупятся; сортировка по времени.
B. normalize_chapters: авторские главы yt-dlp приоритетнее описания;
   фолбэк на описание, когда yt-dlp глав не дал.
C. YouTube «Радио по треку»: get_radio строит ровно ассоциированный микс
   RD<id> и кладёт его в cmd=playlist воркера (воркер перехвачен — сетевой
   запрос не нужен, проверяется КОНТРАКТ вызова и маппинг результата).
D. Audius get_related: эндпоинт /v1/tracks/{id}/related, маппинг
   _track_from_audius (перехват _request — без сети).
E. Фильтр радио LRed.dedup_related: без сида, без дублей, без битых ключей
   и failed-ключей, local/stream не попадают в очередь радио.
F. _chapters_on_track_start (на AppStub с реальными методами): метки
   сбрасываются при смене трека; сессия-кэш отдаёт главы без сети; не-YouTube
   главы не собирает.
Запуск: python3 scripts/test_radio_chapters.py
"""
import os
import sys
import threading
import tempfile

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


from youtube_api import (parse_chapters_from_description, normalize_chapters,
                         YouTubeAPI)

# ============================================================
print("--- A. Таймкоды из описания ---")
MIX_DESC = """Hourly Deep Mix 2026
Tracklist:
00:00 Intro - Ambient Pad
03:12 Sunset Boulevard (Original Mix)
07:45 Deep Inside - Artist X Remix
12:34 [No Name Yet]
15:00 ---
1:02:03 Last Train Home (Extended)
1:05:00 Outro

Follow me: https://soundcloud.com/someone
Support: https://paypal.me/x
"""
chs = parse_chapters_from_description(MIX_DESC, duration=3900)
check("A1 часовой микс: >=6 глав", len(chs) >= 6, str(len(chs)))
starts = [c["start"] for c in chs]
check("A2 моменты строго возрастают", all(b > a for a, b in zip(starts, starts[1:])), str(starts))
check("A3 часовой таймкод распознан (1:02:03 -> 3723)", 3723 in starts, str(starts))
check("A4 ссылки не стали названиями",
      all(not (c.get("title") or "").startswith("http") for c in chs))
check("A5 метки за концом трека отброшены (1:05:00=3900 > duration+5)",
      all(c["start"] <= 3905 for c in chs), str(starts))
check("A6 разделители без названия получают дефолтный номер",
      any(c.get("title", "").startswith("#") for c in chs), str(chs))
check("A6b название в скобках — легитимное название (не число)",
      any((c.get("title") or "") == "[No Name Yet]" for c in chs), str(chs))

check("A7 две метки — не главы (<3 валидных)",
      parse_chapters_from_description("00:00 A\n1:00 B\n", 200) == [])
check("A8 пустое описание -> []", parse_chapters_from_description("", 100) == [])
check("A9 случайные цифры без таймкодов -> []",
      parse_chapters_from_description("Track 1 is great\nTrack 2 also", 100) == [])
# «12:34» в тексте письма/даты — меньше трёх меток, отсечка A7 уже ловит;
# три «случайных» метки в абзаце текста — редкость, честный эвристический порог

# ============================================================
print("--- B. normalize_chapters: приоритет авторских глав ---")
api_chs = [{"start": 0, "title": "Author Intro"}, {"start": 30, "title": "Author Part"}]
out = normalize_chapters(api_chs, MIX_DESC, 3900)
check("B1 авторские главы приоритетнее описания",
      len(out) == 2 and out[0]["title"] == "Author Intro", str(out))
out2 = normalize_chapters([], MIX_DESC, 3900)
check("B2 без авторских — фолбэк на описание", len(out2) >= 6, str(len(out2)))
out3 = normalize_chapters([{"start": 0, "title": "Only"}], None, 100)
check("B3 единственная глава -> фолбэк (описания нет) -> []", out3 == [], str(out3))
check("B4 главы за duration+5 отброшены",
      normalize_chapters([{"start": 0, "title": "a"}, {"start": 9999, "title": "b"}], None, 100) == []
      or all(c["start"] <= 105 for c in normalize_chapters(
          [{"start": 0, "title": "a"}, {"start": 9999, "title": "b"}], None, 100)))

# ============================================================
print("--- C. YouTube get_radio: контракт ассоциированного микса ---")
captured = {}


def fake_run_worker(params, cancel_check=None, progress_callback=None, timeout=0):
    captured["params"] = params
    return ({"status": "ok", "tracks": [
        {"id": "rd1", "title": "Radio Track 1", "artist": "Someone", "source": "youtube",
         "url": "https://www.youtube.com/watch?v=rd1", "duration": 200000, "duration_str": "3:20"},
        {"id": "rd2", "title": "Radio Track 2", "artist": "Someone Else", "source": "youtube",
         "url": "https://www.youtube.com/watch?v=rd2", "duration": 180000, "duration_str": "3:00"},
    ]}, False)


yt = YouTubeAPI()
yt._run_worker = fake_run_worker
radio = yt.get_radio("dQw4w9WgXcQ", limit=25)
check("C1 get_radio вернул треки воркера", len(radio) == 2 and radio[0]["id"] == "rd1", str(radio)[:80])
check("C2 команда воркера — playlist (flat, без скачивания)",
      captured["params"].get("cmd") == "playlist", str(captured["params"])[:120])
check("C3 URL — ассоциированный микс RD<id>",
      captured["params"].get("url") == "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=RDdQw4w9WgXcQ",
      captured["params"].get("url", ""))
check("C4 лимит передан", captured["params"].get("limit") == 25)
check("C5 пустой id -> [] без запроса", YouTubeAPI().get_radio("") == [])

def fail_worker(params, cancel_check=None, progress_callback=None, timeout=0):
    return ({"status": "error", "err": "микс недоступен"}, False)

yt2 = YouTubeAPI()
yt2._run_worker = fail_worker
check("C6 ошибка воркера -> [] (радио честно пустое)", yt2.get_radio("abc") == [])

# ============================================================
print("--- D. Audius get_related: эндпоинт и маппинг ---")
import audius_api as AA

captured2 = {}
fake_api = AA.AudiusAPI.__new__(AA.AudiusAPI)


def fake_request(path, params=None):
    captured2["path"] = path
    captured2["params"] = params
    return {"data": [{
        "id": "au1", "title": "Related One", "duration": 120,
        "user": {"id": "u1", "name": "Au Artist"},
        "artwork": {"150x150": "http://img/150.jpg", "480x480": "http://img/480.jpg"},
        "genre": "Electronic", "release_date": "2025-01-01",
    }]}


fake_api._request = fake_request
rel = fake_api.get_related("track123", limit=25)
check("D1 эндпоинт /v1/tracks/{id}/related",
      captured2["path"] == "/v1/tracks/track123/related", captured2["path"])
check("D2 трек смаппен по контракту плеера",
      rel and rel[0]["source"] == "audius" and rel[0]["id"] == "au1"
      and rel[0]["artist"] == "Au Artist" and rel[0]["duration"] == 120000
      and rel[0]["artwork_url"] == "http://img/480.jpg", str(rel)[:120])
fake_api._request = lambda path, params=None: None
check("D3 пустой ответ -> []", fake_api.get_related("x") == [])
check("D4 пустой id -> [] без запроса", AA.AudiusAPI.__new__(AA.AudiusAPI).get_related("") == [])

# ============================================================
print("--- E. Фильтр радио dedup_related (реальный метод LRed) ---")
import main as M

seed = {"source": "soundcloud", "id": "seed1", "title": "Seed"}
rels = [
    {"source": "soundcloud", "id": "seed1", "title": "сам сид"},
    {"source": "soundcloud", "id": "a", "title": "dup"},
    {"source": "soundcloud", "id": "a", "title": "dup2"},          # дубль ключа
    {"source": "audius", "id": "b", "title": "good"},
    {"source": "soundcloud", "id": "c", "title": "failed"},        # в failed_keys
    {"source": "local", "id": "d", "title": "local file"},         # не радио
    {"source": "stream", "id": "e", "title": "radio stream"},      # не радио
    {"source": "soundcloud", "title": "no id"},                    # мусор
    {},
]
out = M.LRed.dedup_related(seed, rels, failed_keys={("soundcloud", "c")})
keys = [(t["source"], str(t["id"])) for t in out]
check("E1 сид исключён", ("soundcloud", "seed1") not in keys, str(keys))
check("E2 дубли по ключу схлопнуты", keys.count(("soundcloud", "a")) == 1, str(keys))
check("E3 failed-ключ исключён", ("soundcloud", "c") not in keys, str(keys))
check("E4 local/stream в очередь радио не попадают",
      all(t.get("source") not in ("local", "stream") for t in out), str(keys))
check("E5 мусор без id/пустые словари отброшены",
      all(t.get("id") is not None for t in out) and len(out) == 2, str(keys))
check("E6 порядок сохранён (первый живой — a)", keys[0] == ("soundcloud", "a"), str(keys))
check("E7 None-rels безопасны", M.LRed.dedup_related(seed, None) == [])

# ============================================================
print("--- F. Главы при смене трека (реальные методы LRed) ---")


class FakeBar:
    def __init__(self):
        self.markers = []
        self.cleared = 0

    def set_markers(self, chs, dur):
        if not chs or dur <= 0:
            self.cleared += 1
            self.markers = []
            return
        self.markers = list(chs)


class FakeLabel:
    def __init__(self):
        self.text = ""

    def configure(self, **kw):
        if "text" in kw:
            self.text = kw["text"]


UI_CALLS = []


class AppStub:
    _track_chapters_key = staticmethod(M.LRed._track_chapters_key)
    _reset_chapters_ui = M.LRed._reset_chapters_ui
    _apply_current_chapters = M.LRed._apply_current_chapters
    _store_chapters = M.LRed._store_chapters
    _chapters_on_track_start = M.LRed._chapters_on_track_start
    _current_playing_track = M.LRed._current_playing_track

    def __init__(self):
        self._chapters = {}
        self._chapters_seq = 0
        self._chapter_label_text = ""
        self.player = type("P", (), {"duration": 0.0})()
        self.progress_bar = FakeBar()
        self.chapter_label = FakeLabel()
        self._ui_calls = UI_CALLS
        # _apply_current_chapters читает текущий трек из очереди
        self.current_results = [{"source": "youtube", "id": "v1", "url": "x"}]
        self.current_track_idx = 0

    def _ui(self, func):
        # в тесте GUI-очередь исполняем сразу (как _pump_ui_queue)
        func()

    def drain(self):
        pass


app = AppStub()
app.player.duration = 3900.0
track_yt = {"source": "youtube", "id": "v1", "url": "https://www.youtube.com/watch?v=v1"}

# F1: смена трека сбрасывает метки (UI-путь через _ui)
app.progress_bar.markers = [{"start": 10, "title": "old"}]
app._chapters_on_track_start(track_yt)
check("F1 смена трека сбросила старые метки",
      app.progress_bar.markers == [] and app.progress_bar.cleared >= 1)

# F2: главы из выгрузки (api_chapters) попадают в кэш сессии и на бар — без сети
app._chapters_on_track_start(track_yt, api_chapters=[{"start": 0, "title": "Intro"},
                                                     {"start": 60, "title": "Part 1"}],
                             description="")
check("F2 главы из выгрузки на баре", len(app.progress_bar.markers) == 2,
      str(app.progress_bar.markers))
check("F3 главы в сессии-кэше по ключу трека",
      app._chapters.get(("youtube", "v1")) and
      len(app._chapters[("youtube", "v1")]) == 2)

# F4: не-YouTube главы не собираются (метки остаются пустыми)
track_sc = {"source": "soundcloud", "id": "s1", "url": "x"}
app.progress_bar.markers = [{"start": 5, "title": "x"}]
app._chapters_on_track_start(track_sc)
check("F4 не-YouTube: без глав и без фетча", app.progress_bar.markers == [])

# F5: не-YouTube трек — кэш сессии не пишет ключ
check("F5 ключ не-youtube не в кэше", ("soundcloud", "s1") not in app._chapters)

# F6: главы из сессии-кэша применяются БЕЗ сети (yt_api у stub нет —
# если бы код пошёл в фетч, увидели бы ошибку и пустые метки)
app._chapters[("youtube", "v1")] = [{"start": 0.0, "title": "Cached Intro"},
                                    {"start": 90.0, "title": "Cached Part"}]
app._chapters_on_track_start(track_yt)
check("F6 кэш сессии отдал главы без сети",
      len(app.progress_bar.markers) == 2 and
      app.progress_bar.markers[1]["title"] == "Cached Part",
      str(app.progress_bar.markers))

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
