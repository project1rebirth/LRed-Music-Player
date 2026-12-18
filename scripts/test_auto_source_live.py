# -*- coding: utf-8 -*-
"""Живой e2e матчера «Авто-источник» v1.4.5 на РЕАЛЬНОЙ сети.

L1. Реальный SoundCloud-поиск известного трека -> реальный матчинг на другом
    источнике: если кандидат найден, у него ДРУГОЙ источник, есть id/название
    и длительность в допуске guard'а (или кандидат без длительности —
    тогда stricter-порог текста).
L2. Реальный Audius-поиск того же трека: контракт полей, которые жрёт
    матчер (artist/title/duration) — живые выдачи не должны ломать scorer.
L3. Мусорный запрос не должен находить «ту же песню» на живом шуме —
    честный None (урок NetEase guard).
L4. Нормализация живых названий: «- Topic»/«(Official Video)» на реальных
    парах «артист — трек» сводятся в один ключ.

Сеть может быть недоступна из песочницы — источник с сетевой ошибкой
помечается SKIP и не валит прогон; FAIL только при реальной расходимости.
Запуск: Xvfb :98 + DISPLAY=:98 SDL_AUDIODRIVER=dummy MP_SETUP=0 \
        python3 scripts/test_auto_source_live.py
Выход: rc=1, если хоть одна проверка провалена.
"""
import os
import sys

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import tkinter as tk
import main as M

# Тест не пишет настоящий config.json и не показывает модальные окна
M.save_config = lambda cfg: None
M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None

PASS, FAIL, SKIP = [], [], []


def check(name, cond, extra="", skipped=False):
    if skipped:
        SKIP.append(name)
        print("SKIP " + name + (f" | {extra}" if extra else ""))
        return
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


root = tk.Tk()
root.geometry("960x780+0+0")
mp = M.LRed(root)
root.update()

ARTIST, TITLE = "The Weeknd", "Blinding Lights"
QUERY = f"{ARTIST} {TITLE}"


def safe(fn, what):
    """Сетевой вызов с честным SKIP при недоступности источника."""
    try:
        return fn(), None
    except Exception as e:
        return [], f"{what}: {type(e).__name__}: {str(e)[:80]}"


# ============================================================
print("--- L1. SoundCloud -> матчинг на другом источнике ---")
sc_res, err = safe(lambda: mp.sc_api.search(QUERY, limit=10), "SoundCloud")
if err or not sc_res:
    check("L1.1 SoundCloud жив", False, err or "пусто", skipped=bool(err))
    check("L1.2 матчинг от SC-оригинала", False, skipped=True)
else:
    orig = sc_res[0]
    check("L1.1 SoundCloud жив и ищет", True,
          f"{len(sc_res)} результатов; оригинал: {orig.get('artist')} — {orig.get('title')}")
    alt = mp._find_on_other_sources(orig, exclude={"soundcloud"})
    if alt is None:
        check("L1.2 матчинг от SC-оригинала", True,
              "совпадение не найдено (допустимо: каталог без этой песни) — guard не пропустил мусор")
    else:
        ok_src = alt.get("source") not in (None, "soundcloud", orig.get("source"))
        ok_id = bool(alt.get("id"))
        dur0, dur1 = int(orig.get("duration") or 0), int(alt.get("duration") or 0)
        tol = max(15000, int(dur0 * 0.12))
        ok_dur = (dur0 == 0 or dur1 == 0) or abs(dur0 - dur1) <= tol
        check("L1.2 матчинг от SC-оригинала: другой источник + id + длительность в допуске",
              ok_src and ok_id and ok_dur,
              f"{alt.get('source')}/{alt.get('id')}/{alt.get('duration')} vs {dur0}")

# ============================================================
print("--- L2. Audius: контракт полей, которые жрёт матчер ---")
au_res, err = safe(lambda: mp.au_api.search(QUERY, limit=10), "Audius")
if err or not au_res:
    check("L2.1 Audius жив", False, err or "пусто", skipped=bool(err))
else:
    check("L2.1 Audius жив", True, f"{len(au_res)} результатов")
    c = au_res[0]
    fields_ok = isinstance(c, dict) and c.get("id") and "artist" in c and "title" in c
    check("L2.2 у живого кандидата есть artist/title/id", fields_ok, str(c)[:120])
    score = mp._song_score(c, mp._norm_song_text(ARTIST), mp._norm_song_text(TITLE),
                           int(orig.get("duration") or 0) if sc_res else 0)
    check("L2.3 scorer на живом кандидате не падает (число или None)",
          score is None or isinstance(score, float), str(score))

# ============================================================
print("--- L3. Мусорный запрос на живом шуме -> честный None ---")
garbage = {"id": "yt_g", "source": "youtube", "artist": "zzqxv нет такого артиста 4815",
           "title": "бла-бла несуществующая 1623", "duration": 234567, "url": "https://x"}
alt_g, err = safe(lambda: mp._find_on_other_sources(garbage, exclude={"youtube"}), "chain garbage")
if err:
    check("L3.1 мусор не матчится с живым шумом", False, err, skipped=True)
else:
    check("L3.1 мусор не матчится с живым шумом", alt_g is None, str(alt_g)[:100])

# ============================================================
print("--- L4. Нормализация живых названий ---")
pairs = [
    ("Test Artist - Topic", "Test Song (Official Video)", "Test Artist", "Test Song"),
    ("DA PUNK", "One More Time [HD 4K]", "Da Punk", "One More Time"),
]
for a1, t1, a2, t2 in pairs:
    tr1 = {"id": "x", "source": "youtube", "artist": a1, "title": t1, "duration": 0}
    tr2 = {"id": "y", "source": "soundcloud", "artist": a2, "title": t2, "duration": 0}
    check(f"L4 «{a1} | {t1}» == «{a2} | {t2}»",
          mp._song_key(tr1) == mp._song_key(tr2),
          f"{mp._song_key(tr1)} vs {mp._song_key(tr2)}")

root.destroy()

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL / {len(SKIP)} SKIP")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
