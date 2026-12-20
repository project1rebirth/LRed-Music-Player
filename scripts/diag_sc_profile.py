# -*- coding: utf-8 -*-
"""Диагностика: профиль артиста SoundCloud из плеера, пошагово."""
import sys, os
sys.path.insert(0, "/home/z/my-project/music_player")

from soundcloud_api import SoundCloudAPI

api = SoundCloudAPI()
print("1) client_id:", (api.client_id or "НЕТ")[:20], "...")

if not api.client_id:
    print("!!! client_id не добыт — SoundCloud мёртв целиком")
    sys.exit(1)

res = api.search("radiohead", limit=5)
print("2) поиск: найдено", len(res))
if not res:
    print("!!! поиск пуст")
    sys.exit(1)

t = res[0]
print("   первый трек:", t.get("title"), "| artist:", t.get("artist"),
      "| artist_id:", t.get("artist_id"), "| source:", t.get("source"))

aid = t.get("artist_id")
print("3) get_user_tracks(", aid, ")...")
tracks = api.get_user_tracks(aid, limit=20)
print("   -> получено", len(tracks))
for x in tracks[:5]:
    print("   -", x.get("title"))

# 4) сырой запрос, чтобы увидеть HTTP-статус и тело
import requests, json
r = api.s.get(f"{api.BASE}/users/{aid}/tracks",
              params={"client_id": api.client_id, "limit": 20, "offset": 0}, timeout=15)
print("4) сырой GET /users/{id}/tracks: HTTP", r.status_code, "| len:", len(r.text))
print("   первые 300 символов:", r.text[:300])

# 5) сравнение: старый endpooint /users/{id} и.tracks?representation=size
r2 = api.s.get(f"{api.BASE}/users/{aid}",
               params={"client_id": api.client_id}, timeout=15)
print("5) GET /users/{id}: HTTP", r2.status_code)
if r2.status_code == 200:
    d = r2.json()
    print("   username:", d.get("username"), "| track_count:", d.get("track_count"),
          "| kind:", d.get("kind"))
