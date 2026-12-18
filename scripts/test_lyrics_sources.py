"""
Фоллбэк-цепочка источников текста v1.4.4 (LRCLIB -> NetEase -> Lyrics.ovh).

Все источники — локальный HTTP-мок: SCEN[путь] = (status, json-объект) или
callable(params) -> (status, obj). Проверяем АВТО-переключение (у
первоначального нет — берём у следующего), апгрейд plain -> синхрон, честное
«не найдено» против «сеть лежала», негативный кэш, кэш побед, источник в
результате. UI-подпись источника в шапке тестируется в test_lyrics_ui.py
(batch2), мутационные проверки цепочки — в протоколе релиза.
"""
import os, sys, json, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

import lyrics as LY

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))

# ============ мок-сервер со сценариями ============
SCEN = {}
HITS = {}

def set_scen(routes):
    """Полная замена сценария."""
    SCEN.clear()
    SCEN.update(routes)

def add_scen(routes):
    """Переопределить отдельные маршруты, не трогая остальные."""
    SCEN.update(routes)

LRCLIB_GET_SYNCED = {"artistName": "A", "trackName": "S", "instrumental": False,
                     "syncedLyrics": "[00:01.00] LRCLIB строка", "plainLyrics": "",
                     "duration": 24}
LRCLIB_PLAIN_ITEM = {"artistName": "A", "trackName": "S", "instrumental": False,
                     "syncedLyrics": "", "plainLyrics": "Plain от LRCLIB", "duration": 24}
LRCLIB_INST_ITEM = {"artistName": "A", "trackName": "S", "instrumental": True,
                    "syncedLyrics": "", "plainLyrics": "", "duration": 24}
def NE_SONGS(ms=24000):
    return {"code": 200, "result": {"songs": [
        {"id": 111, "name": "Song", "duration": ms, "artists": [{"name": "A"}]},
        {"id": 222, "name": "Song", "duration": ms + 60000, "artists": [{"name": "A"}]}]}}
NE_LYRICS = {"111": "[00:02.00] NetEase строка\n[00:06.00] вторая",
             "222": "[00:03.00] NetEase другая"}

def ne_lyric_by_id(params):
    sid = str(params.get("id"))
    return 200, {"lrc": {"lyric": NE_LYRICS.get(sid, "")}}

OK = (200, {"ok": True})

class Handler(BaseHTTPRequestHandler):
    log_message = lambda self, *a: None
    def _send(self, code, obj):
        body = json.dumps(obj).encode("utf-8") if obj is not None else b""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path)
        params = {k: v[0] for k, v in parse_qs(u.query).items()}
        for route, v in SCEN.items():
            if u.path == route or (route.endswith("*") and u.path.startswith(route[:-1])):
                HITS[route] = HITS.get(route, 0) + 1
                if callable(v):
                    code, obj = v(params)
                else:
                    code, obj = v
                self._send(code, obj)
                return
        self._send(404, {"err": "no route"})

