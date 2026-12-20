"""Живая диагностика профилей артиста на YouTube (v1.4.7).

Проверяем цепочку: search -> artist_id в выдаче -> get_channel_tracks
для обычного канала и для "- Topic"-канала.
"""
import sys, os, json
sys.path.insert(0, '/home/z/my-project/music_player')
os.environ.setdefault('MP_SETUP', '0')

from youtube_api import YouTubeAPI

yt = YouTubeAPI()

print("=" * 60)
print("ШАГ 1: поиск 'radiohead creep' -> artist_id в выдаче?")
res = yt.search('radiohead creep', limit=5)
for t in res:
    print(f"  id={t.get('id')} | artist={t.get('artist')!r} | artist_id={t.get('artist_id')!r}")

if not res:
    print("ПОИСК ПУСТ — дальше нельзя")
    sys.exit(2)

print("=" * 60)
print("ШАГ 2: get_channel_tracks для каждого найденного artist_id")
seen_ids = set()
for t in res:
    aid = (t.get('artist_id') or '').strip()
    if not aid or aid in seen_ids:
        continue
    seen_ids.add(aid)
    tracks = yt.get_channel_tracks(aid, limit=10)
    print(f"  канал {aid} (artist={t.get('artist')!r}): {len(tracks)} треков")
    for tt in tracks[:3]:
        print(f"    - {tt.get('title')[:60]} | artist={tt.get('artist')!r}")

print("=" * 60)
print("ШАГ 3: трек БЕЗ artist_id (симуляция старого избранного)")
fake = dict(res[0])
fake['artist_id'] = ''
from artist_profile import ArtistProfiles
ap = ArtistProfiles(yt_api=yt)
tracks, reason = ap.get_tracks(fake, limit=10)
print(f"  fallback по имени для {fake.get('artist')!r}: {len(tracks)} треков, reason={reason}")
for tt in tracks[:5]:
    print(f"    - [{tt.get('source')}] {tt.get('title')[:50]} | artist={tt.get('artist')!r}")

print("=" * 60)
print("ШАГ 4: как flat-выдача yt-dlp выглядит РАСШИРЕННО (channel_id/uploaders)")
# Прямой yt-dlp вызов, чтобы увидеть сырые поля entry
import yt_dlp
opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "playlistend": 3}
with yt_dlp.YoutubeDL(opts) as ydl:
    info = ydl.extract_info("ytsearch3:radiohead creep", download=False)
for e in (info or {}).get('entries') or []:
    if not e:
        continue
    keys = ['id', 'channel_id', 'uploader_id', 'uploader', 'channel', 'uploader_url', 'channel_url']
    print(" ", json.dumps({k: e.get(k) for k in keys}, ensure_ascii=False))

print("=" * 60)
print("ШАГ 5: канал '/videos' vs пусто — сырой вызов на UC-канале из выдачи")
if seen_ids:
    aid = sorted(seen_ids)[0]
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/channel/{aid}/videos", download=False)
    ent = list((info or {}).get('entries') or [])
    print(f"  канал {aid}: entries={len(ent)}, title={info.get('title')!r}")
    if ent:
        e0 = ent[0]
        print("  первый entry:", json.dumps({k: e0.get(k) for k in ['id','title','channel_id','uploader','channel']}, ensure_ascii=False)[:200])
