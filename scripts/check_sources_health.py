#!/usr/bin/env python3
"""Проверка здоровья API источников (еженедельный cron): для каждого из 8
источников выполняется МИНИМАЛЬНЫЙ реальный поиск (limit=1) кодом самого
плеера — то есть проверяется ровно то, чем плеер пользуется.

Требует pip-пакеты (requirements.txt) и работает в два этапа: import-стаб
tkinter (API-модули его не трогают, но utils может), затем search.
Выход: таблица PASS/FAIL/SKIP + JSON-строка. Код выхода: 0 — все PASS/SKIP;
1 — хотя бы один FAIL (источник, ломающий плеер).
"""
import os
import sys
import json
import traceback

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

sys.path.insert(0, "/home/z/my-project/music_player")

PROBE_Q = "test"
CASES = [
    ("soundcloud", "sc_api", "SoundCloud"),
    ("bandcamp", "bc_api", "Bandcamp"),
    ("youtube", "yt_api", "YouTube"),
    ("deezer", "dz_api", "Deezer"),
    ("itunes", "it_api", "iTunes"),
    ("audius", "au_api", "Audius"),
    ("hearthis", "hh_api", "HearThis"),
    ("ccmixter", "ccm_api", "ccMixter"),
]


def main():
    results = []
    try:
        import soundcloud_api
        import bandcamp_api
        import youtube_api
        import deezer_api
        import itunes_api
        import audius_api
        import hearthis_api
        import ccmixter_api
    except Exception as e:
        print(f"FAIL: импорт API-модулей: {e}")
        return 2

    instances = {
        "sc_api": soundcloud_api.SoundCloudAPI(),
        "bc_api": bandcamp_api.BandcampAPI(),
        "yt_api": youtube_api.YouTubeAPI(),
        "dz_api": deezer_api.DeezerAPI(),
        "it_api": itunes_api.iTunesAPI(),
        "au_api": audius_api.AudiusAPI(),
        "hh_api": hearthis_api.HearThisAPI(),
        "ccm_api": ccmixter_api.CcMixterAPI(),
    }

    fails = 0
    for key, attr, label in CASES:
        api = instances[attr]
        try:
            res = api.search(PROBE_Q, limit=1)
            n = len(res) if isinstance(res, list) else 0
            if isinstance(res, list) and n > 0:
                results.append((label, "PASS", f"{n} результат(ов)"))
            elif isinstance(res, list) and n == 0:
                # пустая выдача — тревожный сигнал (YouTube молча пустеет при
                # устаревшем yt-dlp), но не всегда фатально
                results.append((label, "FAIL", "пустая выдача"))
                fails += 1
            else:
                results.append((label, "FAIL", f"не-список: {type(res).__name__}"))
                fails += 1
        except Exception as e:
            results.append((label, "FAIL", f"{type(e).__name__}: {str(e)[:80]}"))
            fails += 1

    print(f"{'SOURCE':<12} {'RESULT':<7} NOTE")
    for label, status, note in results:
        print(f"{label:<12} {status:<7} {note}")
    print(json.dumps({"fails": fails,
                      "details": {l: [s, n] for l, s, n in results}},
                     ensure_ascii=False))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
