"""
Лента рекомендаций песен (v1.3.21). Без API-ключей.

Стратегия сборки ленты:
  1) Персонализация по семенам (избранное + недавняя история прослушиваний
     из history.py, v1.3.22): SC related для треков SoundCloud -> поиск
     Audius/HearThis по «артист жанр» -> причина «Похоже на: …». Личные
     пункты идут первыми.
  2) Глобальные тренды Audius /v1/tracks/trending (+ андиграунд) —
     заполняют ленту до лимита, причина «Тренд Audius»/«Андиграунд».

Инварианты (low-end):
  - все сети в try/except: падение одного источника = частичная лента;
  - дедуп по (source, id), семена и указанные исключения не попадают в ленту;
  - TTL-кэш в памяти (по умолчанию 10 мин) — перевход на вкладку не жжёт
    сеть; явный refresh() игнорирует кэш;
  - cap по лимиту, треки без id/источника отбрасываются.
"""
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from utils import log_error

# TTL кэша ленты в секундах (перевход на вкладку не дёргает сеть)
FEED_TTL_SEC = 600
# Сколько семян брать из избранного/истории за одну сборку
# (v1.3.22: 4 — два последних избранных + два свежих прослушивания)
MAX_SEEDS = 4
# Сколько кандидатов тянуть на одно семя
SEED_CANDIDATES = 5
# Сколько трендов/андиграунда запрашивать
TRENDING_FETCH = 24
UNDERGROUND_FETCH = 8
# v1.3.34: ширина параллельного сбора (семена + тренды + андиграунд)
FEED_POOL = 6


