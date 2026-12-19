# -*- coding: utf-8 -*-
"""Офлайн-стенд v1.4.6 Last.fm скробблинга: правило, подпись, авторизация,
чистка названий и врезка в плеер. Сеть не нужна — requests.post стабится.

  D1. Правило скроббла Last.fm (>=30с И (>=50% ИЛИ >=240с)):
      полные треки скробблятся, обрывки 10с — нет, 31с половины 100с — нет,
      245с из 400с — да (правило 4 минут), превью 30с (длительность < 30с)
      не скробблится половинкой.
  D2. clean_title: служебные хвосты не уезжают в скроббл
      («Song (Official Video)» -> «Song», «Song feat. X» -> «Song»),
      осмысленные части не режутся.
  D3. Подпись md5: ключи по алфавиту, sk не входит, api_secret в конце —
      ожидаемый хэш считается в тесте независимо и сравнивается.
  D4. Авторизация: gettoken -> токен; getsession (после одобрения юзером)
      -> ключ+имя; отказ API (error в JSON) -> LastFMError.
  D5. scrobble/updateNowPlaying: sk и api_sig в теле, timestamp = время
      НАЧАЛА (правило Last.fm), duration передаётся; без сессии — отказ.
  D6. Врезка в плеер: _on_track_end скробблит предыдущий трек с played из
      player.last_played_seconds; недослушанный (10с из 200с) — не скробблится;
      _lfm_set_enabled без сессии не включает фичу; конфиг пишется.

Мутационная проверка (scripts/mutate_lastfm.sh):
  m1 — правило should_scrobble всегда True (недослушанное скробблится) -> D1/D6 красный;
  m2 — clean_title не режет хвосты -> D2 красный;
  m3 — в подпись вошёл sk (чужой порядок) -> D3 красный.
Запуск: python3 scripts/test_lastfm.py
"""
import hashlib
import os
import sys
import types

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import lastfm as L
from lastfm import LastFMClient, LastFMError, should_scrobble, clean_title

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


# стаб сети: requests.post внутри lastfm
POSTS = []


class FakeResp:
    def __init__(self, body, status=200):
        self._body = body
        self.status_code = status

    def json(self):
        return self._body


RESPONSES = {
    "auth.gettoken": {"token": "tok123"},
    "auth.getsession": {"session": {"key": "sessKEY", "name": "tester"}},
    "track.scrobble": {"scrobbles": {"@attr": {"accepted": 1}}},
    "track.updatenowplaying": {"nowplaying": {}},
}


def fake_post(url, data=None, timeout=None, headers=None):
    POSTS.append({"url": url, "data": dict(data or {})})
    method = (data or {}).get("method", "")
    return FakeResp(RESPONSES.get(method, {}))


L.requests.post = fake_post


# ============ D1. правило скроббла ============
print("--- D1. правило скроббла")
check("D1.1 дослушан целиком", should_scrobble(200, 200) is True)
check("D1.2 10 секунд — нет", should_scrobble(10, 200) is False)
check("D1.3 31с из 100с (меньше половины и 4 минут) — нет",
      should_scrobble(31, 100) is False)
check("D1.4 245с из 400с (больше 4 минут) — да", should_scrobble(245, 400) is True)
check("D1.5 50с из 100с (ровно половина) — да", should_scrobble(50, 100) is True)
check("D1.6 превью 30с: played 30 of 30 — да (половина)",
      should_scrobble(30, 30) is True)
check("D1.7 превью оборвано на 15с — нет", should_scrobble(15, 30) is False)
check("D1.8 ноль — нет", should_scrobble(0, 0) is False)
check("D1.9 без длительности: 100с — нет (честный бар 4 минут)",
      should_scrobble(100, 0) is False)
check("D1.10 без длительности: 241с — да", should_scrobble(241, 0) is True)
check("D1.11 мусор на входе — нет", should_scrobble(None, "abc") is False)

