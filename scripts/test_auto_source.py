# -*- coding: utf-8 -*-
"""Честный стенд v1.4.5 «Авто-источник» — опция в ⚙ (config.queue.auto_source).

Баг пользователя: трек не скачивается со своего источника (18+/гео/сбой) и
fallback пропускал его — хотя та же песня лежит на другом источнике.

Реальная механика: настоящее приложение (Xvfb), настоящие ветки
_request_fallback/_play_track_worker/_pf_download_track, источники —
in-memory стабы с записью вызовов (сеть не нужна).

Сценарии:
  T1. YouTube-трек не скачался (download_track -> None), SoundCloud находит
      ту же песню (артист+название+длительность в допуске) -> играем её:
      трек добавлен в current_results, статус «⟳ YOUTUBE … SOUNDCLOUD»,
      поток воспроизведения ушёл на soundcloud, tried-набор отмечен.
  T2. Опция ВЫКЛЮЧЕНА -> подмены нет, ровно старый fallback: следующий трек,
      поиски источников не дёргаются.
  T3. Ни один источник не нашёл совпадение -> честный статус «⟳ Той же песни
      … нет», затем старый путь — следующий трек; каждый источник опрошен
      по одному разу.
  T4. Guard длительности (урок NetEase): кандидат SC с длительностью вне
      допуска (+60с при допуске 24с) — НЕ считается той же песней; swap
      уходит на Audius, где длительность сходится.
  T5. Цепочка без повторов: SC-замена тоже сломалась -> второй fallback
      ищет на Audius, SoundCloud НЕ перезапрашивается (tried-набор).
  T6. Сличение названий: «- Topic»-канал, «(Official Video)», «feat.» —
      нормализация сводит к одной песне; чужая песня с другим названием
      не проходит порог.
  T7. Экспорт (_pf_download_track): свой источник не дал файл -> качает ту же
      песню с другого; при выключенной опции — None без подмен.
  T8. Конфиг: queue.auto_source=False читается при старте (по умолчанию ВКЛ);
      строки i18n есть в RU и EN.

Мутационная проверка (scripts/mutate_auto_source.sh): m1 — дефолт опции
False; m2 — хук в _request_fallback удалён; m3 — guard длительности снят;
m4 — exclude=tried удалён (источники перезапрашиваются). Каждый мутант
ОБЯЗАН дать КРАСНЫЙ стенд, после восстановления — ЗЕЛЁНЫЙ.
Запуск: xvfb-run -a python3 scripts/test_auto_source.py
"""
import os
import sys
import time
import tempfile

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import requests
from soundcloud_api import SoundCloudAPI
from audius_api import AudiusAPI
from hearthis_api import HearThisAPI
from youtube_api import YouTubeAPI


def _sc_stub(self):
    self.client_id = None
    self.s = requests.Session()


def _au_stub(self):
    self._active_endpoint = None


def _hh_stub(self):
    self.s = requests.Session()


def _yt_stub(self):
    self.s = requests.Session()


SoundCloudAPI._init_client_id = _sc_stub
AudiusAPI._select_endpoint = _au_stub
HearThisAPI.__init__ = _hh_stub
YouTubeAPI.__init__ = _yt_stub

import tkinter as tk
import main as M

# Тест не пишет настоящий config.json
M.save_config = lambda cfg: None
# Модальные диалоги ошибок под Xvfb блокируют pump — записываем и пропускаем
ERRORS = []
M.messagebox.showerror = lambda *a, **k: ERRORS.append(a)
M.messagebox.showwarning = lambda *a, **k: ERRORS.append(a)

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


# ============ стабы источников ============
class ApiStub:
    """Источник в памяти: search -> выдача, get_stream_url -> url | None.
    Все вызовы записываются (search_calls/get_stream_calls по источнику).
    client_id как у реального API — старый fallback-путь (_get_recommended)
    его читает."""

    client_id = None

    def __init__(self, source, results=None, stream_url=None):
        self.source = source
        self._results = results or []
        self._stream_url = stream_url or ("https://stream/%s" % source)
        self.search_calls = []
        self.stream_calls = []

    def search(self, query, limit=20):
        self.search_calls.append(query)
        return list(self._results)

    def get_stream_url(self, tid, *a, **kw):
        self.stream_calls.append(tid)
        return self._stream_url


class YouTubeStub(ApiStub):
    client_id = None

    def __init__(self, download_result=None, results=None):
        super().__init__("youtube", results=results or [], stream_url=None)
        self._download_result = download_result
        self.download_calls = []

    def download_track(self, url, base, **kw):
        self.download_calls.append(url)
        return self._download_result


