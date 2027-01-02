"""
Профиль артиста (v1.3.22, агрегация v1.4.7): список треков автора одним кликом.

Источники и механика (всё без ключей):
  youtube    -> профиль собирается из КАНАЛОВ АРТИСТА, найденных по имени
                (основной, «- Topic», VEVO — у артиста их несколько), а не
                из канала-загрузчика найденного видео (Lyrics-каналы,
                ТВ-шоу — чужие видео). Если по имени каналы не нашлись —
                старое поведение: канал трека (v1.3.22).
  soundcloud -> классический API /users/{id}/tracks (client_id плеера)
  audius     -> /v1/users/{id}/tracks (публичный)
  hearthis   -> /users/{id}/tracks (API совместим с SoundCloud v2)
  deezer     -> /artist/{id}/top (публичный)
  itunes     -> /lookup?id={artistId}&entity=song (публичный)
  bandcamp, ccmixter -> не поддерживают профили по id — честный отказ
                (UI показывает «источник не поддерживает профили артистов»).

Инварианты (low-end):
  - каждая сеть в try/except: падение одного источника = ошибка конкретного
    окна, не краш плеера;
  - идентификатор артиста берётся из трека поиска (artist_id), поэтому
    переход работает из Поиска, Избранного и ленты Рекомендаций;
  - результат — обычные треки плеера: окно профиля проигрывает их тем же
    путём, что и любую очередь (play_track).
"""

from concurrent.futures import ThreadPoolExecutor

from utils import log_error, channel_name_score

# Ключи причин отказа (i18n-ключи в main.py)
REASON_UNSUPPORTED = "artist_unsupported"
REASON_NO_ID = "artist_no_id"
REASON_ERROR = "artist_error"

SUPPORTED_SOURCES = ("youtube", "soundcloud", "audius", "hearthis", "deezer", "itunes")

# v1.3.25: фолбэк-поиск артиста ПО ИМЕНИ, когда источник семени недоступен
# целиком (SoundCloud заблокирован в РФ с 2022, Deezer гео-блок, YouTube
# бот-стена/замедление) или у трека нет artist_id (старое избранное).
# Порядок: полные треки без ключей, 30-сек-превью в конце.
# v1.4.7: youtube в цепочке — у старого избранного без artist_id профиль
# спасает поиск по имени на самом YouTube (полные треки, без ключей).
FALLBACK_CHAIN = ("audius", "hearthis", "ccmixter", "youtube", "itunes")


def dedup_by_title(tracks):
    """Убирает дубли одной песни (v1.4.18).

    Основной канал, «- Topic» и VEVO заливают один и тот же трек под одним
    названием — профиль артиста превращался в список повторов, «толком не
    послушать». Ключ — нормализованные название И артист (в фолбэке по имени
    одинаковые названия у разных исполнителей не схлопываются); версии в
    скобках (Live/Remix/Remastered) остаются разными песнями. Порядок
    сохраняется, берётся первое вхождение (каналы идут по релевантности)."""
    seen, out = set(), []
    for t in tracks:
        if not isinstance(t, dict):
            continue
        k = (" ".join(str(t.get("title") or "").lower().split()),
             " ".join(str(t.get("artist") or "").lower().split()))
        if k in seen:
            continue
        seen.add(k)
        out.append(t)
    return out


