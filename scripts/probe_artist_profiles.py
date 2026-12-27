#!/usr/bin/env python3
"""Live-проверка профилей артистов: поиск трека -> get_tracks по каждому источнику."""
import os, sys
sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MP_SETUP", "0")

import soundcloud_api, bandcamp_api, youtube_api, deezer_api, itunes_api, audius_api, hearthis_api, ccmixter_api
from artist_profile import ArtistProfiles

apis = {}

# честно по классам:
for modname, cls in (("soundcloud", "SoundCloudAPI"), ("bandcamp", "BandcampAPI"),
                     ("deezer", "DeezerAPI"), ("itunes", "ItunesAPI"),
                     ("audius", "AudiusAPI"), ("hearthis", "HearThisAPI"),
                     ("ccmixter", "CCMixterAPI")):
    m = __import__(f"{modname}_api")
    for cn in dir(m):
        if cn.lower().startswith(modname.replace("_", "")) and ("API" in cn or "Client" in cn):
            try:
                apis[modname] = getattr(m, cn)()
                break
            except Exception as e:
                print(f"{modname}: конструктор упал: {e}")
            break

yt = youtube_api.YouTubeAPI()
ap = ArtistProfiles(yt_api=yt, sc_api=apis.get("soundcloud"), au_api=apis.get("audius"),
                    hh_api=apis.get("hearthis"), dz_api=apis.get("deezer"),
                    it_api=apis.get("itunes"), cc_api=apis.get("ccmixter"))

print("API объекты:", sorted(apis))
print()

# 1) по каждому источнику: ищем известного артиста -> берём первый трек -> профиль
queries = {"soundcloud": "Nirvana", "audius": "Nirvana", "hearthis": "Nirvana",
           "deezer": "Nirvana", "itunes": "Nirvana", "youtube": "Nirvana"}
for src, q in queries.items():
    api = {"soundcloud": apis.get("soundcloud"), "audius": apis.get("audius"),
           "hearthis": apis.get("hearthis"), "deezer": apis.get("deezer"),
           "itunes": apis.get("itunes"), "youtube": yt}.get(src)
    if api is None:
        print(f"[{src}] нет API — пропуск"); continue
    try:
        res = api.search(q, limit=5)
    except Exception as e:
        print(f"[{src}] search упал: {str(e)[:80]}"); continue
    if not res:
        print(f"[{src}] search пуст"); continue
    t = res[0]
    print(f"[{src}] семя: {t.get('artist')!r} / {str(t.get('title'))[:40]!r} artist_id={t.get('artist_id')!r}")
    try:
        tracks, reason = ap.get_tracks(t, limit=50)
    except Exception as e:
        print(f"         get_tracks ИСКЛЮЧЕНИЕ: {str(e)[:120]}"); print(); continue
    fb = sum(1 for x in tracks if x.get("profile_fallback"))
    print(f"         профиль: {len(tracks)} треков, reason={reason}, фолбэк={fb}"
          + (f", первые: {[str(x.get('title'))[:25] for x in tracks[:3]]}" if tracks else ""))
    print()
