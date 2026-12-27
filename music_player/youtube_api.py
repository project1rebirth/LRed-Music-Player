"""
YouTube API — скачивание аудио в MP3 через встроенный ffmpeg (imageio-ffmpeg).

v1.3.12 (low-end):
- ВЕСЬ yt-dlp живёт в отдельном процессе (yt_worker.py). Главный процесс
  плеера больше не импортирует yt_dlp: экономия ~70 MB ОЗУ постоянно
  (критично на 2-4 GB, где плеер работает параллельно с играми).
- Отмена загрузки = kill дочернего процесса: мгновенно и надёжно.
- Прогресс читается построчно из stdout воркера (троттлинг 0.5с на стороне
  воркера) — UI-очередь не заливается.
- Если subprocess недоступен (нестандартная сборка) — yt_worker импортируется
  в текущий процесс как запасной режим (yt_dlp всё равно ленивый).

v1.3.9 (без изменений по смыслу):
- 18+ (age-gate): цепочка клиентов-обходчиков (tv_embedded -> web_embedded ->
  android), включается в настройках (⚙ -> YouTube), работает и в Избранном.
- Cookies: имя браузера (chrome/firefox/edge/...), "browser:profile" или
  путь к cookies.txt.
- Ретрай на «Sign in to confirm you're not a bot» другим клиентом.

v1.4.8:
- Поиск переехал на YOUTUBE MUSIC (запрос пользователя: «хули ты поставил
  просто ютуб, а не ютуб мьюзик»): InnerTube-запрос к music.youtube.com
  (клиент WEB_REMIX, чистый requests — без yt-dlp и без subprocess).
  Выдача — песни/видео с НАСТОЯЩИМ каналом артиста (browseId UC...),
  длительностью и обложками; это же чинит профиль артиста из выдачи —
  artist_id теперь канал артиста/«- Topic», а не канал-загрузчика.
  yt-dlp (воркер) остался запасным поиском на случай недоступности YTM.
- Если скачивание упало на бот-стене («Sign in to confirm you're not a bot»)
  всеми клиентами — last_fail_kind = "bot_wall": UI честно предлагает
  включить cookies в ⚙ вместо безликого «не удалось скачать».

v1.4.9:
- Релевантность YTM: из выдачи исчезли полки (Songs/Videos) — ответ стал
  плоским списком, где видео-каверы с миллионными просмотрами (шоу,
  лайвы) идут ВЫШЕ настоящих песен. Ранг строки по её типу (Song/Video/
  прочее — метка живёт во вторичной колонке): песни наверх, видео ниже,
  не-музыка в хвост; порядок документа внутри ранга сохраняется. Поиск
  снова музыкальный — это и есть «ютуб мьюзик» (запрос пользователя).

v1.4.10 (фикс хрупкости):
- Скачивание умерло на «устаревшем экстракторе» (YouTube поменял внутрен-
  ности, yt-dlp релиза стар) — плеер САМ качает свежий standalone yt-dlp
  (ytdlp_runtime, sha256-проверка) и повторяет попытку; галка в ⚙,
  по умолчанию включена. Отменённое скачивание больше не оставляет
  сирот-потомков: воркер печатает @@CHILD@<pid>, родитель добивает оба.
"""
import os
import sys
import json
import glob
import time
import threading
import subprocess

from utils import log_info, log_error, cleanup_cache, CANCELLED

APP_DIR = os.path.dirname(os.path.abspath(__file__))
WORKER_SCRIPT = os.path.join(APP_DIR, "yt_worker.py")

# v1.4.3: imageio_ffmpeg (~6 MB ОЗУ) больше не импортируется при старте
# приложения: путь к exe резолвится лениво — перед первым скачиванием
# YouTube. Побочный эффект старого варианта: PATH-патч и импорт модуля
# даже когда пользователь слушает только SoundCloud/Audius.
_FFMPEG_LOCK = threading.Lock()
_FFMPEG_EXE = None


def get_ffmpeg_exe():
    """Ленивый резолвер пути к ffmpeg + однократный PATH-патч."""
    global _FFMPEG_EXE
    if _FFMPEG_EXE is None:
        with _FFMPEG_LOCK:
            if _FFMPEG_EXE is None:
                from imageio_ffmpeg import get_ffmpeg_exe as _resolve
                exe = _resolve()
                _dir = os.path.dirname(exe)
                if _dir not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = _dir + os.pathsep + os.environ.get("PATH", "")
                _FFMPEG_EXE = exe
    return _FFMPEG_EXE

# Клиенты, через которые часто видны age-restricted видео без входа
AGE_BYPASS_CLIENTS = [
    ["tv_embedded"],
    ["web_embedded"],
    ["android"],
]
# Дополнительные клиенты против «Sign in to confirm you're not a bot»:
# у каждого клиента другая fingerprint — один из них обычно проходит
BOT_RETRY_CLIENTS = [
    ["ios"],
    ["android"],
    ["tv"],
    ["web_embedded"],
]

KNOWN_BROWSERS = {"chrome", "chromium", "firefox", "edge", "opera", "brave",
                  "vivaldi", "safari", "whale"}

# Ошибки, при которых стоит попробовать другой player_client
RETRY_HINTS = ("not a bot", "sign in to confirm", "unable to extract player",
               "player response", "nsig", "age-restricted", "confirm your age")

# v1.4.10: ошибки «экстрактор устарел, а не сеть/бот-стена» — YouTube
# поменял внутренности, yt-dlp релиза их не понимает. Ровно на них
# работает самоисцеление (runtime-обновление yt-dlp).
OUTDATED_HINTS = ("signature extraction", "nsig extraction", "unable to extract",
                  "player response", "sabr streaming", "no formats found")

# v1.4.10: самоисцеление включено по умолчанию (галка ⚙ -> youtube.auto_update;
# main.py перекладывает конфиг сюда при старте и сохранении настроек).
AUTO_HEAL = True

SEARCH_TIMEOUT_S = 60       # на одну попытку поиска
DOWNLOAD_TIMEOUT_S = 600    # на одну попытку скачивания (страховка от зависшего воркера)

# v1.4.10 (security): жёсткий потолок размера alt-скачивания. Трек 192k mp3
# ~15-20 MB даже на час — 250 MB с запасом. Ломой/кривой инстанс может отдать
# content-length меньше реального (или стримить бесконечно) — проверяем И
# заявленный total, И фактические байты в цикле; иначе зальёт диск (DoS).
ALT_MAX_DOWNLOAD_BYTES = 250 * 1024 * 1024

# Воркер-процесс обязан читать stdin/писать stdout в UTF-8. Без этого
# на русской Windows пайпы наследуют локальную кодировку (cp1251) и
# кириллические запросы декодировались в абракадабру — YouTube искал
# мусор и честно отвечал «0 треков». Задача воспроизведена и закрыта (v1.3.22).
WORKER_ENV_KEY = "PYTHONIOENCODING"
WORKER_ENV_VALUE = "utf-8"