# ============ D2. чистка названий ============
print("--- D2. clean_title")
check("D2.1 (Official Video) отрезан", clean_title("Song (Official Video)") == "Song")
check("D2.2 [HQ] отрезан", clean_title("Song [HQ]") == "Song")
check("D2.3 feat отрезан", clean_title("Song feat. Other Guy") == "Song")
check("D2.4 ft. отрезан", clean_title("Song ft. X") == "Song")
check("D2.5 , feat. отрезан", clean_title("Song, feat. X") == "Song")
check("D2.6 осмысленная скобка не режется",
      clean_title("Song (Acoustic Version)") == "Song (Acoustic Version)")
check("D2.7 пустота не падает", clean_title("") == "")
check("D2.8 None не падает", clean_title(None) == "")

# ============ D3. подпись ============
print("--- D3. подпись md5")
c = LastFMClient("KEY123", "SECRET42", session_key="sessKEY")
params = {"method": "track.scrobble", "api_key": "KEY123", "format": "json",
          "sk": "sessKEY", "artist": "A", "track": "T", "timestamp": "1000"}
sig = c._sign({k: v for k, v in params.items() if k != "format"})
concat = "".join(f"{k}{params[k]}" for k in sorted(params) if k != "format")
expected = hashlib.md5((concat + "SECRET42").encode()).hexdigest()
check("D3.1 подпись = md5(алфавитные ключи + secret)", sig == expected, sig)
check("D3.2 sk участвует в подписи", "sk" in concat)
check("D3.3 format не участвует", "format" not in concat)

# ============ D4. авторизация ============
print("--- D4. авторизация")
tok = c.get_token()
check("D4.1 gettoken вернул токен", tok == "tok123", tok)
url = c.auth_url(tok)
check("D4.2 auth_url ведёт на last.fm с токеном",
      url.startswith("https://www.last.fm/api/auth/") and "token=tok123" in url)
key, name = c.get_session("tok123")
check("D4.3 getsession вернул ключ и имя", key == "sessKEY" and name == "tester")
check("D4.4 в getsession ушёл token в параметрах",
      POSTS[-1]["data"].get("token") == "tok123")

no_key = LastFMClient("", "")
try:
    no_key.get_token()
    check("D4.5 без ключа — отказ", False)
except LastFMError:
    check("D4.5 без ключа — отказ", True)

# отказ API: error в JSON
def failing_post(url, data=None, timeout=None, headers=None):
    return FakeResp({"error": 14, "message": "This token has not yet been authorized"})


L.requests.post = failing_post
try:
    c.get_session("tok123")
    check("D4.6 неодобренный токен — LastFMError", False)
except LastFMError as e:
    check("D4.6 неодобренный токен — LastFMError", "not yet been authorized" in str(e))
L.requests.post = fake_post

# ============ D5. scrobble / now playing ============
print("--- D5. скроббл и now playing")
POSTS.clear()
ok = c.scrobble("Test Artist", "My Song (Official Video)", started_at=1700000000,
                album="Album X", duration_s=200)
check("D5.1 scrobble True", ok is True)
d = POSTS[-1]["data"]
check("D5.2 sk в теле", d.get("sk") == "sessKEY")
check("D5.3 api_sig в теле", "api_sig" in d)
check("D5.4 timestamp = время начала", d.get("timestamp") == "1700000000")
check("D5.5 название почищено", d.get("track") == "My Song")
check("D5.6 duration передан", d.get("duration") == "200")
check("D5.7 album передан", d.get("album") == "Album X")

POSTS.clear()
ok = c.update_now_playing("A", "T", album="", duration_s=180)
check("D5.8 now playing True", ok is True)
check("D5.9 метод updatenowplaying",
      POSTS[-1]["data"].get("method") == "track.updatenowplaying")

c2 = LastFMClient("KEY123", "SECRET42", session_key="")
check("D5.10 без сессии — честный отказ без похода в сеть",
      c2.scrobble("A", "T") is False)
