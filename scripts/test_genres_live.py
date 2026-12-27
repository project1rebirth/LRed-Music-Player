#!/usr/bin/env python3
"""Живой e2e жанровой ленты v1.4.11 (реальные API, без моков).

Проверяем три маршрута реестра FEED_GENRES на настоящей сети:
  1) Audius-жанр (Techno)          -> au.trending(genre='Techno') + HT-категория
  2) HearThis-категория (Breakcore)-> hh.category_feed('breakcore')
  3) keyword-жанр (Hardtekk)       -> au.search('hardtekk')
Плюс «Все жанры» — прежний путь (тренды+чарт+андиграунд).
"""
import sys
sys.path.insert(0, "/home/z/my-project/music_player")

from audius_api import AudiusAPI
from hearthis_api import HearThisAPI
from recommendations import RecommendationsFeed

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("  OK  " if cond else "  FAIL") + " " + name + (f" | {extra}" if extra else ""))


au = AudiusAPI()
hh = HearThisAPI()
feed = RecommendationsFeed(au_api=au, hh_api=hh)

print("== 1) Techno: тренды Audius + категория HearThis ==")
tracks = feed.refresh(genre="Techno", time_range="week", limit=32, seeds=[], exclude=set())
keys = {(t.get("reason") or ("", ""))[0] for t in tracks}
check("Techno: лента не пуста", len(tracks) > 0, f"{len(tracks)} треков")
check("Techno: есть тренды Audius", "trend" in keys, str(keys))
check("Techno: есть категория HearThis", "htcat" in keys, str(keys))
check("Techno: глобальный чарт НЕ примешан", "chart" not in keys)
check("Techno: андиграунд НЕ примешан", "underground" not in keys)

print("== 2) Breakcore: категория HearThis ==")
tracks = feed.refresh(genre="Breakcore", time_range="week", limit=32, seeds=[], exclude=set())
keys = {(t.get("reason") or ("", ""))[0] for t in tracks}
check("Breakcore: лента не пуста", len(tracks) > 0, f"{len(tracks)} треков")
check("Breakcore: наполнилось категорией HearThis", "htcat" in keys, str(keys))
ht = [t for t in tracks if t.get("source") == "hearthis"]
check("Breakcore: есть треки hearthis с id/стримом",
      ht and all(t.get("id") and t.get("stream_url") is not None for t in ht[:3]),
      str([(t['artist'], t['title'][:30]) for t in ht[:2]]))

print("== 3) Hardtekk: keyword-спасение поиском Audius ==")
tracks = feed.refresh(genre="Hardtekk", time_range="week", limit=32, seeds=[], exclude=set())
keys = {(t.get("reason") or ("", ""))[0] for t in tracks}
check("Hardtekk: лента не пуста", len(tracks) > 0, f"{len(tracks)} треков")
check("Hardtekk: причина «Жанр: Hardtekk»", "genre" in keys, str(keys))
check("Hardtekk: треки от Audius", any(t.get("source") == "audius" for t in tracks))

print("== 4) Hardbass (тоже keyword) ==")
tracks = feed.refresh(genre="Hardbass", time_range="week", limit=32, seeds=[], exclude=set())
check("Hardbass: лента не пуста", len(tracks) > 0, f"{len(tracks)} треков")

print("== 5) Все жанры: прежний путь (тренд+андеграунд) ==")
tracks = feed.refresh(genre="", time_range="week", limit=32, seeds=[], exclude=set())
keys = {(t.get("reason") or ("", ""))[0] for t in tracks}
check("Все жанры: тренды есть", "trend" in keys, str(keys))
check("Все жанры: андиграунд есть", "underground" in keys, str(keys))

print("== 6) Dreamcore (keyword) ==")
tracks = feed.refresh(genre="Dreamcore", time_range="week", limit=32, seeds=[], exclude=set())
check("Dreamcore: лента не пуста", len(tracks) > 0, f"{len(tracks)} треков")

print()
print(f"ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