# ============================================================
# ГЛАВЫ ТРЕКА (v1.4.0) — парсинг таймкодов из описания
# ============================================================
# «00:00 Intro», «1:23:45 - Track», «[12:34] Song», «01:02:03 | Artist — Title»
_CHAPTER_LINE = None  # компилируется лениво (re импортирован ниже по факту)
import re as _re
_CHAPTER_LINE = _re.compile(
    r"^\s*(?:\[|\()?\s*((?:\d{1,2}:)?\d{1,2}:\d{2})\s*(?:\]|\))?"
    r"\s*[-–—:•·|)\].+]*\s*(.*?)\s*$")


def _hms_to_sec(ts):
    """'1:23' / '01:02:03' -> секунды; None — мусор."""
    try:
        parts = [int(p) for p in ts.split(":")]
        if len(parts) == 2:
            m, s = parts
            return m * 60 + s
        if len(parts) == 3:
            h, m, s = parts
            return h * 3600 + m * 60 + s
    except Exception:
        pass
    return None


def parse_chapters_from_description(description, duration=0):
    """Таймкоды из описания YouTube-микса/альбома -> список глав
    [{"start": сек, "title": str}] | [].

    Честные фильтры против ложных срабатываний (ссылки в описании,
    случайные «1:23» в тексте): минимум 3 валидных метки, неубывающие
    моменты, метка за концом трека отбрасывается, пунктир без названия
    получает «Глава N»."""
    desc = description or ""
    if not desc:
        return []
    pts = []
    for line in desc.splitlines():
        m = _CHAPTER_LINE.match(line.strip())
        if not m:
            continue
        sec = _hms_to_sec(m.group(1))
        title = (m.group(2) or "").strip()
        if sec is None:
            continue
        if title.lower().startswith("http") or len(title) > 80:
            title = ""
        pts.append((sec, title))
    if len(pts) < 3:
        return []
    # сортировка + дедуп одинаковых моментов (первая метка wins)
    pts.sort(key=lambda p: p[0])
    chapters = []
    last = -1
    n = 0
    for sec, title in pts:
        if sec <= last:
            continue
        if duration and sec > duration + 5:
            break
        last = sec
        n += 1
        chapters.append({"start": float(sec), "title": title or f"#{n}"})
    if len(chapters) < 2:
        return []
    return chapters


def normalize_chapters(api_chapters=None, description=None, duration=0):
    """Единая нормализация глав (v1.4.0): приоритет — авторские главы
    yt-dlp (info["chapters"]), фолбэк — таймкоды из описания.
    Возвращает список [{"start", "title"}] | []."""
    out = []
    for c in api_chapters or []:
        try:
            st = float(c.get("start"))
            title = (c.get("title") or "").strip()
            if duration and st > duration + 5:
                continue
            out.append({"start": st, "title": title[:80]})
        except Exception:
            continue
    if len(out) >= 2:
        return out
    return parse_chapters_from_description(description, duration)



def worker_env():
    """Окружение для дочернего процесса воркера: текущий env + UTF-8 stdin/out.
    Отдельная функция — тестируется без запуска реального процесса."""
    env = dict(os.environ)
    env[WORKER_ENV_KEY] = WORKER_ENV_VALUE
    # PYTHONUTF8 мог остаться "0" в окружении — форсируем режим UTF-8 целиком
    env["PYTHONUTF8"] = "1"
    return env


def _kill_pid(pid):
    """Добивает потомок воркера (CLI yt-dlp), чтобы отменённое скачивание
    не жило сиротой после kill воркера. Безопасно для несуществующих pid."""
    try:
        pid = int(pid or 0)
    except Exception:
        return
    if pid <= 0:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            os.kill(pid, signal.SIGKILL)
    except Exception:
        pass


def _handle_worker_line(line, box, progress_callback=None):
    """Одна строка stdout воркера -> состояние бокса (unit-тестируется).
    Протокол: @@RESULT@{json} | @@PROG@done|total | @@CHILD@pid."""
    line = (line or "").strip()
    if line.startswith("@@RESULT@"):
        try:
            box["result"] = json.loads(line[len("@@RESULT@"):])
            return True  # финальная строка — чтение можно останавливать
        except Exception:
            return False
    if line.startswith("@@PROG@") and callable(progress_callback):
        try:
            done_s, _, tot_s = line[len("@@PROG@"):].partition("|")
            progress_callback(int(done_s or 0), int(tot_s or 0))
        except Exception:
            pass
        return False
    if line.startswith("@@CHILD@"):
        try:
            box["child"] = int(line[len("@@CHILD@"):].strip())
        except Exception:
            pass
    return False


# Ниже этой версии yt-dlp поиск на YouTube может молча приходить ПУСТЫМ
# (страница выдачи изменилась, старый экстрактор разбирает её в пустоту).
# При обнаружении в логе появляется предупреждение, кнопка обновления — в ⚙.
# v1.4.7: floor поднят до актуальной на PyPI (в portable он обновляется релизом).
MIN_YTDLP_VERSION = (2026, 12, 12)

# ============================================================
# ПОИСК ЧЕРЕЗ YOUTUBE MUSIC (v1.4.8; ре-рейтинг v1.4.9) — основной бэкенд поиска
# ============================================================
# Прямой InnerTube-запрос к music.youtube.com — тот же эндпоинт, на который
# смотрит страница поиска YT Music (клиент WEB_REMIX). Обычный requests без
# yt-dlp: быстрее воркера на порядок (нет subprocess и импорта yt_dlp в ~70 MB),
# и метаданные богаче web-выдачи — у каждого трека сразу есть канал артиста
# (browseId UC... — основной или «- Topic»), длительность и обложки.
# Запросы к музыке идут мимо бот-стены страницы просмотра (проверено живьём
# из датацентровой сети, где player-ответы YouTube закрыты).
YTM_INNERTUBE_URL = "https://music.youtube.com/youtubei/v1/search"
YTM_CLIENT = {
    "clientName": "WEB_REMIX",
    "clientVersion": "1.20261201.01.00",
    "hl": "en",
    "gl": "US",
}

_YTM_DUR = _re.compile(r"^\s*(\d{1,2}):(\d{2})(?::(\d{2}))?\s*$")
# не-видео id в выдаче YTM: каналы (UC...), плейлисты (PL/VL/OL/RD),
# альбомы (MPRE...), авто-радио — всё это не треки плеера
_YTM_NOT_VIDEO = ("UC", "PL", "VL", "RD", "MPRE", "OL", "OE")

# v1.4.9: тип строки выдачи — первый run вторичной колонки. Полки (Songs/
# Videos) из ответа InnerTube исчезли: выдача — плоский список, где у видео
# метка «Video • канал • N views», у песни — «Song • артист». Элементы
# карточки top-result метки не несут вовсе. Ранг возвращает выдаче
# музыкальную релевантность: песни наверх, видео ниже, не-музыка в хвост.
_YTM_MARKERS = ("Song", "Video", "Single", "Album", "Playlist", "Artist",
                "Episode", "Profile", "Chart", "Podcast")