check("D5.11 authorized только с сессией",
      c.authorized is True and c2.authorized is False)
check("D5.12 ready без сессии True (авторизация возможна)",
      c2.ready is True)

# ============ D6. врезка в плеер ============
print("--- D6. врезка в main")
import tkinter as tk
import main as M

M.save_config = lambda cfg: None
M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.showinfo = lambda *a, **k: None

SCROBBLED = []


class FakeClient:
    def __init__(self):
        self.authorized = True

    def update_now_playing(self, artist, title, album="", duration_s=0):
        SCROBBLED.append(("np", artist, title))
        return True

    def scrobble(self, artist, title, started_at=None, album="", duration_s=0):
        SCROBBLED.append(("sc", artist, title, round(started_at or 0), round(duration_s)))
        return True


root = tk.Tk()
root.withdraw()
mp = M.LRed(root)

cfg = M.load_config()
check("D6.1 дефолт gapless ВЫКЛ", mp.gapless_enabled is False)
check("D6.2 дефолт lastfm секция в конфиге",
      isinstance(cfg.get("lastfm"), dict) and cfg["lastfm"].get("enabled") is False)

# фича включена, клиент — стаб
mp._lfm_enabled = True
mp._lastfm_client = lambda session=None: FakeClient()
mp._lfm_prev_track = {"artist": "Prev Artist", "title": "Prev Song",
                      "source": "soundcloud", "id": "1", "duration": 200000}
mp._lfm_track_started = 1700000000
mp.player.last_played_seconds = 150.0
SCROBBLED.clear()
mp._on_track_end()
check("D6.3 конец трека -> скроббл предыдущего",
      any(s[0] == "sc" and s[1] == "Prev Artist" for s in SCROBBLED), str(SCROBBLED))
check("D6.4 started_at передан (время начала)",
      any(s[0] == "sc" and s[3] == 1700000000 for s in SCROBBLED), str(SCROBBLED))
check("D6.5 duration в секундах", any(s[0] == "sc" and s[4] == 200 for s in SCROBBLED))

# недослушанный трек не скробблится
SCROBBLED.clear()
mp.player.last_played_seconds = 10.0
mp._on_track_end()
check("D6.6 10с из 200с — скроббла нет", not any(s[0] == "sc" for s in SCROBBLED),
      str(SCROBBLED))

# фича выключена — тишина
SCROBBLED.clear()
mp._lfm_enabled = False
mp.player.last_played_seconds = 150.0
mp._on_track_end()
check("D6.7 выключенная фича не скробблит", not SCROBBLED)

# без сессии галочка не включает
mp._lfm_enabled = False
mp._lfm_session = ""
mp._lfm_set_enabled(True)
check("D6.8 без сессии enable не проходит", mp._lfm_enabled is False)

# с сессией — включается и пишется в конфиг
CAPTURED = []
M.save_config = lambda cfg: CAPTURED.append(dict(cfg))
mp._lfm_session = "sessKEY"
mp._lfm_set_enabled(True)
check("D6.9 с сессией enable работает", mp._lfm_enabled is True)
check("D6.10 конфиг lastfm записан",
      CAPTURED and CAPTURED[-1].get("lastfm", {}).get("enabled") is True)

# now playing через хук успеха: ветка _lastfm_now_playing напрямую
SCROBBLED.clear()
mp._lfm_enabled = True
mp._lastfm_now_playing({"artist": "NP Artist", "title": "NP Song",
                        "album": "NP Album", "duration": 90000})
import time as _time
deadline = _time.time() + 3
while _time.time() < deadline and not SCROBBLED:
    _time.sleep(0.05)
root.update()
check("D6.11 now playing уходит в фоне",
      any(s[0] == "np" and s[1] == "NP Artist" for s in SCROBBLED), str(SCROBBLED))

root.destroy()

print()
print(f"PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("FAILED:")
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