srv = HTTPServer(("127.0.0.1", 0), Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

# все источники — на мок; реальные URL восстанавливаем в конце
real = (LY.LRCLIB_GET, LY.LRCLIB_SEARCH, LY.NETEASE_SEARCH,
        LY.NETEASE_LYRIC, LY.LYRICSOVH_API)
LY.LRCLIB_GET = f"http://127.0.0.1:{port}/lrc/get"
LY.LRCLIB_SEARCH = f"http://127.0.0.1:{port}/lrc/search"
LY.NETEASE_SEARCH = f"http://127.0.0.1:{port}/ne/search"
LY.NETEASE_LYRIC = f"http://127.0.0.1:{port}/ne/lyric"
LY.LYRICSOVH_API = f"http://127.0.0.1:{port}/ovh"

EMPTY_ALL = {"/lrc/get": (404, None), "/lrc/search": (200, []),
             "/ne/search": (200, {"code": 200, "result": {"songs": []}}),
             "/ovh*": (404, None)}

def fetcher(tag):
    return LY.LyricsFetcher(cache_dir=os.path.join(tempfile.mkdtemp(), tag))

def ne_synced_scen(ms=24000):
    """NetEase-сценарий: 2 песни, ближайшая к запросу (24с по умолчанию) — id 111."""
    return {"/lrc/get": (404, None), "/lrc/search": (200, []),
            "/ne/search": (200, NE_SONGS(ms)), "/ne/lyric": ne_lyric_by_id}

# ============ T1: LRCLIB пусто -> NetEase отдал синхрон ============
set_scen(ne_synced_scen())
HITS.clear()
f1 = fetcher("t1")
res = f1.fetch("Radiohead", "Creep", duration=24.0)
check("T1 фоллбэк: synced от NetEase", res["kind"] == "synced" and res["source"] == "netease",
      f"{res.get('kind')}/{res.get('source')}")
check("T1: строка распарсена", res["kind"] == "synced" and res["lines"][0] == (2.0, "NetEase строка"),
      str(res["lines"][:1]))
check("T1: ovh не опрашивался (синхрон = финал)", HITS.get("/ovh*", 0) == 0, str(HITS))
check("T1: NetEase ходил поиск+текст", HITS.get("/ne/search", 0) == 1 and HITS.get("/ne/lyric", 0) == 1,
      str(HITS))

# ============ T2: апгрейд plain -> синхрон ============
set_scen(ne_synced_scen())
add_scen({"/lrc/search": (200, [LRCLIB_PLAIN_ITEM])})
HITS.clear()
f2 = fetcher("t2")
res = f2.fetch("Artist", "Song", duration=24.0)
check("T2 апгрейд: синхрон NetEase побил plain LRCLIB",
      res["kind"] == "synced" and res["source"] == "netease",
      f"{res.get('kind')}/{res.get('source')}")
check("T2: ovh не опрашивался", HITS.get("/ovh*", 0) == 0, str(HITS))

# ============ T3: plain остаётся, если лучше нигде нет ============
set_scen({"/lrc/get": (404, None), "/lrc/search": (200, [LRCLIB_PLAIN_ITEM]),
         "/ne/search": (200, {"code": 200, "result": {"songs": []}}), "/ovh*": (200, {"lyrics": "OVH текст"})})
HITS.clear()
f3 = fetcher("t3")
res = f3.fetch("Artist", "Song", duration=24.0)
check("T3: первый plain (LRCLIB) бьёт поздний plain (ovh)",
      res["kind"] == "plain" and res["source"] == "lrclib" and res["plain"] == "Plain от LRCLIB",
      f"{res.get('kind')}/{res.get('source')}")
check("T3: ovh проверен в попытке апгрейда", HITS.get("/ovh*", 0) == 1, str(HITS))

# ============ T4: все пусто -> none + негативный TTL ============
set_scen(EMPTY_ALL)
HITS.clear()
f4 = fetcher("t4")
r1 = f4.fetch("Nobody", "Nothing", duration=30.0)
hits1 = dict(HITS)
r2 = f4.fetch("Nobody", "Nothing", duration=30.0)
check("T4: все пусты -> kind=none", r1["kind"] == "none", str(r1.get("kind")))
check("T4: негативный TTL — второй вызов без сети", HITS == hits1, f"{hits1} -> {HITS}")

# ============ T5: LRCLIB лежит (500) -> NetEase спасает ============
set_scen(ne_synced_scen())
add_scen({"/lrc/get": (500, None), "/lrc/search": (500, None)})
f5 = fetcher("t5")
res = f5.fetch("Artist", "Song", duration=24.0)
check("T5: ошибка LRCLIB не роняет цепочку", res["kind"] == "synced" and res["source"] == "netease",
      f"{res.get('kind')}/{res.get('source')}")

# ============ T6: все лежат -> error, БЕЗ негативного кэша ============
set_scen({"/lrc/get": (500, None), "/lrc/search": (500, None),
         "/ne/search": (500, None), "/ne/lyric": (500, None), "/ovh*": (500, None)})
f6 = fetcher("t6")
HITS.clear()
r1 = f6.fetch("Artist", "Song", duration=24.0)
hits1 = dict(HITS)
r2 = f6.fetch("Artist", "Song", duration=24.0)
check("T6: все упали -> kind=error", r1["kind"] == "error" and r2["kind"] == "error",
      f"{r1.get('kind')}/{r2.get('kind')}")
check("T6: error не кэшируется негативно — второй вызов снова в сеть",
      HITS.get("/ne/search", 0) > hits1.get("/ne/search", 0), f"{hits1} -> {HITS}")

# ============ T7: кэш побед — после успеха сеть не трогается ============
set_scen(ne_synced_scen())
f7 = fetcher("t7")
r_ok = f7.fetch("Artist", "Song", duration=24.0)
check("T7 prep: успех от NetEase", r_ok["kind"] == "synced" and r_ok["source"] == "netease",
      str(r_ok.get("kind")))
set_scen({"/lrc/get": (500, None), "/lrc/search": (500, None),
         "/ne/search": (500, None), "/ne/lyric": (500, None), "/ovh*": (500, None)})
HITS.clear()
r_cached = f7.fetch("Artist", "Song", duration=24.0)
check("T7: кэш отдал результат без сети",
      r_cached["kind"] == "synced" and r_cached["source"] == "netease" and not HITS,
      f"{r_cached.get('kind')}/{r_cached.get('source')} hits={HITS}")
f7b = LY.LyricsFetcher(cache_dir=f7.cache_dir)   # тот же дисковый кэш
HITS.clear()
r_disk = f7b.fetch("Artist", "Song", duration=24.0)
check("T7: дисковый кэш хранит источник",
      r_disk["source"] == "netease" and not HITS, f"{r_disk.get('source')} hits={HITS}")

# ============ T8: NetEase с plain-текстом (lrc без таймингов) ============
set_scen({"/lrc/get": (404, None), "/lrc/search": (200, []),
         "/ne/search": (200, NE_SONGS()),
         "/ne/lyric": (200, {"lrc": {"lyric": "Просто текст\nбез таймингов"}}),
         "/ovh*": (404, None)})
f8 = fetcher("t8")
res = f8.fetch("Artist", "Song", duration=24.0)
check("T8: NetEase plain распознан",
      res["kind"] == "plain" and res["source"] == "netease" and
      bool(res.get("plain")) and "Просто текст" in res["plain"],
      f"{res.get('kind')}/{res.get('source')}")

# ============ T9: NetEase lrc пуст -> Lyrics.ovh добирает ============
set_scen({"/lrc/get": (404, None), "/lrc/search": (200, []),
         "/ne/search": (200, NE_SONGS), "/ne/lyric": (200, {"lrc": {"lyric": ""}}),
         "/ovh*": (200, {"lyrics": "Текст от Lyrics.ovh\r\nвторая строка"})})
f9 = fetcher("t9")
res = f9.fetch("Artist", "Song", duration=24.0)
check("T9: фоллбэк до Lyrics.ovh",
      res["kind"] == "plain" and res["source"] == "lyrics.ovh" and
      res["plain"] == "Текст от Lyrics.ovh\nвторая строка",
      f"{res.get('kind')}/{res.get('source')}")

# ============ T10: LRCLIB честно пуст + ошибки остальных -> none ============
set_scen({"/lrc/get": (404, None), "/lrc/search": (200, []),
         "/ne/search": (500, None), "/ovh*": (500, None)})
f10 = fetcher("t10")
HITS.clear()
r1 = f10.fetch("Artist", "Song", duration=24.0)
hits1 = dict(HITS)
r2 = f10.fetch("Artist", "Song", duration=24.0)
check("T10: честное «проверил — нет» одного источника -> none",
      r1["kind"] == "none", str(r1.get("kind")))
check("T10: none кэшируется негативно", HITS == hits1, f"{hits1} -> {HITS}")

# ============ T11: инструментал = финал, дальше не ходим ============
set_scen({"/lrc/get": (404, None), "/lrc/search": (200, [LRCLIB_INST_ITEM]), "/ne/search": (200, NE_SONGS())})
HITS.clear()
f11 = fetcher("t11")
res = f11.fetch("Artist", "Song", duration=24.0)
check("T11: инструментал от LRCLIB финален",
      res["kind"] == "instrumental" and HITS.get("/ne/search", 0) == 0,
      f"{res.get('kind')} hits={HITS}")

# ============ T12: NetEase — выбор песни по длительности ============
set_scen(ne_synced_scen(ms=240000))   # песни 240с/300с, запрос 240с -> id 111
f12 = fetcher("t12")
res = f12.fetch("Artist", "Song", duration=240.0)
check("T12: NetEase взял трек с совпавшей длительностью",
      res["kind"] == "synced" and res["source"] == "netease" and
      bool(res["lines"]) and res["lines"][0][1] == "NetEase строка",
      str(res["lines"][:1]))

# ============ T13: подписи источников ============
check("T13: SOURCE_LABELS полон",
      LY.SOURCE_LABELS.get(LY.SOURCE_NETEASE) == "NetEase" and
      LY.SOURCE_LABELS.get(LY.SOURCE_LYRICSOVH) == "Lyrics.ovh" and
      LY.SOURCE_LABELS.get(LY.SOURCE_LRCLIB) == "LRCLIB",
      str(LY.SOURCE_LABELS))
check("T13: unknown source -> подписи нет", LY.SOURCE_LABELS.get("local") is None and
      LY.SOURCE_LABELS.get("") is None)

# ============ T14: пустой тайтл — none без сети ============
set_scen(ne_synced_scen())
HITS.clear()
res = fetcher("t14").fetch("Artist", "", duration=None)
check("T14: пустой тайтл -> none без сети", res["kind"] == "none" and not HITS, str(HITS))

# ============ T15: размытость NetEase — чужая песня отсекается guard'ом ============
set_scen(ne_synced_scen())            # песни 24с/84с, запрос 100с -> обе далеко
HITS.clear()
f15 = fetcher("t15")
res = f15.fetch("Artist", "Song", duration=100.0)   # у песен мока 24с/84с — обе дальше 15с
check("T15: NetEase нашёл не ту песню -> «не нашёл» (длительность бьёт размытый поиск)",
      res["kind"] == "none" and HITS.get("/ne/lyric", 0) == 0,
      f"{res.get('kind')} hits={HITS}")

LY.LRCLIB_GET, LY.LRCLIB_SEARCH, LY.NETEASE_SEARCH, LY.NETEASE_LYRIC, LY.LYRICSOVH_API = real
srv.shutdown()

print(f"\n===== ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} =====")
for f_ in FAIL:
    print("  FAIL:", f_)
sys.exit(1 if FAIL else 0)