def _ytm_rank(it):
    """Ранг релевантности строки выдачи YTM (v1.4.9).
    0 = Song (настоящая песня каталога), 1 = Video или элемент карточки
    top-result без метки, 2 = не-музыка (Episode/Profile/...)."""
    flex = it.get("flexColumns") or []
    if len(flex) > 1:
        rend = (flex[1].get("musicResponsiveListItemFlexColumnRenderer") or {})
        runs = (rend.get("text") or {}).get("runs") or []
        marker = ""
        for r in runs:
            txt = (r.get("text") or "").strip()
            if txt:
                marker = txt
                break
        if marker == "Song":
            return 0
        if marker in _YTM_MARKERS:
            return 1 if marker == "Video" else 2
    # без метки — элемент карточки top-result: это видео
    return 1


def _find_dicts(obj, key, out=None):
    """Все значения-словари с данным ключом на ЛЮБОЙ глубине дерева,
    в порядке появления в документе (рекурсия, без перестановок).
    Структура ответа InnerTube регулярно меняется — ищем по ключам, а не
    по маршруту: шельфы (Songs/Videos/Top result) могут меняться местами
    и переименовываться, сами элементы стабильнее."""
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key and isinstance(v, dict):
                out.append(v)
            _find_dicts(v, key, out)
    elif isinstance(obj, list):
        for v in obj:
            _find_dicts(v, key, out)
    return out


def _ytm_hms_to_ms(ts):
    """'3:58' / '1:02:03' -> миллисекунды; мусор -> 0."""
    m = _YTM_DUR.match(ts or "")
    if not m:
        return 0
    hh, mm, ss = m.group(1), m.group(2), m.group(3)
    if hh is None:
        return 0
    if ss is None:
        return (int(hh) * 60 + int(mm)) * 1000
    return (int(hh) * 3600 + int(mm) * 60 + int(ss)) * 1000


# v1.4.11: InnerTube (дек-2026) убрал артиста из flexColumns песенных
# строк — там осталось «Song • 5:02 • 3.1B plays». Настоящее имя живёт в
# accessibility-лейбле кнопки play: «Play <title> - <artist>».
_YTM_TYPE_WORDS = {
    "song", "video", "album", "single", "ep", "mix", "playlist",
    "station", "profile", "movie", "live", "audiobook", "podcast",
    "episode", "trailer",
}


def _ytm_artist_from_accessibility(it, title):
    """Артист из accessibility-лейбла «Play <title> - <artist>».
    Лейбл есть у кнопки play в оверлее (v1.4.11 — см. _YTM_TYPE_WORDS).
    Возврат: '' если не найдено."""
    overlay = (it.get("overlay") or {}).get("musicItemThumbnailOverlayRenderer") or {}
    play = ((overlay.get("content") or {}).get("musicPlayButtonRenderer") or {})
    for key in ("accessibilityPlayData", "accessibilityPauseData"):
        label = str((((play.get(key) or {}).get("accessibilityData") or {})
                     .get("label")) or "").strip()
        if not label or not title:
            continue
        # «Play <title> - <artist>» | «Pause <title> - <artist>»
        for prefix in ("Play ", "Pause "):
            if label.startswith(prefix):
                label = label[len(prefix):]
                break
        if label.startswith(title):
            rest = label[len(title):].strip()
            for sep in (" - ", " – ", " — ", "-"):
                if rest.startswith(sep):
                    artist = rest[len(sep):].strip()
                    if artist and artist.lower() not in _YTM_TYPE_WORDS:
                        return artist
    return ""


def _ytm_item_to_track(it):
    """musicResponsiveListItemRenderer -> словарь трека плеера | None.
    Одним проходом собираем videoId, название, артиста с его каналом,
    длительность (у Songs в fixedColumns, у Videos — во вторичной колонке)
    и наибольшую обложку."""
    flex = it.get("flexColumns") or []

    def runs_of(idx):
        if idx >= len(flex):
            return []
        fc = flex[idx]
        rend = fc.get("musicResponsiveListItemFlexColumnRenderer") or {}
        return ((rend.get("text") or {}).get("runs")) or []

    # videoId: playlistItemData -> кнопка play в оверлее -> первый run заголовка
    vid = str((it.get("playlistItemData") or {}).get("videoId") or "")
    if not vid:
        overlay = (it.get("overlay") or {}).get("musicItemThumbnailOverlayRenderer") or {}
        play = ((overlay.get("content") or {}).get("musicPlayButtonRenderer") or {})
        nav = (play.get("playNavigationEndpoint") or {}).get("watchEndpoint") or {}
        vid = str(nav.get("videoId") or "")
    if not vid:
        for r in runs_of(0):
            we = (r.get("navigationEndpoint") or {}).get("watchEndpoint") or {}
            if we.get("videoId"):
                vid = str(we["videoId"])
                break
    if len(vid) != 11 or vid.startswith(_YTM_NOT_VIDEO):
        return None

    title = ""
    for r in runs_of(0):
        t = (r.get("text") or "").strip()
        if t:
            title = t
            break
    if not title:
        return None

    # артист: первый run вторичной колонки с каналом UC... — это и есть
    # канал артиста (часто «- Topic»), готовый artist_id для профиля;
    # длительность: у песен в fixedColumns, у видео — во вторичной колонке
    artist, artist_id, dur_ms = "", "", 0
    for idx in range(1, len(flex)):
        for r in runs_of(idx):
            txt = (r.get("text") or "").strip()
            bid = ((r.get("navigationEndpoint") or {})
                   .get("browseEndpoint") or {}).get("browseId") or ""
            if not artist and bid.startswith("UC") and txt:
                artist, artist_id = txt, bid
                continue
            if not dur_ms and _YTM_DUR.match(txt):
                dur_ms = _ytm_hms_to_ms(txt)
    if not dur_ms:
        for fc in it.get("fixedColumns") or []:
            rend = fc.get("musicResponsiveListItemFixedColumnRenderer") or {}
            for r in (rend.get("text") or {}).get("runs") or []:
                txt = (r.get("text") or "").strip()
                if _YTM_DUR.match(txt):
                    dur_ms = _ytm_hms_to_ms(txt)
                    break
            if dur_ms:
                break
    if not artist:
        # v1.4.11: сначала accessibility-лейбл — InnerTube отдаёт имя артиста
        # только там («Play Title - Artist»); колонки песенных строк теперь
        # это «Song • 5:02 • 3.1B plays» без имени и без UC-канала
        artist = _ytm_artist_from_accessibility(it, title)
    if not artist:
        # без канала: первый осмысленный run — не разделитель, не views/duration
        # и не тип-лейбл («Song», «Video», «Album»… — см. _YTM_TYPE_WORDS:
        # раньше «Song» прилетал в поле artist и ломал профиль артиста,
        # который потом искал несуществующего исполнителя «Song»)
        for r in runs_of(1):
            txt = (r.get("text") or "").strip()
            if not txt or txt in ("•", "·", "-", "—"):
                continue
            if _YTM_DUR.match(txt) or txt.endswith("views") \
                    or txt.endswith("plays") or txt.endswith("listening"):
                continue
            if txt.lower() in _YTM_TYPE_WORDS:
                continue
            artist = txt
            break

    art = ""
    try:
        ths = (((it.get("thumbnail") or {}).get("musicThumbnailRenderer") or {})
               .get("thumbnail") or {}).get("thumbnails") or []
        if ths:
            best = max(ths, key=lambda t: int(t.get("width") or 0))
            art = str(best.get("url") or "")
    except Exception:
        art = ""

    secs = dur_ms // 1000
    return {
        "id": vid,
        "title": title,
        "artist": artist or "YouTube Music",
        "artist_id": artist_id,
        "url": f"https://www.youtube.com/watch?v={vid}",
        "duration": dur_ms,
        "duration_str": f"{secs // 60}:{secs % 60:02d}" if dur_ms else "0:00",
        "artwork_url": art,
        "source": "youtube",
        "backend": "ytmusic",
    }