class RecommendationsFeed:
    """Сборщик ленты рекомендаций. API-объекты инъецируются для тестов.

    v1.4.11: в сид-цепочку добавлен Deezer — единственный из открытых
    сервисов с ЧЕСТНЫМ «похоже на» без ключей: /artist/{id}/related даёт
    родственных артистов, их топ-треки — настоящие рекомендации (а не
    тот же артист, как у поиска по имени). Плюс глобальный чарт Deezer
    в трендовом блоке. iTunes замыкает сид-цепочку (песни того же артиста
    — слабое, но бесплатное подспорье для превью-источника)."""

    def __init__(self, au_api=None, sc_api=None, hh_api=None, ttl=FEED_TTL_SEC,
                 dz_api=None, it_api=None):
        self.au_api = au_api
        self.sc_api = sc_api
        self.hh_api = hh_api
        self.dz_api = dz_api
        self.it_api = it_api
        self._ttl = ttl
        self._cache = {}          # ключ сборки -> (timestamp, tracks)
        self._lock = threading.Lock()
        self.last_errors = []     # v1.3.25: почему лента могла быть пустой

    # ---------- публичный API ----------

    def get_feed(self, genre=None, time_range="week", limit=32,
                 seeds=None, exclude=None):
        """Собирает ленту. Каждый трек получает поле 'reason' (текст для UI).

        seeds: треки-семена (избранное/история); exclude: ключи (source, id),
        которые не должны попасть в ленту (семена, избранное И прослушанное —
        с v1.3.22 лента не повторяет то, что уже слышно в плеере).
        genre/time_range влияют только на трендовый блок.
        """
        key = (genre or "", time_range)
        now = time.monotonic()
        with self._lock:
            hit = self._cache.get(key)
            if hit and now - hit[0] < self._ttl:
                # v1.3.30-фикс: exclude повторно применяется и при cache-hit.
                # Раньше фильтр «не показывать услышанное/избранное» работал
                # только при сборке: трек, добавленный в избранное/историю
                # ПОСЛЕ сборки ленты, ещё 10 минут (TTL) болтался в фиде.
                excl = exclude or set()
                if excl:
                    def _excluded(t):
                        try:
                            return (t.get("source"), str(t.get("id"))) in excl
                        except Exception:
                            return True
                    fresh = [t for t in hit[1] if not _excluded(t)]
                    if len(fresh) != len(hit[1]):
                        hit[1][:] = fresh   # подчистим и сам кэш, чтобы фильтр не «дышал»
                return hit[1][:limit]

        tracks = self._build(genre, time_range, seeds, exclude)
        with self._lock:
            self._cache[key] = (time.monotonic(), tracks)
        return tracks[:limit]

    def clear_cache(self):
        """Сброс кэша (кнопка обновить, смена избранного)."""
        with self._lock:
            self._cache.clear()

    def refresh(self, genre=None, time_range="week", limit=32,
                seeds=None, exclude=None):
        """Принудительная пересборка мимо кэша."""
        self.clear_cache()
        return self.get_feed(genre, time_range, limit, seeds, exclude)

    # ---------- сборка ----------

    def _build(self, genre, time_range, seeds, exclude):
        feed = []
        seen = set()
        self.last_errors = []   # свежая сборка — свежие причины пустоты

        def excluded(track):
            try:
                return (track.get("source"), str(track.get("id"))) in (exclude or set())
            except Exception:
                return True

        def push(cands, reason):
            added = 0
            for t in cands:
                if not t or not t.get("id") or not t.get("source"):
                    continue
                k = (t.get("source"), str(t.get("id")))
                if k in seen or excluded(t):
                    continue
                seen.add(k)
                out = dict(t)
                out["reason"] = reason
                feed.append(out)
                added += 1
            return added

        # 1-3) Вся сеть — ПАРАЛЛЕЛЬНО (v1.3.34). Раньше: до 4 семян × (SC
        # related -> Audius -> HearThis) строго по очереди, потом тренды,
        # потом андиграунд — на медленных/заблокированных источниках сборка
        # ленты занимала минуты («рекомендации косо работают»). Теперь все
        # независимые запросы уходят одновременно; порядок блоков ленты
        # (семена в исходном порядке -> тренды -> андиграунд) сохраняется
        # при слиянии уже готовых результатов.
        seeds_list = list((seeds or [])[:MAX_SEEDS])
        trend_err = under_err = chart_err = None
        trend_tracks = under_tracks = chart_tracks = []
        with ThreadPoolExecutor(max_workers=FEED_POOL) as ex:
            seed_futs = [(s, ex.submit(self._seed_candidates, s)) for s in seeds_list]
            trend_fut = ex.submit(self._safe_trending, genre, time_range) \
                if self.au_api else None
            under_fut = ex.submit(self._safe_underground) if self.au_api else None
            # v1.4.11: чарт Deezer параллельно с трендами Audius — лента
            # перестаёт быть зацикленной на одном сервисе
            chart_fut = ex.submit(self._safe_chart) if self.dz_api else None

            for seed, fut in seed_futs:
                try:
                    cands, base = fut.result()
                except Exception as e:          # _seed_candidates не бросает, но подстрахуемся
                    log_error("Лента: семя", e)
                    continue
                if cands:
                    artist = (seed.get("artist") or "").strip()
                    title = (seed.get("title") or "").strip()
                    # Причина — по самому семени: «Похоже на: Artist — Title»
                    label = f"{artist} — {title}" if artist else title
                    push(cands, (base, label))

            if trend_fut is not None:
                trend_tracks, trend_err = trend_fut.result()
            if under_fut is not None:
                under_tracks, under_err = under_fut.result()
            if chart_fut is not None:
                chart_tracks, chart_err = chart_fut.result()

        if trend_err:
            self.last_errors.append(trend_err)
        if under_err:
            self.last_errors.append(under_err)
        if chart_err:
            self.last_errors.append(chart_err)

        # 2) Тренды Audius + чарт Deezer (v1.4.11: мировые хиты вперемешку
        # с трендами — лента разнообразнее), потом андиграунд
        for a, b in zip(trend_tracks, chart_tracks):
            push([a], ("trend", ""))
            push([b], ("chart", ""))
        push(trend_tracks, ("trend", ""))
        push(chart_tracks, ("chart", ""))
        # 3) Андиграунд — добор свежих имён
        push(under_tracks, ("underground", ""))

        return feed

    def _safe_trending(self, genre, time_range):
        """Тренды Audius без исключений (для пула потоков): (треки, ошибка)."""
        try:
            return self.au_api.trending(genre=genre, time_range=time_range,
                                        limit=TRENDING_FETCH), None
        except Exception as e:
            log_error("Лента: тренды Audius", e)
            return [], "audius trending"

    def _safe_underground(self):
        """Андиграунд Audius без исключений (для пула потоков)."""
        try:
            return self.au_api.underground(limit=UNDERGROUND_FETCH), None
        except Exception as e:
            log_error("Лента: андиграунд Audius", e)
            return [], "audius underground"

    def _safe_chart(self):
        """Чарт Deezer без исключений (для пула потоков): (треки, ошибка)."""
        try:
            return self.dz_api.get_chart(limit=12), None
        except Exception as e:
            log_error("Лента: чарт Deezer", e)
            return [], "deezer chart"

    def _seed_candidates(self, seed):
        """Кандидаты «похожего» для семени. Возвращает (треки, i18n-ключ причины).

        Цепочка: SC related (тот же источник, честный related-endpoint) ->
        Audius поиск «артист жанр» -> HearThis поиск. Падения тихие."""
        artist = (seed.get("artist") or "").strip()
        genre = (seed.get("genre") or "").strip()

        # SoundCloud related: работает только для треков SoundCloud с client_id
        if seed.get("source") == "soundcloud" and seed.get("id") \
                and self.sc_api and getattr(self.sc_api, "client_id", None):
            try:
                related = self.sc_api.get_related(seed["id"], limit=SEED_CANDIDATES)
                if related:
                    return related, "similar"
            except Exception as e:
                log_error("Лента: SC related", e)

        # v1.4.11: Deezer — родственные артисты и их топ-треки: честное
        # «похоже на». artist_id уже в семени для deezer-треков; иначе один
        # поиск по имени. Превью 30 с — полный трек подберёт авто-источник.
        if self.dz_api and artist:
            try:
                dz_aid = seed.get("artist_id") if seed.get("source") == "deezer" else None
                if not dz_aid:
                    found = self.dz_api.search(artist, limit=1)
                    dz_aid = found[0].get("artist_id") if found else None
                if dz_aid:
                    rels = self.dz_api.get_related_artists(dz_aid, limit=3) or []
                    cands = []
                    for ra in rels:
                        top = self.dz_api.get_artist_top(ra["id"], limit=2) or []
                        cands.extend(top[:2])
                        if len(cands) >= SEED_CANDIDATES:
                            break
                    if cands:
                        return cands[:SEED_CANDIDATES], "similar"
            except Exception as e:
                log_error("Лента: Deezer related", e)

        q = " ".join(x for x in (artist, genre) if x)
        if not q:
            return [], "similar"

        if self.au_api:
            try:
                found = self.au_api.search(q, limit=SEED_CANDIDATES)
                if found:
                    return found, "similar"
            except Exception as e:
                log_error("Лента: Audius поиск по семени", e)

        if self.hh_api:
            try:
                found = self.hh_api.search(q, limit=SEED_CANDIDATES)
                if found:
                    return found, "similar"
            except Exception as e:
                log_error("Лента: HearThis поиск по семени", e)

        # v1.4.11: iTunes — песни того же артиста (слабый, но бесплатный
        # хвост цепочки; превью 30 с, полный трек подберёт авто-источник)
        if self.it_api and artist:
            try:
                found = self.it_api.search(artist, limit=SEED_CANDIDATES)
                if found:
                    return found, "similar"
            except Exception as e:
                log_error("Лента: iTunes поиск по семени", e)

        return [], "similar"
