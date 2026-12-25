"""
yt_alt_api — альтернативные бэкенды скачивания YouTube (test), v1.4.10.

Появилось после разбора «альтернативы youtube-dl» (alternativeto.net):
из всего списка по-настоящему мощная альтернатива с открытым API —
Cobalt Tools (48k+ звёзд, AGPL-3.0, self-host одной docker-командой).
В пару к нему — классические открытые фронтенды YouTube с REST API,
отдающие прямые аудио-ссылки без yt-dlp и без процессов: Invidious и Piped.

Каждый бэкенд — ровно один HTTP-запрос на разрешение ссылки:
  cobalt    POST {base}/                {"url": ..., "downloadMode": "audio", ...}
  invidious GET  {base}/api/v1/videos/{id}   -> adaptiveFormats
  piped     GET  {base}/streams/{id}         -> audioStreams

Реальность 2026+: публичные инстансы в основном за ключами (официальный
api.cobalt.tools требует Api-Key) или лежат — поэтому URL инстанса и ключ
задаются в настройках (⚙ -> YouTube). Если бэкенд молчит или вернул ошибку —
youtube_api.download_track ПРОЗРАЧНО возвращается на yt-dlp: режим test
никогда не должен ломать обычное скачивание.
"""

import re

ALT_BACKENDS = ("cobalt", "invidious", "piped")

# Официальный инстанс Cobalt (нужен Api-Key, получить: docs.cobalt.tools);
# для Invidious/Piped официальных «главных» инстансов нет — юзер ставит свой.
DEFAULT_BASES = {
    "cobalt": "https://api.cobalt.tools",
    "invidious": "",
    "piped": "",
}

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def _log_fail(backend, e):
    """Ошибки бэкендов — тихо в лог (fallback на yt-dlp не зависит от этого)."""
    try:
        from utils import log_error
        log_error(f"YT alt[{backend}]: {e}")
    except Exception:
        pass


def normalize_base(base):
    """'https://inst.example/' -> 'https://inst.example' (без хвоста)."""
    s = str(base or "").strip().rstrip("/")
    if s and not s.startswith("http://") and not s.startswith("https://"):
        s = "https://" + s
    return s


def extract_video_id(url):
    """video id из любой формы ссылки YouTube (watch/youtu.be/shorts/embed/
    music.youtube.com) или сам id, если передан он."""
    s = str(url or "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    m = re.search(
        r"(?:v=|/shorts/|/embed/|youtu\.be/|/v/)([A-Za-z0-9_-]{11})", s
    )
    return m.group(1) if m else None


def _best_audio(fmt_list, prefer_mp4=True):
    """Из списка форматов выбирает лучший аудио: тип audio/*, по bitrate,
    с приоритетом audio/mp4 (m4a — ffmpeg конвертит в mp3 без сюрпризов)."""
    out = []
    for f in fmt_list or []:
        mime = str(f.get("mimeType") or f.get("type") or "")
        url = f.get("url") or f.get("baseUrl")
        if not url or not mime.lower().startswith("audio"):
            continue
        try:
            bitrate = int(f.get("bitrate") or 0)
        except (TypeError, ValueError):
            bitrate = 0
        out.append((bitrate, mime.lower(), url))
    if not out:
        return None
    if prefer_mp4:
        mp4 = [x for x in out if "mp4" in x[1]]
        if mp4:
            mp4.sort(key=lambda x: -x[0])
            return mp4[0][2]
    out.sort(key=lambda x: -x[0])
    return out[0][2]


def resolve_cobalt(url, base="", api_key="", timeout=20):
    """Cobalt API: POST / -> {'status':'tunnel'|'redirect'|'stream', 'url':...}.
    downloadMode=audio + audioFormat=mp3: на выходе готовый MP3 (конверт
    на стороне инстанса), качается как обычный файл.
    Возвращает (ext, url) | (None, None) — самогасится на любой ошибке."""
    try:
        import requests

        b = normalize_base(base) or DEFAULT_BASES["cobalt"]
        headers = {"Accept": "application/json", "Content-Type": "application/json",
                   "User-Agent": _UA}
        if api_key:
            headers["Authorization"] = "Api-Key " + api_key
        payload = {
            "url": url,
            "downloadMode": "audio",
            "audioFormat": "mp3",
            "audioBitrate": "192",
            "filenameStyle": "basic",
        }
        r = requests.post(b + "/", json=payload, headers=headers, timeout=timeout)
        data = r.json()
        status = str(data.get("status") or "")
        if status in ("tunnel", "redirect", "stream") and data.get("url"):
            return ".mp3", data["url"]
        # 'local-processing' требует локального muxing'а — не поддерживаем
        err = (data.get("error") or {})
        code = err.get("code") if isinstance(err, dict) else err
        raise RuntimeError(f"cobalt: HTTP {r.status_code} status={status} code={code}")
    except Exception as e:
        _log_fail("cobalt", e)
        return None, None


def resolve_invidious(video_id, base, timeout=20):
    """Invidious: GET /api/v1/videos/{id} -> adaptiveFormats.
    Возвращает (ext, url) | (None, None) — самогасится на любой ошибке."""
    try:
        import requests

        b = normalize_base(base)
        if not b:
            raise RuntimeError("invidious: не задан URL инстанса")
        r = requests.get(
            f"{b}/api/v1/videos/{video_id}",
            headers={"Accept": "application/json", "User-Agent": _UA},
            timeout=timeout,
        )
        data = r.json()
        url = _best_audio(data.get("adaptiveFormats"))
        if not url:
            raise RuntimeError(f"invidious: HTTP {r.status_code}, аудио-форматов нет")
        return ".m4a", url
    except Exception as e:
        _log_fail("invidious", e)
        return None, None


def resolve_piped(video_id, base, timeout=20):
    """Piped: GET /streams/{id} -> audioStreams.
    Возвращает (ext, url) | (None, None) — самогасится на любой ошибке."""
    try:
        import requests

        b = normalize_base(base)
        if not b:
            raise RuntimeError("piped: не задан URL инстанса")
        r = requests.get(
            f"{b}/streams/{video_id}",
            headers={"Accept": "application/json", "User-Agent": _UA},
            timeout=timeout,
        )
        data = r.json()
        url = _best_audio(data.get("audioStreams"))
        if not url:
            raise RuntimeError(f"piped: HTTP {r.status_code}, аудио-потоков нет")
        return ".m4a", url
    except Exception as e:
        _log_fail("piped", e)
        return None, None


def resolve_audio(url, backend, base="", api_key="", timeout=20):
    """Диспетчер: ссылка/видео -> (ext, direct_url) | (None, None).
    backend: 'cobalt' | 'invidious' | 'piped' (см. ALT_BACKENDS).
    Бросает исключения только на неправильном имени бэкенда — сетевые
    ошибки превращает в (None, None) с записью в лог вызывающего."""
    if backend not in ALT_BACKENDS:
        raise ValueError(f"неизвестный бэкенд: {backend!r}")
    try:
        if backend == "cobalt":
            return resolve_cobalt(url, base=base, api_key=api_key, timeout=timeout)
        vid = extract_video_id(url)
        if not vid:
            raise RuntimeError(f"{backend}: не удалось извлечь video id из ссылки")
        if backend == "invidious":
            return resolve_invidious(vid, base, timeout=timeout)
        return resolve_piped(vid, base, timeout=timeout)
    except Exception as e:
        import logging
        logging.getLogger("lred.yt_alt").debug("resolve %s: %s", backend, e)
        return None, None
