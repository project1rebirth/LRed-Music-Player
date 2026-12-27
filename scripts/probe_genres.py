#!/usr/bin/env python3
"""Живая разведка жанров для ленты рекомендаций (v1.4.11).

Вопрос пользователя: «у рекомендаций слишком мало жанров (существует
breakcore, dreamcore, hardtekk, hardbass, phonk и кучи других)».

Пробуем:
  1) Audius /v1/tracks/trending?genre=<значение> — какие строки жанров
     реально отдают треки (и сколько);
  2) HearThis /categories/ — полный список категорий площадки (там живут
     hardtekk/hardbass/breakcore/frenchcore и прочая нишевая электроника);
  3) HearThis-лента по категории — как достать популярное категории.

Ничего не меняем: только печатаем факты для решения.
"""
import json
import sys
import urllib.request

sys.path.insert(0, "/home/z/my-project/music_player")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
      "Accept": "application/json"}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


# 1) Audius: какие жанры реально работают в trending
AUDIUS = "https://api.audius.co"
CANDIDATES = [
    # уже в плеере
    "Electronic", "Hip-Hop/Rap", "Techno", "House", "Deep House",
    "Drum & Bass", "Dubstep", "Trap", "Lo-Fi", "Rock", "Pop", "Metal",
    "Jazz", "Classical", "Ambient", "R&B/Soul", "Reggae", "Dance",
    "Indie", "Synthwave", "Phonk",
    # кандидаты пользователя + близкие нишевые
    "Breakcore", "Dreamcore", "Hardtekk", "Hardbass", "Hyperpop",
    "Vaporwave", "Hardstyle", "Hard Techno", "Trance", "Disco",
    "Electro", "Jungle", "Downtempo", "Tech House", "Progressive House",
    "Future Bass", "Future House", "Tropical House", "Jersey Club",
    "Moombahton", "Glitch Hop", "Bass", "Beats", "Dancehall", "Latin",
    "Blues", "Funk", "Country", "Acoustic", "World", "Folk", "Punk",
    "Alternative", "Experimental", "Soundtrack", "K-Pop", "Afrobeats",
    "Amapiano", "Reggaeton", "Drill", "UK Garage", "Footwork", "Eurodance",
    "Hardcore", "Frenchcore", "Uptempo", "Happy Hardcore", "Speedcore",
    "Nightcore", "Witch House", "Chillwave", "Synth-pop", "New Wave",
    "Post-Punk", "Shoegaze", "Emo", "Screamo", "Math Rock",
]


def probe_audius():
    print("=" * 72)
    print("1) AUDIUS /v1/tracks/trending?genre=... (time=week)")
    print("=" * 72)
    ok, dead = [], []
    for g in CANDIDATES:
        try:
            from urllib.parse import quote
            url = (f"{AUDIUS}/v1/tracks/trending?time=week&genre={quote(g)}"
                   f"&app_name=LRedProbe&limit=6")
            data = get(url)
            n = len(data.get("data") or [])
            sample = ""
            if n:
                t = data["data"][0]
                sample = f" | пример: {t.get('user', {}).get('name', '?')} — {t.get('title', '?')[:40]}"
            (ok if n else dead).append(g)
            print(f"  {'OK ' if n else '-- '} {g!r:<22} треков: {n}{sample}")
        except Exception as e:
            dead.append(g)
            print(f"  ERR {g!r}: {e}")
    print(f"\nИТОГ Audius: работают {len(ok)}: {ok}")
    print(f"пусто/нет: {len(dead)}")
    return set(ok)


def probe_hearthis():
    print()
    print("=" * 72)
    print("2) HEARTHIS /categories/")
    print("=" * 72)
    try:
        cats = get("https://api-v2.hearthis.at/categories/")
        rows = []
        for c in cats:
            # поля: id, name, slug (плюс возможные)
            rows.append((c.get("slug") or str(c.get("id")), c.get("name") or "?", c.get("id")))
        print(f"  всего категорий: {len(rows)}")
        for slug, name, cid in rows:
            print(f"  - {slug!r:<28} {name}")
        return rows
    except Exception as e:
        print(f"  ERR: {e}")
        return []


def probe_hearthis_feed(rows):
    print()
    print("=" * 72)
    print("3) HEARTHIS лента по категории (какой эндпоинт отдаёт треки)")
    print("=" * 72)
    slugs = [s for s, _, _ in rows if s]
    for slug in slugs:
        variants = [
            f"https://api-v2.hearthis.at/feed/?type=popular&category={slug}&page=1&count=3",
            f"https://api-v2.hearthis.at/categories/{slug}/tracks/?page=1&count=3",
        ]
        for url in variants:
            try:
                data = get(url)
                if isinstance(data, list):
                    print(f"  OK  {slug:<24} {url.split('hearthis.at')[1][:52]:<54} -> {len(data)}")
                else:
                    print(f"  ??  {slug:<24} dict keys={list(data.keys())[:5]}")
                break
            except Exception as e:
                print(f"  ERR {slug:<24} {url.split('hearthis.at')[1][:52]}: {str(e)[:60]}")


if __name__ == "__main__":
    ok = probe_audius()
    rows = probe_hearthis()
    if rows:
        probe_hearthis_feed([r for r in rows if r[0] in
                             ("hardtekk", "hardbass", "breakcore", "phonk", "techno")])