def _ytmusic_search(query, limit=15, timeout=15):
    """Поиск треков через YouTube Music (InnerTube WEB_REMIX).
    Возвращает список треков плеера | [] — пустое значение означает
    «YTM недоступен/пуст», вызывающий уходит в фолбэк на yt-dlp.
    Ничего не бросает: сеть шумная, поиск не должен ронять UI."""
    try:
        import requests
        r = requests.post(
            YTM_INNERTUBE_URL,
            params={"key": "AIzaSyC9XL3ZjWddXya6X74dJoCTL-WEYFDNX30",
                    "prettyPrint": "false"},
            json={"context": {"client": YTM_CLIENT}, "query": str(query or "")},
            headers={"Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                     "X-Origin": "https://music.youtube.com",
                     "Referer": "https://music.youtube.com/"},
            timeout=timeout,
        )
        if r.status_code != 200:
            log_error(f"YTM: поиск вернул HTTP {r.status_code}")
            return []
        data = r.json()
    except Exception as e:
        log_error(f"YTM: поиск недоступен: {str(e)[:120]}")
        return []
    pairs, seen = [], set()
    for it in _find_dicts(data, "musicResponsiveListItemRenderer"):
        t = _ytm_item_to_track(it)
        if t and t["id"] not in seen:
            seen.add(t["id"])
            pairs.append((_ytm_rank(it), t))
    # v1.4.9: собираем ВСЕ треки (обрезка по limit только после сортировки —
    # раньше Song-строки отрезались хвостом, наверху оставались каверы),
    # затем Song наверх; стабильная сортировка хранит порядок документа
    # внутри ранга (порядок YTM = порядок релевантности)
    pairs.sort(key=lambda x: x[0])
    return [t for _, t in pairs[:limit]]


def _version_tuple(v):
    """'2025.05.09' | '2025.5.9' -> (2025, 5, 9); мусор -> ()."""
    try:
        return tuple(int(x) for x in str(v).strip().split(".") if str(x).isdigit())
    except Exception:
        return ()


