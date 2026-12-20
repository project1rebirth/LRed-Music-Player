"""Диагностика-2: Topic-каналы, VEVO, фолбэк-источники по отдельности."""
import sys, os, json
sys.path.insert(0, '/home/z/my-project/music_player')
os.environ.setdefault('MP_SETUP', '0')

from youtube_api import YouTubeAPI
yt = YouTubeAPI()

print("=" * 66)
print("ШАГ A: треки из '- Topic'-канала (типичный кейс поиска музыки)")
# Каналы - Topic: ищем результаты, где uploader кончается на ' - Topic'
for q in ('daft punk one more time', 'imagine dragons believer', 'pharrell williams happy'):
    res = yt.search(q, limit=8)
    topic = [t for t in res if 'topic' in str(t.get('artist','')).lower()]
    main_ = [t for t in res if 'topic' not in str(t.get('artist','')).lower()]
    print(f"\n  запрос {q!r}: всего {len(res)}, Topic-каналов {len(topic)}")
    for t in res[:4]:
        print(f"    artist={t.get('artist')!r} artist_id={t.get('artist_id')!r}")
    if topic:
        t0 = topic[0]
        ch = yt.get_channel_tracks(t0['artist_id'], limit=10)
        print(f"    -> канал Topic {t0['artist_id']}: {len(ch)} треков")
        for tt in ch[:3]:
            print(f"       * {tt.get('title')[:55]}")

print("=" * 66)
print("ШАГ B: фолбэк-источники по имени 'Radiohead' по отдельности")
import audius_api, hearthis_api, ccmixter_api, itunes_api
for name, mod, cls in (('audius', audius_api, 'AudiusAPI'),
                       ('hearthis', hearthis_api, 'HearThisAPI'),
                       ('ccmixter', ccmixter_api, 'CcMixterAPI'),
                       ('itunes', itunes_api, 'iTunesAPI')):
    try:
        api = getattr(mod, cls)()
        r = api.search('Radiohead', limit=10) or []
        print(f"  {name}: {len(r)} шт.")
        for t in r[:3]:
            print(f"    artist={t.get('artist')!r} | {t.get('title')[:45]}")
    except Exception as e:
        print(f"  {name}: ИСКЛЮЧЕНИЕ {type(e).__name__}: {e}")

print("=" * 66)
print("ШАГ C: тот же фолбэк для нишевого артиста (только на YouTube)")
for artist in ('Мельница', 'Bi-2'):
    try:
        api = audius_api.AudiusAPI()
        r = api.search(artist, limit=10) or []
        print(f"  audius {artist!r}: {len(r)} шт. | " + (str(r[0].get('artist')) if r else '-'))
        api2 = hearthis_api.HearThisAPI()
        r2 = api2.search(artist, limit=10) or []
        print(f"  hearthis {artist!r}: {len(r2)} шт.")
        api3 = itunes_api.ITunesAPI()
        r3 = api3.search(artist, limit=10) or []
        print(f"  itunes {artist!r}: {len(r3)} шт. | " + (str(r3[0].get('artist')) if r3 else '-'))
    except Exception as e:
        print(f"  {artist}: ИСКЛЮЧЕНИЕ {type(e).__name__}: {e}")