class FakeAudioPlayer:
    def __init__(self):
        from audio_player import AudioPlayer as _Real
        real = object.__new__(_Real)
        self.__dict__.update({k: v for k, v in real.__dict__.items()})
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.cache_dir = tempfile.mkdtemp(prefix="as_cache_")
        self.on_track_end = None
        self.volume = 0.7
        self.stop_calls = 0
        self.url_result = True      # play_url: успех?
        self.file_result = True
        self.prefetch_map = {}      # url -> путь | None
        self.prefetch_calls = []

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

    def resume(self):
        pass

    def stop(self):
        self.stop_calls += 1

    def set_volume(self, v):
        self.volume = v

    def play_file(self, path, track=None, **kw):
        self.current_track = track
        self.is_playing = bool(self.file_result)
        return self.file_result

    def play_url(self, url, track=None, **kw):
        self.current_track = track
        self.is_playing = bool(self.url_result)
        return self.url_result

    def prefetch_url(self, url, track=None, cancel_check=None, **kw):
        self.prefetch_calls.append((url, track.get("source") if track else None))
        out = self.prefetch_map.get(url)
        if out:
            with open(out, "wb") as f:
                f.write(b"x" * (150 * 1024))
        return out

    def trim_cache(self):
        pass

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakeAudioPlayer


def boot(config=None):
    """Чистый экземпляр приложения с переданным конфигом."""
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


def t(src, tid, artist="Test Artist", title="Test Song", dur=200000):
    return {"id": tid, "source": src, "artist": artist, "title": title,
            "duration": dur, "duration_str": "3:20",
            "url": f"https://ex/{src}/{tid}"}


def make_stubs(mp, sc=None, au=None, hh=None, yt=None):
    mp.sc_api = sc if sc is not None else ApiStub("soundcloud")
    mp.au_api = au if au is not None else ApiStub("audius")
    mp.hh_api = hh if hh is not None else ApiStub("hearthis")
    mp.yt_api = yt if yt is not None else YouTubeStub()
    return mp.sc_api, mp.au_api, mp.hh_api, mp.yt_api


statuses = []


def record_status(mp):
    orig = mp._ui_set_status

    def wrap(text):
        statuses.append(text)
        orig(text)
    mp._ui_set_status = wrap


# ============================================================
print("--- T0. Опция и строки ---")
root0, mp0 = boot()
check("T0.1 по умолчанию auto_source ВКЛ", mp0.auto_source is True, str(mp0.auto_source))
check("T0.2 tried-набор инициализирован", isinstance(mp0._as_tried, dict))
check("T0.3 RU-строка опции", "Авто-источник" in mp0.t("set_auto_source"), mp0.t("set_auto_source"))
check("T0.4 RU-строка подмены", "тот же трек с {}" in mp0.t("auto_source_swap"), mp0.t("auto_source_swap"))
check("T0.5 RU-строка отсутствия", "нет" in mp0.t("auto_source_none"), mp0.t("auto_source_none"))
root0.destroy()