class YouTubeAPI:
    def __init__(self):
        # v1.4.8: вид последней неудачи скачивания (None | "bot_wall") —
        # UI показывает честное «включи cookies», а не безликую ошибку
        self.last_fail_kind = None
        # v1.4.10 (test): альтернативные бэкенды скачивания вместо yt-dlp —
        # Cobalt / Invidious / Piped (см. yt_alt_api.py). Задаются в настройках;
        # пусто = обычный путь через воркер yt-dlp.
        self.alt_backend = ""   # "" | "cobalt" | "invidious" | "piped"
        self.alt_base = ""      # URL инстанса (пусто = официальный для cobalt)
        self.alt_key = ""       # Api-Key (нужен официальному Cobalt)
        self.ydl_base_opts = {
            "nocheckcertificate": True,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "noprogress": True,          # прогресс берём из progress_hooks
            "socket_timeout": 20,
            "retries": 2,
            "format": "bestaudio/best",
            # v1.3.34: параллельная скачка. YouTube и CDN душат КАЖДОЕ
            # соединение по отдельности — одно ползёт «часами». Фрагменты
            # (DASH/HLS) качаются 4 одновременно; прямые HTTP-ответы режутся
            # на ranged-чанки по 10 MB, которые тоже качаются параллельно.
            "concurrent_fragment_downloads": 4,
            "http_chunk_size": 10 * 1024 * 1024,
            "ffmpeg_location": get_ffmpeg_exe(),
        }

    # ============================================================
    # Cookies и цепочка попыток
    # ============================================================
    def _cookie_opts(self, cookies):
        """Строка cookies из настроек -> opts для yt-dlp.
        Поддерживает: 'chrome', 'firefox:Profile 1', '/путь/к/cookies.txt'."""
        s = str(cookies or "").strip()
        if not s:
            return {}
        if os.path.exists(s):
            return {"cookiefile": s}
        parts = s.split(":", 1)
        if parts[0].strip().lower() in KNOWN_BROWSERS:
            browser = parts[0].strip().lower()
            if len(parts) == 2 and parts[1].strip():
                return {"cookiesfrombrowser": (browser, parts[1].strip())}
            return {"cookiesfrombrowser": (browser,)}
        log_error(f"YT: cookies '{s}' не распознаны (браузер {sorted(KNOWN_BROWSERS)} или путь к файлу)")
        return {}

    def _build_attempts(self, allow_explicit=False, cookies=None):
        """Список (метка, opts) для download_track.
        base-opts уже содержат cookies (если заданы).
        Клиенты обхода age-gate добавляются ТОЛЬКО при allow_explicit=True.
        В конце — цепочка клиентов против bot-проверки (без дублей)."""
        base = dict(self.ydl_base_opts)
        base.update(self._cookie_opts(cookies))
        attempts = [("default", {})]
        if allow_explicit:
            for clients in AGE_BYPASS_CLIENTS:
                attempts.append((clients[0], {"extractor_args": {"youtube": {"player_client": list(clients)}}}))
        seen = {label for label, _ in attempts}
        for clients in BOT_RETRY_CLIENTS:
            if clients[0] not in seen:
                attempts.append((clients[0], {"extractor_args": {"youtube": {"player_client": list(clients)}}}))
                seen.add(clients[0])
        return [(label, opts) for label, opts in attempts]

    @staticmethod
    def _is_age_error(err_str):
        """Текстовая проверка age-gate (для сообщений без класса ошибки)."""
        s = err_str.lower()
        return any(x in s for x in ("age-restricted", "age restricted", "confirm your age",
                                    "sign in to confirm your age", "inappropriate"))

    # ============================================================
    # Запуск воркера (отдельный процесс)
    # ============================================================
    def _spawn_worker(self, params):
        """Запускает yt_worker.py в отдельном процессе. Возвращает Popen | None.
        Ноль ОЗУ в главном процессе: yt_dlp живёт и умирает в потомке."""
        if getattr(sys, "frozen", False):
            # v1.3.24: в переносимой сборке файла yt_worker.py рядом с exe нет —
            # воркер запускается тем же exe с флагом --yt-worker (см. main()).
            cmd = [sys.executable, "--yt-worker", params.get("cmd", "")]
        else:
            cmd = [sys.executable, WORKER_SCRIPT, params.get("cmd", "")]
        kwargs = {}
        if os.name == "nt":
            # Не мигать консольным окном поверх GUI плеера
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            return subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", cwd=APP_DIR, env=worker_env(), **kwargs
            )
        except Exception as e:
            log_error("YT worker: не удалось запустить subprocess", e)
            return None

    def _run_worker(self, params, cancel_check=None, progress_callback=None, timeout=0):
        """Ждёт результат воркера, читая stdout построчно.
        Возвращает (result_dict | None, cancelled: bool).
        None означает «воркер не смог запуститься» (тогда вызывающий
        переключается на in-process fallback)."""
        proc = self._spawn_worker(params)
        if proc is None:
            return None, False

        try:
            proc.stdin.write(json.dumps(params, ensure_ascii=False))
            proc.stdin.close()
        except Exception as e:
            log_error("YT worker: не удалось передать параметры", e)

        box = {"result": None, "child": None}

        def reader():
            try:
                for line in proc.stdout:
                    if _handle_worker_line(line, box, progress_callback):
                        break
            except Exception:
                pass

        t = threading.Thread(target=reader, daemon=True)
        t.start()

        started = time.time()
        cancelled = False
        while True:
            if box["result"] is not None:
                break
            if cancel_check is not None:
                try:
                    if cancel_check():
                        cancelled = True
                        break
                except Exception:
                    pass
            if timeout and time.time() - started > timeout:
                log_error(f"YT worker: таймаут {timeout}s, убиваем")
                break
            if proc.poll() is not None:
                # Процесс умер — даём читателю секунду добрать результат
                t.join(timeout=1.0)
                break
            time.sleep(0.2)

        if cancelled or box["result"] is None:
            try:
                proc.kill()
            except Exception:
                pass
            # v1.4.10: у воркера-CLI есть свой потомок (yt-dlp бинарник) —
            # добиваем и его, отменённое скачивание не должно жить сиротой
            _kill_pid(box.get("child"))
        try:
            proc.wait(timeout=5)
        except Exception:
            pass
        t.join(timeout=2.0)
        return box["result"], cancelled

    def _run_inprocess(self, params, progress_callback=None):
        """Запасной режим, если subprocess недоступен: yt_worker импортируется
        в текущий процесс (yt_dlp внутри него всё равно ленивый)."""
        try:
            if APP_DIR not in sys.path:
                sys.path.insert(0, APP_DIR)
            import yt_worker
        except Exception as e:
            log_error("YT: не удалось загрузить yt_worker", e)
            return {"status": "error", "err": str(e)[:200]}
        emit = (lambda d, t: progress_callback(d, t)) if callable(progress_callback) else None
        try:
            return yt_worker.run_params(params, emit=emit)
        except Exception as e:
            return {"status": "error", "err": str(e)[:300]}

    # ============================================================
    # Поиск
    # ============================================================
    def search(self, query, limit=15):
        """Поиск треков. v1.4.8: ОСНОВНОЙ бэкенд — YouTube Music
        (InnerTube, чистый requests: быстро, метаданные с каналом артиста);
        yt-dlp в воркере — запасной, если YTM недоступен или пуст
        (сеть, смена структуры ответа, бот-стена на поиске).
        Запасной путь сохраняет поведение v1.3.22: воркер сам делает
        фолбэк на страницу YouTube Music, если web-выдача пуста."""
        log_info(f"YT: поиск '{query}' (limit={limit})...")
        tracks = _ytmusic_search(query, limit)
        if tracks:
            log_info(f"YT: YouTube Music нашёл {len(tracks)} треков")
            return tracks
        log_info("YT: YouTube Music пуст/недоступен — фолбэк на yt-dlp (воркер)")
        params = {"cmd": "search", "query": query, "limit": limit}
        result, _ = self._run_worker(params, timeout=SEARCH_TIMEOUT_S)
        if result is None:
            result = self._run_inprocess(params)

        if not result or result.get("status") != "ok":
            err = (result or {}).get("err", "нет ответа воркера")
            # v1.4.10: запасной поиск умер на устаревшем экстракторе —
            # самоисцеление (свежий yt-dlp) и одна повторная попытка
            if self._heal_on_outdated(err):
                log_info("YT: yt-dlp обновлён (runtime) — повтор запасного поиска")
                result, _ = self._run_worker(params, timeout=SEARCH_TIMEOUT_S)
                if result is None:
                    result = self._run_inprocess(params)
            if not result or result.get("status") != "ok":
                err = (result or {}).get("err", "нет ответа воркера")
                log_error(f"YT: ошибка поиска: {err[:120]}")
                return []

        tracks = result.get("tracks", [])
        self._warn_old_ytdlp(result.get("ytdlp_version", ""))
        backend = result.get("backend", "web")
        if backend == "music":
            log_info("YT: web-выдача пуста — нашли через YouTube Music")
        log_info(f"YT: найдено {len(tracks)} треков")
        return tracks

    _ytdlp_warned = False

    @classmethod
    def _warn_old_ytdlp(cls, version):
        """Разовое предупреждение об устаревшем yt-dlp (пустая выдача —
        типичный симптом). Не падает, не мешает поиску."""
        if cls._ytdlp_warned or not version:
            return
        vt = _version_tuple(version)
        if vt and vt < MIN_YTDLP_VERSION:
            log_error(f"YT: yt-dlp устарел ({version}) — поиск может возвращать пустоту. "
                      f"Обновите: {sys.executable} -m pip install -U yt-dlp (кнопка в ⚙)")
        cls._ytdlp_warned = True

    def probe_version(self):
        """Версия yt-dlp из воркера (для ⚙ без импорта yt_dlp в главный процесс).
        Мелкая операция: yt_dlp импортируется и умирает в потомке."""
        params = {"cmd": "version"}
        result, _ = self._run_worker(params, timeout=30)
        if result is None:
            result = self._run_inprocess(params)
        return (result or {}).get("version", "")

    def probe_runtime(self):
        """Runtime-бинарник yt-dlp (v1.4.10, для ⚙): {"installed", "latest"}
        | None, если модуля нет. Сеть может отсутствовать — latest=None."""
        try:
            import ytdlp_runtime as rt
        except Exception:
            return None
        st = {"installed": "", "latest": None}
        try:
            st["installed"] = rt.installed_version()
        except Exception:
            pass
        try:
            rel = rt.latest_release()
            if rel:
                st["latest"] = rel.get("version") or ""
        except Exception:
            pass
        return st

    @staticmethod
    def _looks_outdated(err_str):
        """Ошибка похожа на «YouTube поменял внутренности, yt-dlp стар»
        (а не сеть/бот-стена/снесённое видео)."""
        s = str(err_str or "").lower()
        return any(x in s for x in OUTDATED_HINTS)

    def _heal_on_outdated(self, err_str, cancel_check=None, progress_callback=None):
        """v1.4.10 самоисцеление: при ошибке устаревшего экстрактора и включённой
        галке ⚙ качаем свежий runtime-yt-dlp (sha256-проверка, официальный
        релиз yt-dlp). Возвращает True, если обновление удалось и воркер
        теперь будет работать через свежий бинарник."""
        if not AUTO_HEAL or not self._looks_outdated(err_str):
            return False
        try:
            import ytdlp_runtime as rt
        except Exception:
            return False
        try:
            rel = rt.latest_release()
            if not rel or not rel.get("version"):
                return False  # сеть недоступна — лечить нечем
            cur = rt.installed_version()
            if _version_tuple(cur) >= _version_tuple(rel["version"]):
                return False  # runtime уже свежий — поломка не в версии yt-dlp
            log_info(f"YT: yt-dlp устарел ({cur or 'бандл'}) — самоисцеление: "
                     f"качаю {rel['version']} (~{int(rel.get('size') or 0) / 1e6:.0f} MB)")
            info = rt.download(progress_cb=progress_callback, cancel_check=cancel_check)
            log_info(f"YT: runtime yt-dlp {info.get('version')} установлен — нужен повтор")
            return True
        except Exception as e:
            log_error(f"YT: самоисцеление не удалось: {str(e)[:140]}")
            return False

    def probe_js_runtime(self):
        """JS-рантайм для yt-dlp из воркера (v1.4.8): 'QuickJS-ng 0.18.0'
        | '' — пустое значит «не найден», часть YouTube-треков может не
        качаться (бот-стена на урезанном наборе клиентов)."""
        params = {"cmd": "version"}
        result, _ = self._run_worker(params, timeout=30)
        if result is None:
            result = self._run_inprocess(params)
        return (result or {}).get("js_runtime", "")

    def get_channel_tracks(self, channel_id, limit=50):
        """Видео канала YouTube для профиля артиста (flat, без расшифровки
        форматов — быстро и дёшево). Возвращает список треков | []."""
        log_info(f"YT: видео канала {channel_id} (limit={limit})...")
        params = {"cmd": "channel", "channel_id": channel_id, "limit": limit}
        result, _ = self._run_worker(params, timeout=SEARCH_TIMEOUT_S)
        if result is None:
            result = self._run_inprocess(params)
        if not result or result.get("status") != "ok":
            err = (result or {}).get("err", "нет ответа воркера")
            log_error(f"YT: ошибка получения канала: {err[:120]}")
            return []
        tracks = result.get("tracks", [])
        log_info(f"YT: канал отдал {len(tracks)} видео")
        return tracks

    def find_artist_channels(self, artist, limit=25):
        """Каналы артиста по имени (v1.4.7, профиль артиста).

        У артиста на YouTube обычно НЕСКОЛЬКО каналов: основной, «- Topic»
        (авто-канал с полным каталогом треков), VEVO и т.д. — а профиль,
        построенный на канале-загрузчике найденного видео, показывает треки
        случайного загрузчика (Lyrics-каналы, ТВ-шоу), а не артиста.

        Здесь flat-поиск по имени артиста собирает channel_id+имя из выдачи
        (два запроса: «имя» и, если первый не нашёл совпадений, «имя - Topic»),
        оставляет только каналы, чьё имя совпало с артистом
        (utils.channel_name_score > 0), и сортирует: точное совпадение (3)
        раньше вхождения (2). Возвращает список [{"id":..., "name":...}]
        (<= 6, без дублей) | []. Ничего не бросает."""
        from utils import channel_name_score
        a = str(artist or "").strip()
        if not a:
            return []
        cands = {}
        for query in (a, f"{a} - Topic"):
            if len(cands) >= 8:
                break
            params = {"cmd": "search", "query": query, "limit": limit}
            result, _ = self._run_worker(params, timeout=SEARCH_TIMEOUT_S)
            if result is None:
                result = self._run_inprocess(params)
            before = len(cands)
            for t in (result or {}).get("tracks") or []:
                cid = str(t.get("artist_id") or "").strip()
                name = str(t.get("artist") or "").strip()
                if cid.startswith("UC") and name and cid not in cands:
                    cands[cid] = name
            # второй запрос нужен, только если первый не нашёл ни одного
            # канала с именем артиста
            if any(channel_name_score(n, a) == 3 for n in cands.values()):
                break
            if len(cands) > before and \
                    any(channel_name_score(n, a) > 0 for n in cands.values()):
                break
        matched = [(channel_name_score(n, a), cid, n)
                   for cid, n in cands.items() if channel_name_score(n, a) > 0]
        matched.sort(key=lambda x: -x[0])
        out = [{"id": cid, "name": n, "score": sc} for sc, cid, n in matched[:6]]
        if out:
            log_info(f"YT: каналы артиста «{a}»: "
                     + ", ".join(f"{c['name']} ({c['id'][:12]}…)" for c in out[:3]))
        return out

    def get_playlist(self, url, limit=500):
        """Плейлист YouTube целиком (импорт плейлистов, v1.3.28): flat-извлечение
        без скачивания. Возвращает (name, tracks) | ("", []).
        Большой плейлист может читаться до пары минут — зовётся из фонового потока."""
        log_info(f"YT: плейлист {url} (limit={limit})...")
        params = {"cmd": "playlist", "url": url, "limit": limit}
        # большой плейлист читается дольше поиска — таймаут 5 минут
        result, _ = self._run_worker(params, timeout=300)
        if result is None:
            result = self._run_inprocess(params)
        if not result or result.get("status") != "ok":
            err = (result or {}).get("err", "нет ответа воркера")
            log_error(f"YT: ошибка получения плейлиста: {err[:120]}")
            return "", []
        tracks = result.get("tracks", [])
        name = result.get("name", "")
        log_info(f"YT: плейлист «{name}» -> {len(tracks)} треков")
        return name, tracks

    def fetch_chapters(self, url):
        """Главы/описание трека БЕЗ скачивания (v1.4.0): лёгкий
        extract_info(download=False) в воркере. Возвращает dict
        {"chapters": [...], "description": str} | None.
        Зовётся из фонового потока (запрос к YouTube 1-3 с)."""
        params = {"cmd": "chapters", "url": url}
        result, _ = self._run_worker(params, timeout=60)
        if result is None:
            result = self._run_inprocess(params)
        if not result or result.get("status") != "ok":
            err = (result or {}).get("err", "нет ответа воркера")
            log_error(f"YT: главы не получены: {err[:120]}")
            return None
        return {"chapters": result.get("chapters") or [],
                "description": result.get("description") or ""}

    def get_radio(self, video_id, limit=25):
        """«Радио» YouTube из одного трека (v1.4.0): ассоциированный микс
        RD<id> (кнопка «Начать радио» на YouTube), flat-извлечение без
        скачивания. Возвращает список треков | []. Зовётся из фонового потока."""
        vid = str(video_id or "").strip()
        if not vid:
            return []
        radio_url = f"https://www.youtube.com/watch?v={vid}&list=RD{vid}"
        log_info(f"YT: радио по треку {vid} (limit={limit})...")
        params = {"cmd": "playlist", "url": radio_url, "limit": limit}
        result, _ = self._run_worker(params, timeout=120)
        if result is None:
            result = self._run_inprocess(params)
        if not result or result.get("status") != "ok":
            err = (result or {}).get("err", "нет ответа воркера")
            log_error(f"YT: радио не получено: {err[:120]}")
            return []
        tracks = result.get("tracks", [])
        log_info(f"YT: радио отдало {len(tracks)} треков")
        return tracks

    # ============================================================
    # Скачивание
    # ============================================================
    def download_track(self, url, output_path, progress_callback=None,
                       cancel_check=None, allow_explicit=False, cookies=None,
                       chapters_out=None, _healed=False):
        """
        Скачивает аудио с YouTube и конвертирует в MP3 через встроенный ffmpeg.
        Возвращает: путь к файлу | "AGE_RESTRICTED" (18+ запрещён в настройках)
                  | "AGE_FAILED" (18+ разрешён, но обойти не вышло)
                  | CANCELLED | None.

        progress_callback(downloaded_bytes, total_bytes|0) — для статус-бара.
        cancel_check() -> True — мгновенная отмена (пользователь выбрал другой трек).
        chapters_out: если dict — в него пишутся "chapters"/"description",
        извлечённые попутно с скачиванием (v1.4.0: главы на прогресс-баре).
        _healed: внутренний — уже прошли через runtime-обновление yt-dlp,
        второй раз самоисцеляться не делаем (иначе цикл при вечной поломке).
        """
        self.last_fail_kind = None
        log_info(f"YT: скачивание {url[:60]}...")
        print(f"\n[YT] === НАЧАЛО СКАЧИВАНИЯ YOUTUBE ===")
        print(f"[YT] URL: {url[:80]}...")
        print(f"[YT] 18+ обход: {'вкл' if allow_explicit else 'выкл'} | cookies: {'да' if self._cookie_opts(cookies) else 'нет'}")

        # v1.3.30-фикс: срезаем ровно суффикс ".mp3". Раньше replace() заменял
        # ВСЕ вхождения по всему пути — каталог с ".mp3" в имени ломал путь.
        base_path = output_path[:-4] if output_path.endswith(".mp3") else output_path

        # v1.4.10 (test): альтернативный бэкенд (Cobalt/Invidious/Piped) —
        # один HTTP-запрос вместо полного extract'а yt-dlp. Если бэкенд молчит,
        # вернёт None и мы прозрачно падаем в обычную цепочку yt-dlp ниже:
        # режим test никогда не ломает скачивание. (Порядок: base_path уже
        # вычислен выше — ревью ловило NameError при включённом бэкенде.)
        if self.alt_backend:
            alt = self._try_alt_download(url, base_path, progress_callback, cancel_check)
            if alt == CANCELLED:
                return CANCELLED
            if alt:
                print(f"[YT] alt-backend '{self.alt_backend}': готово")
                return alt
            print(f"[YT] alt-backend '{self.alt_backend}': не ответил — fallback на yt-dlp")

        dl_opts = {
            "outtmpl": base_path + ".%(ext)s",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }

        attempts = self._build_attempts(allow_explicit, cookies)
        age_blocked = False
        last_err = None

        for label, extra in attempts:
            # Отмена ДО новой попытки
            if cancel_check is not None:
                try:
                    if cancel_check():
                        self._clean_partials(base_path)
                        return CANCELLED
                except Exception:
                    pass

            opts = {**self.ydl_base_opts, **dl_opts, **extra}
            log_info(f"YT: попытка клиента '{label}' (из {len(attempts)})")

            params = {"cmd": "download", "url": url, "base_path": base_path, "opts": opts}
            result, cancelled = self._run_worker(
                params,
                cancel_check=cancel_check,
                progress_callback=progress_callback,
                timeout=DOWNLOAD_TIMEOUT_S,
            )
            if result is None and not cancelled:
                # subprocess недоступен — запасной режим в текущем процессе
                result = self._run_inprocess(params, progress_callback=progress_callback)

            if cancelled:
                self._clean_partials(base_path)
                log_info("YT: загрузка отменена")
                print("[YT] Загрузка отменена")
                return CANCELLED

            status = (result or {}).get("status")
            err_str = str((result or {}).get("err", ""))

            if status == "cancelled":
                self._clean_partials(base_path)
                return CANCELLED

            if status == "age_restricted":
                age_blocked = True
                if not allow_explicit:
                    log_error("YT: трек требует авторизации 18+ (обход выключен)")
                    print(f"[YT] [18+] Трек age-restricted. Разрешите 18+ в настройках (⚙).")
                    return "AGE_RESTRICTED"
                log_error(f"YT: клиент '{label}' не прошёл 18+ — пробуем следующий")
                continue

            if status == "ok":
                saved_file = result.get("path")
                # v1.4.0: главы/описание из той же выгрузки — без лишнего запроса
                if isinstance(chapters_out, dict):
                    try:
                        chapters_out["chapters"] = result.get("chapters") or []
                        chapters_out["description"] = result.get("description") or ""
                    except Exception:
                        pass
                break  # успех — выходим из цепочки

            # status == "error": ретрай другим клиентом на «знакомых» ошибках
            if err_str and any(x in err_str.lower() for x in RETRY_HINTS):
                log_error(f"YT: клиент '{label}': {err_str[:120]}")
                last_err = err_str
                continue  # пробуем другой player_client

            log_error(f"YT: ошибка скачивания: {err_str[:160]}")
            print(f"[YT] ОШИБКА: {err_str[:200]}")
            return None

        # Все попытки кончились без успеха
        else:
            if age_blocked:
                log_error("YT: 18+ обойти не удалось ни одним клиентом")
                print(f"[YT] [18+] Не удалось обойти: нужен вход (cookies) или другой трек.")
                return "AGE_FAILED"
            if last_err is not None:
                print(f"[YT] ОШИБКА: {str(last_err)[:200]}")
                # v1.4.8: бот-стена всеми клиентами — честная подсказка в UI
                low = str(last_err).lower()
                if "not a bot" in low or "sign in to confirm" in low:
                    self.last_fail_kind = "bot_wall"
                    log_error("YT: бот-стена на всех клиентах — нужны cookies (⚙ -> YouTube)")
                elif self._looks_outdated(last_err):
                    # v1.4.10: экстрактор устарел (YouTube поменял внутренности,
                    # yt-dlp релиза их не понимает). Пытаемся самоисцелиться:
                    # свежий standalone yt-dlp -> повтор цепочки ОДИН раз.
                    self.last_fail_kind = "outdated"
                    if not _healed and self._heal_on_outdated(
                            last_err, cancel_check=cancel_check,
                            progress_callback=progress_callback):
                        log_info("YT: yt-dlp обновлён (runtime) — повтор скачивания")
                        return self.download_track(
                            url, output_path,
                            progress_callback=progress_callback,
                            cancel_check=cancel_check,
                            allow_explicit=allow_explicit, cookies=cookies,
                            chapters_out=chapters_out, _healed=True)
            return None

        if cancel_check is not None:
            try:
                if cancel_check():
                    self._clean_partials(base_path)
                    return CANCELLED
            except Exception:
                pass

        if not saved_file or not os.path.exists(saved_file):
            log_error("YT: файл не появился на диске")
            print(f"[YT] ОШИБКА: файл не найден на диске")
            return None

        size = os.path.getsize(saved_file)
        print(f"[YT] На диске: {size/1024/1024:.2f} MB ({size:,} байт)")
        log_info(f"YT: сохранено {size/1024/1024:.2f} MB -> {saved_file}")

        if size < 100 * 1024:
            log_error(f"YT: файл слишком мал ({size} байт)")
            try:
                os.remove(saved_file)
            except Exception:
                pass
            return None

        # Файл в кэше — подрезаем кэш по LRU (лимит MAX_CACHE_MB)
        try:
            cleanup_cache()
        except Exception:
            pass

        print(f"[YT] === СКАЧИВАНИЕ ЗАВЕРШЕНО ===\n")
        return saved_file

    def _try_alt_download(self, url, base_path, progress_callback=None, cancel_check=None):
        """v1.4.10 (test): скачать аудио через альтернативный бэкенд.

        Возвращает путь к файлу | None (бэкенд не сработал — fallback на yt-dlp)
        | CANCELLED. Никогда не бросает исключений наружу.
        Cobalt отдаёт готовый MP3 (туннель с конвертом на своей стороне);
        Invidious/Piped дают m4a — конвертим встроенным ffmpeg в mp3 192k.
        """
        import yt_alt_api

        try:
            ext, direct = yt_alt_api.resolve_audio(
                url, self.alt_backend, base=self.alt_base, api_key=self.alt_key)
        except Exception as e:
            log_error(f"YT alt[{self.alt_backend}]: {e}")
            return None
        if not direct:
            return None

        import requests
        raw_path = base_path + ext
        mp3_path = base_path + ".mp3"

        def _alt_cleanup():
            """Недокачка/заглушка не должна остаться: кэш-логика UI ищет файлы
            base_path.{mp3,m4a,webm,...} по размеру >= 100 KB — частичный файл
            мог бы быть потом «сыгран» как кэшированный."""
            for p in (raw_path, mp3_path):
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except OSError:
                    pass

        print(f"[YT] alt-backend '{self.alt_backend}': качаем прямую ссылку")
        try:
            with requests.get(direct, stream=True, timeout=(10, 30),
                              headers={"User-Agent": yt_alt_api._UA}) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length") or 0)
                if total > ALT_MAX_DOWNLOAD_BYTES:
                    raise RuntimeError(f"content-length {total} байт — выше лимита "
                                       f"{ALT_MAX_DOWNLOAD_BYTES}")
                done = 0
                last_pb = 0.0
                with open(raw_path, "wb") as f:
                    for chunk in r.iter_content(1024 * 1024):
                        if cancel_check is not None:
                            try:
                                if cancel_check():
                                    f.close()
                                    _alt_cleanup()
                                    return CANCELLED
                            except Exception:
                                pass
                        if chunk:
                            # инстанс мог соврать в content-length — считаем фактические байты
                            if done + len(chunk) > ALT_MAX_DOWNLOAD_BYTES:
                                raise RuntimeError("фактический размер превысил лимит "
                                                   f"{ALT_MAX_DOWNLOAD_BYTES} (инстанс врёт?)")
                            f.write(chunk)
                            done += len(chunk)
                        # троттлинг прогресса 0.5с — как у воркера: UI-очередь не заливаем
                        now = time.monotonic()
                        if progress_callback and total and (now - last_pb) >= 0.5:
                            last_pb = now
                            try:
                                progress_callback(done, total)
                            except Exception:
                                pass
        except Exception as e:
            log_error(f"YT alt[{self.alt_backend}]: скачивание упало: {e}")
            _alt_cleanup()
            return None

        # инстансы иногда кладут HTML-заглушку — проверяем размер как кэш-логика UI
        try:
            if os.path.getsize(raw_path) < 100 * 1024:
                raise RuntimeError("файл подозрительно мал (заглушка/ошибка)")
        except Exception as e:
            log_error(f"YT alt[{self.alt_backend}]: {e}")
            _alt_cleanup()
            return None

        if ext != ".mp3":
            ffmpeg = get_ffmpeg_exe()
            try:
                proc = subprocess.run(
                    [ffmpeg, "-y", "-loglevel", "error", "-i", raw_path,
                     "-vn", "-codec:a", "libmp3lame", "-b:a", "192k", mp3_path],
                    capture_output=True, timeout=300)
                if proc.returncode != 0 or not os.path.exists(mp3_path) \
                        or os.path.getsize(mp3_path) < 100 * 1024:
                    raise RuntimeError(f"ffmpeg rc={proc.returncode}: "
                                       f"{(proc.stderr or b'')[-200:]}")
            except Exception as e:
                log_error(f"YT alt[{self.alt_backend}]: конверт в mp3 не удался: {e}")
                _alt_cleanup()
                return None
            try:
                os.remove(raw_path)
            except OSError:
                pass
        try:
            progress_callback and progress_callback(
                os.path.getsize(mp3_path), os.path.getsize(mp3_path))
        except Exception:
            pass
        return mp3_path

    @staticmethod
    def _clean_partials(base_path):
        """Убирает недокачанные .part после отмены (диск не замусоривается)."""
        try:
            for f in glob.glob(base_path + "*.part") + glob.glob(base_path + "*.ytdl"):
                try:
                    os.remove(f)
                except Exception:
                    pass
        except Exception:
            pass

    def _fmt(self, sec):
        s = int(sec)
        return f"{s//60}:{s%60:02d}"
