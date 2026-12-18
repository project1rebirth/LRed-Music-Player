"""
Живая проверка фоллбэк-цепочки текста v1.4.4 на реальной сети
(LRCLIB -> NetEase -> Lyrics.ovh). Запуск вручную:
    python3 scripts/test_lyrics_live.py

Соглашение как в test_metadata_live.py: блок/лимит ЭТОЙ сети (403/429/стена)
— SKIP (не баг клиента), реальный провал логики — FAIL.
"""
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player"))

# живой тест не должен наследовать кэш прошлых прогонов (иначе правки
# цепочки маскируются старыми результатами на диске)
for _d in list(os.listdir("/tmp")):
    if _d.startswith("lyr_live_"):
        shutil.rmtree(os.path.join("/tmp", _d), ignore_errors=True)

FAILS, SKIPS = [], []
ENV_SIGNS = ("access denied", "too many requests", "429", "403", "forbidden",
             "blocked", "timeout", "timed out", "temporarily unavailable")


def check(name, cond, extra=""):
    if not cond and extra and any(s in str(extra).lower() for s in ENV_SIGNS):
        SKIPS.append(f"{name} | сеть: {extra}")
        print(f"[SKIP] {name}  -> блок/лимит этой сети, не баг: {extra}")
        return
    print(f"[{'OK  ' if cond else 'FAIL'}] {name}" + (f"  -> {extra}" if extra else ""))
    if not cond:
        FAILS.append(name)


import lyrics as LY

DEAD = "http://127.0.0.1:1"
REAL = (LY.LRCLIB_GET, LY.LRCLIB_SEARCH, LY.NETEASE_SEARCH,
        LY.NETEASE_LYRIC, LY.LYRICSOVH_API)

def fetcher(tag):
    return LY.LyricsFetcher(cache_dir=os.path.join("/tmp", "lyr_live_" + tag))

EN = ("Radiohead", "Creep", 237.0)
RU = ("Кино", "Группа крови", 283.0)

# --- 1-2. первичный источник: LRCLIB ---
res = fetcher("a").fetch(EN[0], EN[1], duration=EN[2])
check("LRCLIB: EN synced", res["kind"] == "synced" and res["source"] == "lrclib",
      f"{res.get('kind')}/{res.get('source')} {len(res.get('lines', []))} строк")

res = fetcher("b").fetch(RU[0], RU[1], duration=RU[2])
check("LRCLIB: RU synced", res["kind"] == "synced" and res["source"] == "lrclib",
      f"{res.get('kind')}/{res.get('source')} {len(res.get('lines', []))} строк")

# --- 3-4. фоллбэк на NetEase: LRCLIB выведен из строя (мёртвый порт) ---
LY.LRCLIB_GET, LY.LRCLIB_SEARCH = DEAD + "/g", DEAD + "/s"
try:
    res = fetcher("c").fetch(EN[0], EN[1], duration=EN[2])
    check("NetEase фоллбэк: EN synced", res["kind"] == "synced" and res["source"] == "netease",
          f"{res.get('kind')}/{res.get('source')} {len(res.get('lines', []))} строк")

    res = fetcher("d").fetch(RU[0], RU[1], duration=RU[2])
    check("NetEase фоллбэк: RU synced",
          res["kind"] in ("synced", "plain") and res["source"] == "netease",
          f"{res.get('kind')}/{res.get('source')} {len(res.get('lines', []))} строк")
finally:
    LY.LRCLIB_GET, LY.LRCLIB_SEARCH = REAL[0], REAL[1]

# --- 5. фоллбэк до Lyrics.ovh: LRCLIB и NetEase выведены ---
LY.LRCLIB_GET, LY.LRCLIB_SEARCH = DEAD + "/g", DEAD + "/s"
LY.NETEASE_SEARCH, LY.NETEASE_LYRIC = DEAD + "/s1", DEAD + "/s2"
try:
    res = fetcher("e").fetch(EN[0], EN[1], duration=EN[2])
    check("Lyrics.ovh фоллбэк: EN plain", res["kind"] == "plain" and res["source"] == "lyrics.ovh",
          f"{res.get('kind')}/{res.get('source')} {len(res.get('plain') or '')} симв")
finally:
    LY.LRCLIB_GET, LY.LRCLIB_SEARCH, LY.NETEASE_SEARCH, LY.NETEASE_LYRIC = REAL[:4]

# --- 6. у трека текста нет нигде: честное «не найдено».
# Длительность 3600с гарантированно бьёт размытый поиск NetEase (у любой
# выданной песни |dur-3600| >> 15с) — на мусор с ОБЫЧНОЙ длительностью
# NetEase отвечает чужой песней почти всегда, это известная размытость.
res = fetcher("f").fetch("zzqx нет такого", "трека нет нигде 777", duration=3600.0)
check("нет нигде -> kind=none", res["kind"] == "none", f"{res.get('kind')}/{res.get('source')}")

# --- 7. вся сеть лежит -> error (не «не найдено») ---
LY.LRCLIB_GET = LY.LRCLIB_SEARCH = LY.NETEASE_SEARCH = DEAD + "/x"
LY.NETEASE_LYRIC = LY.LYRICSOVH_API = DEAD + "/y"
try:
    res = fetcher("g").fetch(EN[0], EN[1], duration=EN[2])
    check("все источники лежат -> kind=error", res["kind"] == "error", str(res.get("kind")))
finally:
    (LY.LRCLIB_GET, LY.LRCLIB_SEARCH, LY.NETEASE_SEARCH,
     LY.NETEASE_LYRIC, LY.LYRICSOVH_API) = REAL

print(f"\n===== ИТОГ: OK={len([l for l in [] ]) } SKIP={len(SKIPS)} FAIL={len(FAILS)} =====")
for s in SKIPS:
    print("  SKIP:", s)
for f_ in FAILS:
    print("  FAIL:", f_)
sys.exit(1 if FAILS else 0)