class ArtistProfiles:
    """Диспетчер профилей артистов. API-объекты инъецируются для тестов."""

    def __init__(self, yt_api=None, sc_api=None, au_api=None,
                 hh_api=None, dz_api=None, it_api=None, cc_api=None):
        self.yt_api = yt_api
        self.sc_api = sc_api
        self.au_api = au_api
        self.hh_api = hh_api
        self.dz_api = dz_api
        self.it_api = it_api
        self.cc_api = cc_api  # v1.3.25: фолбэк-поиск по имени (ccMixter)

    # ---------- публичный API ----------

    def is_supported(self, track):
        """Может ли этот трек раскрыть профиль артиста."""
        if not isinstance(track, dict):
            return False
        return track.get("source") in SUPPORTED_SOURCES

    def get_tracks(self, track, limit=50):
        """Треки артиста для данного трека-семени.

        Возвращает (tracks, None) при успехе и ([], reason_key) при отказе.
        Никогда не бросает исключений наружу.

        v1.3.25: если источник семени недоступен целиком (РФ-блоки SoundCloud/
        Deezer, бот-стены), ответил пусто или у трека нет artist_id — профиль
        спасает фолбэк-поиск по имени артиста на других источниках
        (_fallback_by_name); найденное помечается profile_fallback."""
        if not isinstance(track, dict):
            return [], REASON_ERROR
        source = track.get("source")
        if source not in SUPPORTED_SOURCES:
            return [], REASON_UNSUPPORTED
        artist_id = track.get("artist_id")
        artist = str(track.get("artist") or "").strip()
        if not artist_id and not artist:
            return [], REASON_NO_ID

        reason = None
        primary_ok = False
        if artist_id:
            try:
                # v1.4.7: youtube собирает профиль из каналов артиста по имени
                # (artist нужен наряду с artist_id, название помогает найти
                # настоящего артиста, когда канал трека — не артист)
                raw = self._fetch_youtube(
                    artist_id, artist, limit,
                    str(track.get("title") or "")) \
                    if source == "youtube" else \
                    {
                        "soundcloud": self._fetch_soundcloud,
                        "audius": self._fetch_audius,
                        "hearthis": self._fetch_hearthis,
                        "deezer": self._fetch_deezer,
                        "itunes": self._fetch_itunes,
                    }[source](artist_id, limit)
            except Exception as e:
                log_error(f"Профиль артиста [{source}]", e)
                reason = REASON_ERROR
            else:
                primary_ok = True
                # Отбрасываем битые записи: без id/названия окно не сможет
                # их проиграть
                tracks = [t for t in (raw or [])
                          if isinstance(t, dict) and t.get("id") and t.get("title")]
                if tracks:
                    return dedup_by_title(tracks), None

        # Источник семени мёртв/пуст/без id — ищем артиста по имени (v1.3.25)
        fb = self._fallback_by_name(artist, limit=limit)
        if fb:
            for t in fb:
                t["profile_fallback"] = True
            return dedup_by_title(fb), None

        if not artist_id:
            return [], REASON_NO_ID
        if primary_ok:
            return [], None          # источник ответил пусто — честный пустой профиль
        return [], reason or REASON_ERROR

    def _fallback_by_name(self, artist, limit=50):
        """Поиск треков артиста ПО ИМЕНИ на источниках, независимых от
        источника семени (FALLBACK_CHAIN). Грубая проверка совпадения имени
        отсекает однофамильцев; дедуп по (source, id); ничего не бросает.

        v1.3.34: источники спрашиваются ПАРАЛЛЕЛЬНО — раньше по очереди,
        и каждый заблокированный/тормозящий источник (РКН-блок, бот-стена)
        добавлял свои 15-60с: окно профиля висело пустым минутами. Теперь
        ожидание = самый медленный источник, а не сумма всех. Результат
        сливается в порядке цепочки; треки с ТОЧНЫМ совпадением имени идут
        первыми (подстрочные «Nirvana Tribute» отодвигаются в хвост).

        v1.4.7: youtube в цепочке (FALLBACK_CHAIN) — у старого избранного
        без artist_id теперь спасает поиск по имени на самом YouTube.
        У youtube-треков имя артиста часто живёт в НАЗВАНИИ видео, а не в
        поле artist (там канал-загрузчик), поэтому для youtube принят и
        подстрочный матч по названию (категория partial)."""
        if not artist:
            return []
        a_low = artist.strip().lower()
        apis = {
            "audius": self.au_api,
            "hearthis": self.hh_api,
            "ccmixter": self.cc_api,
            "youtube": self.yt_api,
            "itunes": self.it_api,
        }
        sources = [src for src in FALLBACK_CHAIN
                   if callable(getattr(apis.get(src), "search", None))]
        by_source = {}
        if sources:
            with ThreadPoolExecutor(max_workers=len(sources)) as ex:
                futs = {src: ex.submit(self._safe_name_search, apis[src], artist)
                        for src in sources}
                for src, fut in futs.items():
                    by_source[src] = fut.result()
        exact, partial, seen = [], [], set()
        for src in FALLBACK_CHAIN:
            for t in by_source.get(src, []):
                if not isinstance(t, dict) or not t.get("id") or not t.get("title"):
                    continue
                k = (t.get("source"), str(t.get("id")))
                if k in seen:
                    continue
                name = str(t.get("artist") or "").strip().lower()
                if src == "youtube":
                    # имя артиста у youtube-результатов ищем и в названии видео
                    title_l = str(t.get("title") or "").strip().lower()
                    if a_low not in title_l and a_low not in name \
                            and name not in a_low:
                        continue
                elif a_low != name and a_low not in name and name not in a_low:
                    continue
                seen.add(k)
                (exact if a_low == name else partial).append(t)
        return (exact + partial)[:limit]

    @staticmethod
    def _safe_name_search(api, artist):
        """Поиск по имени одного источника без исключений (для пула потоков)."""
        try:
            return api.search(artist, limit=25) or []
        except Exception as e:
            log_error("Профиль: фолбэк-поиск", e)
            return []

    # ---------- источники ----------

    @staticmethod
    def _artist_guesses(artist, title):
        """Кандидаты имени артиста для поиска каналов (v1.4.7).

        Канал трека часто НЕ артист (Lyrics-каналы, ТВ-шоу, ремиксеры):
        настоящее имя лежит в голове названия «Artist - Song». Если голова
        названия не совпадает с каналом (score < 3) — она первый кандидат,
        канал трека — второй. Если канал сам артист — он единственный."""
        out = []
        a = str(artist or "").strip()
        t = str(title or "").strip()
        head = ""
        for sep in (" - ", " \u2013 ", " \u2014 "):
            if sep in t:
                head = t.split(sep, 1)[0].strip()
                break
        if head and channel_name_score(head, a) < 3:
            out.append(head)
        if a and a not in out:
            out.append(a)
        return out

    def _fetch_youtube(self, channel_id, artist, limit, title=""):
        """Треки артиста с YouTube (v1.4.7).

        Профиль собирается из каналов АРТИСТА, найденных по имени:
        find_artist_channels возвращает совпавшие каналы (основной,
        «- Topic», VEVO — отсортированы: точное имя раньше вхождения).
        Имя артиста берём из кандидатов _artist_guesses (голова названия
        раньше канала трека: «Radiohead - Creep» от LyricsZone -> Radiohead).
        Каналы с точным именем (score 3) — до двух; вхождение (score 2)
        используется только если точных нет. Второй канал досбирается,
        только если первый скуп (< max(10, limit/3) треков) — на низких
        машинах лишний запрос к сети не делаем. Если по имени ничего не
        нашлось — старое поведение (v1.3.22): канал трека-семени.
        У треков найденных по имени каналов artist заменяется на имя
        найденного артиста (в flat-выдаче канала он пуст/чужой)."""
        if not self.yt_api:
            return []
        channels, from_name, matched_artist = [], False, ""
        for guess in self._artist_guesses(artist, title):
            try:
                matched = self.yt_api.find_artist_channels(guess, limit=25) or []
            except Exception as e:
                log_error("Профиль YT: поиск каналов артиста", e)
                matched = []
            if not matched:
                continue
            exact = [c for c in matched if c.get("score") == 3][:2]
            partial = [c for c in matched if c.get("score", 0) < 3][:1]
            chosen = exact or partial
            channels = [str(c.get("id") or "").strip() for c in chosen
                        if str(c.get("id") or "").strip()]
            if channels:
                from_name = True
                matched_artist = guess
                break
        if not channels and channel_id:
            channels = [str(channel_id).strip()]
        tracks, seen = [], set()
        for i, ch in enumerate(channels):
            if len(tracks) >= limit:
                break
            try:
                batch = self.yt_api.get_channel_tracks(ch, limit=limit) or []
            except Exception as e:
                log_error(f"Профиль YT: канал {ch}", e)
                batch = []
            for t in batch:
                if not isinstance(t, dict) or not t.get("id") or not t.get("title"):
                    continue
                k = str(t.get("id"))
                if k in seen:
                    continue
                seen.add(k)
                if from_name and matched_artist:
                    t["artist"] = matched_artist
                if not t.get("artist_id"):
                    t["artist_id"] = ch
                tracks.append(t)
            # второй (топик-)канал досбираем только при скупом первом
            if i == 0 and len(tracks) >= max(10, limit // 3):
                break
        return tracks[:limit]

    def _fetch_soundcloud(self, user_id, limit):
        if not self.sc_api:
            return []
        return self.sc_api.get_user_tracks(user_id, limit=limit)

    def _fetch_audius(self, user_id, limit):
        if not self.au_api:
            return []
        return self.au_api.get_artist_tracks(user_id, limit=limit)

    def _fetch_hearthis(self, user_id, limit):
        if not self.hh_api:
            return []
        return self.hh_api.get_user_tracks(user_id, limit=limit)

    def _fetch_deezer(self, artist_id, limit):
        if not self.dz_api:
            return []
        return self.dz_api.get_artist_top(artist_id, limit=limit)

    def _fetch_itunes(self, artist_id, limit):
        if not self.it_api:
            return []
        return self.it_api.get_artist_songs(artist_id, limit=limit)