# ============================================================
print("--- T1. YouTube сломался -> та же песня со SoundCloud ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc = ApiStub("soundcloud", results=[t("soundcloud", "sc_1")])
au, hh, yt = ApiStub("audius"), ApiStub("hearthis"), YouTubeStub(download_result=None)
make_stubs(mp, sc, au, hh, yt)
yt_track = t("youtube", "yt_1")
mp.current_results = [yt_track]
mp.current_track_idx = 0
mp._request_fallback(yt_track, 0, "test: yt download failed")
pump(root, 2.0)
check("T1.1 замена добавлена в список", len(mp.current_results) == 2, str(len(mp.current_results)))
check("T1.2 источник замены — soundcloud", mp.current_results[1].get("source") == "soundcloud",
      str(mp.current_results[1]))
check("T1.3 играет замена (idx)", mp.current_track_idx == 1, str(mp.current_track_idx))
check("T1.4 статус показывает подмену", any("⟳" in s and "SOUNDCLOUD" in s for s in statuses),
      str(statuses))
check("T1.5 SoundCloud искал «Test Artist Test Song»",
      sc.search_calls == ["Test Artist Test Song"], str(sc.search_calls))
song_key = mp._song_key(yt_track)
check("T1.6 tried-набор {youtube, soundcloud}",
      mp._as_tried.get(song_key) == {"youtube", "soundcloud"}, str(mp._as_tried))
check("T1.7 поток воспроизведения взял url у SC",
      sc.stream_calls == ["sc_1"], str(sc.stream_calls))
check("T1.8 цепочка не дошла до YouTube-поиска при живом SC",
      yt.search_calls == [], str(yt.search_calls))
root.destroy()

# ============================================================
print("--- T2. Опция выключена -> старый fallback без подмен ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc, au, hh, yt = make_stubs(mp)  # все пустые
mp.auto_source = False
t1, t2 = t("audius", "au_f1"), t("audius", "au_f2")
mp.current_results = [t1, t2]
mp.current_track_idx = 0
mp._request_fallback(t1, 0, "test: opt off")
pump(root, 2.0)
check("T2.1 подмены нет — список не вырос", len(mp.current_results) == 2, str(len(mp.current_results)))
check("T2.2 поиски не дёргались", sc.search_calls == [] and au.search_calls == [], 
      f"{sc.search_calls} {au.search_calls}")
check("T2.3 старый fallback: следующий трек",
      any("Следующий трек" in s for s in statuses), str(statuses))
check("T2.4 играет следующий трек", mp.current_track_idx == 1, str(mp.current_track_idx))
root.destroy()

# ============================================================
print("--- T3. Совпадений нет нигде -> честный статус + следующий трек ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc, au, hh, yt = make_stubs(mp)  # все пустые
t1, t2 = t("soundcloud", "sc_n1"), t("audius", "au_n2")
mp.current_results = [t1, t2]
mp.current_track_idx = 0
mp._request_fallback(t1, 0, "test: nothing anywhere")
pump(root, 2.0)
check("T3.1 честный статус отсутствия", any("Той же песни" in s for s in statuses), str(statuses))
check("T3.2 цепочка опросила остальные 3 источника по одному разу (свой не опрашивается)",
      sc.search_calls == [] and au.search_calls == ["Test Artist Test Song"]
      and hh.search_calls == ["Test Artist Test Song"] and yt.search_calls == ["Test Artist Test Song"],
      f"sc={sc.search_calls} au={au.search_calls} hh={hh.search_calls} yt={yt.search_calls}")
check("T3.3 дальше старый путь — следующий трек",
      any("Следующий трек" in s for s in statuses), str(statuses))
check("T3.4 играет следующий трек", mp.current_track_idx == 1, str(mp.current_track_idx))
root.destroy()

# ============================================================
print("--- T4. Guard длительности: не та песня отвергается ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc_bad = t("soundcloud", "sc_bad", dur=260000)   # +60с вне допуска 24с
sc = ApiStub("soundcloud", results=[sc_bad])
au = ApiStub("audius", results=[t("audius", "au_ok", dur=201000)])  # в допуске
hh, yt = ApiStub("hearthis"), YouTubeStub()
make_stubs(mp, sc, au, hh, yt)
mp.recommend_on_end = False  # подмена обязана сработать сама, без спасения «рекомендацией»
yt_track = t("youtube", "yt_g1")
mp.current_results = [yt_track]
mp._request_fallback(yt_track, 0, "test: duration guard")
pump(root, 2.0)
check("T4.1 SWAP уходит на audius, не на SC с чужой длительностью",
      len(mp.current_results) == 2 and mp.current_results[1].get("source") == "audius",
      str([r.get("source") for r in mp.current_results]))
check("T4.2 SC-кандидат не попал в очередь",
      all(r.get("id") != "sc_bad" for r in mp.current_results), str(mp.current_results))
root.destroy()

# ============================================================
print("--- T4b. Только плохой кандидат: отклоняется, честное «нет» ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc_only_bad = ApiStub("soundcloud", results=[t("soundcloud", "sc_b1", dur=260000)])  # +60с вне допуска
make_stubs(mp, sc_only_bad, ApiStub("audius"), ApiStub("hearthis"), YouTubeStub())
mp.recommend_on_end = False   # иначе старый fallback схватит плохого кандидата как «рекомендацию»
yt_track = t("youtube", "yt_b1")
mp.current_results = [yt_track]
mp._request_fallback(yt_track, 0, "test: only bad candidate")
pump(root, 2.0)
check("T4b.1 плохой кандидат не попал в очередь", len(mp.current_results) == 1,
      str([r.get("id") for r in mp.current_results]))
check("T4b.2 честный статус отсутствия", any("Той же песни" in s for s in statuses), str(statuses))
check("T4b.3 подмены не было (ни один stream не запрашивался)",
      sc_only_bad.stream_calls == [], str(sc_only_bad.stream_calls))
root.destroy()

# ============================================================
print("--- T5. Цепочка: SC-замена сломалась -> Audius, SC/YT не перезапрашиваются ---")
root, mp = boot()
statuses.clear()
record_status(mp)
sc = ApiStub("soundcloud", results=[t("soundcloud", "sc_c1")])
# сильный YT-кандидат (идеальный текст+длительность) — но youtube уже пробован
# в раунде 1 и обязан исключаться tried-набором, иначе цепочка ходит по кругу
yt = YouTubeStub(download_result=None, results=[t("youtube", "yt_c2")])
au = ApiStub("audius", results=[t("audius", "au_c1", dur=199000)])  # чуть хуже по длительности
hh = ApiStub("hearthis")
make_stubs(mp, sc, au, hh, yt)
yt_track = t("youtube", "yt_c1")
mp.current_results = [yt_track]
mp._request_fallback(yt_track, 0, "test: chain 1")
pump(root, 2.0)
check("T5.1 первая подмена — на soundcloud (SC жив, играет)",
      len(mp.current_results) == 2 and mp.current_results[1].get("id") == "sc_c1"
      and mp.current_track_idx == 1,
      str([(r.get("id"), mp.current_track_idx) for r in mp.current_results]))
sc_n_before = len(sc.search_calls)
# Фаза 2: SC сломался — та же механика, что у живого плеера (stream_url None
# -> _request_fallback глубины 1): подмены ищут дальше по tried-набору
sc._stream_url = None
mp._request_fallback(mp.current_results[1], 1, "test: chain 2 (sc сломался)")
pump(root, 2.0)
check("T5.2 вторая подмена — на audius, а не на уже пробованный youtube",
      len(mp.current_results) == 3 and mp.current_results[2].get("source") == "audius",
      str([r.get("source") for r in mp.current_results]))
check("T5.3 SoundCloud не перезапрашивался (tried-набор)",
      len(sc.search_calls) == sc_n_before, f"{sc.search_calls}")
check("T5.4 в очереди нет дублей замены",
      sum(1 for r in mp.current_results if r.get("id") == "au_c1") == 1,
      str([r.get("id") for r in mp.current_results]))
root.destroy()

# ============================================================
print("--- T6. Сличение названий между источниками ---")
root, mp = boot()
sc_result = t("soundcloud", "sc_x1", artist="Test Artist", title="Test Song (Official Video)")
sc = ApiStub("soundcloud", results=[sc_result])
au, hh, yt = ApiStub("audius"), ApiStub("hearthis"), YouTubeStub()
make_stubs(mp, sc, au, hh, yt)
odd_track = t("youtube", "yt_x1", artist="Test Artist - Topic", title="Test Song feat. Somebody")
key = mp._song_key(odd_track)
check("T6.1 «- Topic» и «feat.» нормализуются в один ключ",
      key == mp._song_key(t("soundcloud", "sc_x2")), f"{key}")
alt = mp._find_on_other_sources(odd_track, exclude={"youtube"})
check("T6.2 «(Official Video)» не мешает совпадению", alt is not None and alt.get("id") == "sc_x1",
      str(alt))
foreign = t("soundcloud", "sc_x3", artist="Other Artist", title="Completely Different Song")
sc2 = ApiStub("soundcloud", results=[foreign])
make_stubs(mp, sc2, ApiStub("audius"), ApiStub("hearthis"), YouTubeStub())
check("T6.3 чужая песня не проходит порог",
      mp._find_on_other_sources(odd_track, exclude={"youtube"}) is None)
root.destroy()

# ============================================================
print("--- T7. Экспорт: свой источник не дал файл -> тот же трек с другого ---")
root, mp = boot()
sc = ApiStub("soundcloud", results=[t("soundcloud", "sc_e1")])
au_broken = ApiStub("audius")          # stream_url None -> прямой путь None
au_broken._stream_url = None
hh, yt = ApiStub("hearthis"), YouTubeStub()
make_stubs(mp, sc, au_broken, hh, yt)
pf_path = os.path.join(mp.player.cache_dir, "exported_from_sc.mp3")
mp.player.prefetch_map = {"https://stream/soundcloud": pf_path}
track = t("audius", "au_e1")
out = mp._pf_download_track(track)
check("T7.1 экспорт получил файл с подменённого источника",
      out == pf_path and os.path.exists(pf_path), str(out))
check("T7.2 закачка шла через SoundCloud-url",
      mp.player.prefetch_calls and mp.player.prefetch_calls[0][0] == "https://stream/soundcloud",
      str(mp.player.prefetch_calls))
# выключенная опция — подмены нет
mp.auto_source = False
mp.player.prefetch_calls.clear()
out2 = mp._pf_download_track(t("audius", "au_e2"))
check("T7.3 опция выкл: None без подмен", out2 is None, str(out2))
check("T7.4 опция выкл: prefetch не звался", mp.player.prefetch_calls == [],
      str(mp.player.prefetch_calls))
root.destroy()

# ============================================================
print("--- T8. Конфиг: queue.auto_source=False читается ---")
root8, mp8 = boot(config={"queue": {"auto_source": False}})
check("T8.1 опция из конфига", mp8.auto_source is False, str(mp8.auto_source))
root8.destroy()

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
