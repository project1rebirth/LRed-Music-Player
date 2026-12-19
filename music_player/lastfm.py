"""
Last.fm скробблинг (v1.4.6): клиент публичного API 2.0 без внешних зависимостей
 сверх requests (он и так в плеере) и с честной подписью md5 по правилам Last.fm.

Авторизация (стандартный web-flow скробблеров):
 1. auth.gettoken -> токен;
 2. открываем в браузере last.fm/api/auth/?api_key=..&token=.. — юзер жмёт «Да,
    разрешить»;
 3. auth.getSession(token) -> сессионный ключ (хранится в config.json локально).

Ключи API — авторские (одни на всех пользователей сборки, как у всех
скробблеров): без них фича отключена, секция в ⚙ показывает подсказку.

Правило скроббла (официальное): трек слушали >= 30 секунд И (>= половины
длительности ИЛИ >= 4 минут). У превью 30с длительность < 30с — не скробблится,
чтобы не мусорить в профиле половинками.
"""
import hashlib
import time

import requests

API_ROOT = "https://ws.audioscrobbler.com/2.0/"
AUTH_URL = "https://www.last.fm/api/auth/"
# Официальное правило скроббла Last.fm
SCROBBLE_MIN_S = 30
SCROBBLE_HALF_OR = 240  # «или 4 минуты»


def should_scrobble(played_s, duration_s):
    """True, если трек по правилам Last.fm заслуживает скроббла:
    прозвучало >= 30с и (>= 50% длительности или >= 4 минут).
    Длительность неизвестна/нулевая — засчитываем только полный 4-минутный бар:
    честнее не скробблить, чем скробблить недослушанное."""
    try:
        played = float(played_s or 0)
    except (TypeError, ValueError):
        return False
    if played < SCROBBLE_MIN_S:
        return False
    try:
        duration = float(duration_s or 0)
    except (TypeError, ValueError):
        duration = 0
    if duration > 0:
        return played >= duration / 2.0 or played >= SCROBBLE_HALF_OR
    return played >= SCROBBLE_HALF_OR


def clean_title(title):
    """«Song (Official Video)», «Song [HQ]», «Song feat. X» и прочие хвосты
    ломают сличение на стороне Last.fm (скроббл прилипает к другой записи).
    Отрезаем явно служебные хвосты: скобки с пометками и фиты после основного
    названия."""
    t = str(title or "").strip()
    low = t.lower()
    for marker in ("(official", "[official", "(video", "(lyrics", "(audio",
                   "(hq", "(hd", "[hq", "[hd", "(feat", "[feat",
                   " feat. ", " feat ", " ft. ", " ft "):
        idx = low.find(marker)
        if idx > 0:
            t = t[:idx]
    t = t.rstrip(" ,—-·;:")   # разделитель, оставшийся перед отрезанным хвостом
    return t.strip() or str(title or "").strip()


class LastFMError(Exception):
    pass


class LastFMClient:
    """Минимальный клиент: token -> session -> now playing -> scrobble."""

    def __init__(self, api_key, api_secret, session_key="", timeout=10):
        self.api_key = (api_key or "").strip()
        self.api_secret = (api_secret or "").strip()
        self.session_key = (session_key or "").strip()
        self.timeout = timeout

    @property
    def ready(self):
        return bool(self.api_key and self.api_secret)

    @property
    def authorized(self):
        return self.ready and bool(self.session_key)

    def _sign(self, params):
        """Подпись: значения параметров по алфавиту ключей конкатенируются
        (без символа &), в конец — api_secret, md5-hex. sk в подпись не входит."""
        secret = self.api_secret
        concat = "".join(f"{k}{params[k]}" for k in sorted(params) if k != "format")
        return hashlib.md5((concat + secret).encode("utf-8")).hexdigest()

    def _call(self, method, params=None, with_session=False):
        if not self.ready:
            raise LastFMError("no api key")
        data = {"method": method, "api_key": self.api_key, "format": "json"}
        if params:
            data.update(params)
        if with_session:
            if not self.session_key:
                raise LastFMError("not authorized")
            data["sk"] = self.session_key
        data["api_sig"] = self._sign({k: v for k, v in data.items() if k != "format"})
        try:
            r = requests.post(API_ROOT, data=data, timeout=self.timeout,
                              headers={"User-Agent": "LRed/1.4.6"})
        except Exception as e:
            raise LastFMError(f"network: {e}")
        if r.status_code != 200:
            raise LastFMError(f"http {r.status_code}")
        try:
            body = r.json()
        except Exception as e:
            raise LastFMError(f"bad json: {e}")
        if body.get("error"):
            raise LastFMError(f"{body.get('error')}: {body.get('message', '')[:80]}")
        return body

    # ---- авторизация ----
    def get_token(self):
        body = self._call("auth.gettoken")
        token = (body.get("token") or "").strip()
        if not token:
            raise LastFMError("empty token")
        return token

    def auth_url(self, token):
        return f"{AUTH_URL}?api_key={self.api_key}&token={token}"

    def get_session(self, token):
        body = self._call("auth.getsession", {"token": token})
        sess = body.get("session") or {}
        key = (sess.get("key") or "").strip()
        name = (sess.get("name") or "").strip()
        if not key:
            raise LastFMError("no session key — одобри доступ на странице Last.fm")
        return key, name

    # ---- скробблинг ----
    def update_now_playing(self, artist, title, album="", duration_s=0):
        if not self.authorized:
            return False
        params = {
            "artist": (artist or "").strip()[:100] or "Unknown Artist",
            "track": clean_title(title)[:100] or "Unknown Title",
            "duration": str(int(max(0, duration_s or 0))),
        }
        if album:
            params["album"] = str(album).strip()[:100]
        try:
            self._call("track.updatenowplaying", params, with_session=True)
            return True
        except LastFMError as e:
            raise
        except Exception as e:  # pragma: no cover
            raise LastFMError(str(e))

    def scrobble(self, artist, title, started_at=None, album="", duration_s=0):
        """Скроббл. started_at — время НАЧАЛА прослушивания (unix, правило
        Last.fm); None = «только что закончился»."""
        if not self.authorized:
            return False
        ts = int(started_at if started_at else time.time())
        params = {
            "artist": (artist or "").strip()[:100] or "Unknown Artist",
            "track": clean_title(title)[:100] or "Unknown Title",
            "timestamp": str(ts),
        }
        if album:
            params["album"] = str(album).strip()[:100]
        if duration_s and int(duration_s) > 0:
            params["duration"] = str(int(duration_s))
        try:
            self._call("track.scrobble", params, with_session=True)
            return True
        except LastFMError as e:
            raise
