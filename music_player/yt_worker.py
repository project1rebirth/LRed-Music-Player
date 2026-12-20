"""
yt_worker — ОТДЕЛЬНЫЙ ПРОЦЕСС для всей работы с yt-dlp.

Зачем: импорт yt_dlp добавляет ~70 MB ОЗУ НАВСЕГДА. На low-end ПК (2-4 GB),
где плеер играет параллельно с игрой, это слишком дорого. Главный процесс
плеера больше никогда не импортирует yt_dlp — вместо этого он запускает
этот скрипт как subprocess: python yt_worker.py <cmd>, параметры через stdin.
Процесс живёт только пока идёт поиск/скачивание, потом ОЗУ возвращается ОС.

Протокол (stdout, построчно):
  @@PROG@downloaded|total   — прогресс скачивания
  @@RESULT@{json}           — финальный результат, последняя строка

Модуль можно импортировать и напрямую (fallback, если subprocess недоступен):
yt_dlp импортируется лениво ВНУТРИ функций, поэтому import yt_worker безопасен
и для главного процесса.

Команды:
  search   {"query": str, "limit": int}                        -> {"status":"ok","tracks":[...],
                                                                  "backend": "web"|"music",
                                                                  "ytdlp_version": "..."}
  channel  {"channel_id": str, "limit": int}                   -> {"status":"ok","tracks":[...]}   (профиль артиста)
  playlist {"url": str, "limit": int}                          -> {"status":"ok","name": str,
                                                                  "tracks":[...]}   (импорт плейлистов, v1.3.28)
  download {"url", "base_path", "opts": {...yt-dlp opts...}}   -> {"status":"ok","path":...}
                                                                | {"status":"age_restricted"}
                                                                | {"status":"error","err":...}

Важно про кодировки: результат печатается с ensure_ascii=True — строка
@@RESULT@ всегда чистый ASCII и не падает ни в одной консоли Windows
('charmap' codec / cp1251 / cp866). Запуск родителя задаёт PYTHONIOENCODING=utf-8
(for youtube_api._worker_env), иначе stdin/stdout воркера декодируются
в локальной кодировке — кириллические запросы превращались в абракадабру.

v1.4.8 — JS-рантайм для YouTube (quickjs-ng рядом с exe):
новый yt-dlp решает JS-челленджи YouTube (n/sig) внешним рантаймом.
БЕЗ рантайма экстрактор работает на урезанном наборе клиентов
(только visionos) — на многих сетях это и есть «Sign in to confirm
you're not a bot» и «не качает». В portable кладём qjs (~2 MB,
статически слинкован) рядом с exe: PyInstaller кладёт его в _internal,
воркер подставляет путь в opts["js_runtimes"] = {"quickjs": {"path": ...}}.
"""
import os
import sys
import json
import time

PROGRESS_THROTTLE = 0.5  # сек — не заливаем канал/статус-бар событиями


def _out(obj):
    # ensure_ascii=True: все не-ASCII символы уходят как \uXXXX — печать в
    # консоль/пайп не падает ('charmap' codec can't encode) ни на какой локали.
    print("@@RESULT@" + json.dumps(obj, ensure_ascii=True), flush=True)


def _emit_prog(done, total):
    print(f"@@PROG@{int(done or 0)}|{int(total or 0)}", flush=True)


def prepare_ffmpeg():
    """Делает встроенный ffmpeg (imageio-ffmpeg) видимым для yt-dlp."""
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        exe = get_ffmpeg_exe()
        d = os.path.dirname(exe)
        if d not in os.environ.get("PATH", ""):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
        return exe
    except Exception:
        return None


# ============================================================
# JS-РАНТАЙМ (v1.4.8): quickjs-ng для обхода YouTube-проверок
# ============================================================
# Порядок поиска: бандл (PyInstaller _internal / exe рядом / каталог модуля)
# -> PATH. Кэшируется: скачивание зовёт это на каждую попытку клиента.
_QJS_CACHE = {"path": None, "checked": False}


def _qjs_path():
    """Путь к qjs (quickjs-ng) или None. Бандл ценнее PATH: версия совпадает
    с той, что проверена в релизе."""
    if _QJS_CACHE["checked"]:
        return _QJS_CACHE["path"] or None
    _QJS_CACHE["checked"] = True
    import shutil
    name = "qjs.exe" if os.name == "nt" else "qjs"
    cands = []
    meipass = getattr(sys, "_MEIPASS", "")
    if meipass:
        cands.append(os.path.join(meipass, name))
    if getattr(sys, "frozen", False):
        cands.append(os.path.join(os.path.dirname(sys.executable), name))
    cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), name))
    for c in cands:
        if os.path.isfile(c):
            _QJS_CACHE["path"] = c
            return c
    _QJS_CACHE["path"] = shutil.which("qjs") or ""
    return _QJS_CACHE["path"] or None


def js_runtime_opts(opts):
    """Подмешивает js_runtimes с бандл-ным qjs. Опция пользователя
    (если когда-нибудь появится в opts) ценнее — не трогаем."""
    if opts.get("js_runtimes"):
        return opts
    p = _qjs_path()
    if not p:
        return opts
    out = dict(opts)
    out["js_runtimes"] = {"quickjs": {"path": p}}
    return out


def _qjs_version():
    """'QuickJS-ng 0.18.0' | '' — для ⚙ плеера, без импорта yt_dlp."""
    p = _qjs_path()
    if not p:
        return ""
    try:
        import subprocess as sp
        out = sp.run([p, "--help"], capture_output=True, text=True,
                     timeout=10).stdout or ""
        for line in out.splitlines():
            line = line.strip()
            if line.lower().startswith("quickjs"):
                return line
    except Exception:
        pass
    return ""


def make_hook(emit=None):
    """progress_hook с троттлингом 0.5с — канал/статус-бар не заливается."""
    emit = emit or _emit_prog
    last = {"t": 0.0}

    def hook(d):
        if d.get("status") == "downloading":
            now = time.time()
            if now - last["t"] < PROGRESS_THROTTLE:
                return
            last["t"] = now
            done = d.get("downloaded_bytes") or 0
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            try:
                emit(done, total)
            except TypeError:
                # старый 1-арговый колбэк
                try:
                    emit(done)
                except Exception:
                    pass
            except Exception:
                pass
        elif d.get("status") == "finished":
            try:
                emit(d.get("total_bytes") or d.get("downloaded_bytes") or 0, 0)
            except Exception:
                pass

    return hook


# ============================================================
# ПОИСК (flat — лёгкий, без расшифровки форматов)
#
# Цепочка бэкендов (v1.3.22): обычный ytsearch -> страница поиска
# YouTube Music (music.youtube.com). У старых версий yt-dlp и на
# бот-стенах web-выдача иногда приходит ПУСТОЙ (status ok, 0 треков) —
# тогда пробуем YT Music: другой эндпоинт, часто не забанен.
# ============================================================
def _entry_to_track(entry):
    """Flat-запись выдачи -> словарь трека плеера."""
    duration = entry.get("duration", 0) or 0
    thumbs = entry.get("thumbnails") or []
    return {
        "id": entry.get("id", "unknown"),
        "title": entry.get("title", "Unknown"),
        "artist": entry.get("uploader") or entry.get("channel") or "YouTube",
        # channel_id — для перехода на профиль артиста (v1.3.22)
        "artist_id": entry.get("channel_id") or "",
        "url": entry.get("url") or f"https://www.youtube.com/watch?v={entry.get('id')}",
        "duration": duration * 1000 if duration else 0,
        "duration_str": _fmt(duration),
        "artwork_url": thumbs[-1].get("url", "") if thumbs else "",
        "source": "youtube",
    }


def _ytdlp_version():
    try:
        import yt_dlp
        return getattr(yt_dlp.version, "__version__", "")
    except Exception:
        return ""


def _search_backend(ydl, limit, query):
    """Один бэкенд поиска -> список треков."""
    info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
    entries = list((info or {}).get("entries") or [])
    return [_entry_to_track(e) for e in entries if e]


def _search_backend_music(ydl, limit, query):
    """Запасной бэкенд: страница поиска YouTube Music.
    В flat-выдаче бывают не только треки, но и плейлисты/каналы
    (id вида UC.../PL...) без названия — отфильтровываем их."""
    from urllib.parse import quote
    url = "https://music.youtube.com/search?q=" + quote(query)
    info = ydl.extract_info(url, download=False)
    entries = list((info or {}).get("entries") or [])
    tracks = []
    for e in entries:
        if not e or not e.get("title"):
            continue
        vid = str(e.get("id") or "")
        if len(vid) != 11 or vid.startswith(("UC", "PL", "RD")):
            continue  # канал/плейлист/радио, а не видео
        e.setdefault("url", f"https://www.youtube.com/watch?v={vid}")
        tracks.append(_entry_to_track(e))
    return tracks[:limit]


def cmd_search(params, emit=None):
    import yt_dlp

    limit = int(params.get("limit") or 15)
    query = str(params.get("query") or "")
    opts = {
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 2,
        "extract_flat": True,
        "playlistend": limit,
    }
    backend = "web"
    tracks = []
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            tracks = _search_backend(ydl, limit, query)
    except Exception as e:
        tracks = []           # падение web-выдачи — пробуем YT Music
        last_web_err = str(e)
    else:
        last_web_err = ""

    if not tracks:
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                tracks = _search_backend_music(ydl, limit, query)
            backend = "music"
        except Exception:
            tracks = []

    result = {"status": "ok", "tracks": tracks, "backend": backend,
              "ytdlp_version": _ytdlp_version()}
    if last_web_err:
        result["web_err"] = last_web_err[:200]
    return result


# ============================================================
# ПРОФИЛЬ АРТИСТА (v1.3.22): видео канала flat-извлечением
# ============================================================
# v1.4.7: flat-выдача страницы канала не несёт uploader/channel у каждого
# видео — треки показывали artist="YouTube". Заголовок страницы канала
# yt-dlp даёт в info["title"] с сабтекстом («Канал - Videos» и т.п.) —
# срезаем его и подставляем имя канала в каждый трек.
_CHANNEL_SUFFIXES = (" - videos", " - home", " - tracks", " - playlists",
                     " - albums", " - singles", " - artist")


def _channel_display_name(title):
    """«Канал - Videos» -> «Канал»: имя канала из заголовка страницы."""
    t = str(title or "").strip()
    low = t.lower()
    for suf in _CHANNEL_SUFFIXES:
        if low.endswith(suf):
            return t[: len(t) - len(suf)].strip()
    return t


def cmd_channel(params, emit=None):
    import yt_dlp

    limit = int(params.get("limit") or 50)
    channel_id = str(params.get("channel_id") or "").strip()
    if not channel_id:
        return {"status": "error", "err": "пустой channel_id"}
    if channel_id.startswith("http"):
        url = channel_id.rstrip("/") + "/videos"
    else:
        url = f"https://www.youtube.com/channel/{channel_id}/videos"
    opts = {
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 2,
        "extract_flat": True,
        "playlistend": limit,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    entries = list((info or {}).get("entries") or [])
    ch_name = _channel_display_name((info or {}).get("title"))
    ch_id = (info or {}).get("channel_id") or channel_id
    tracks = []
    for e in entries:
        if not e:
            continue
        t = _entry_to_track(e)
        if t.get("artist") in ("", "YouTube") and ch_name:
            t["artist"] = ch_name
        if not t.get("artist_id") and ch_id:
            t["artist_id"] = ch_id
        tracks.append(t)
    return {"status": "ok", "tracks": tracks,
            "ytdlp_version": _ytdlp_version()}


# ============================================================
# ПЛЕЙЛИСТ ПО ССЫЛКЕ (v1.3.28, импорт плейлистов):
# flat-извлечение без скачивания — названия/каналы/длительности
# ============================================================
def cmd_playlist(params, emit=None):
    import yt_dlp

    limit = int(params.get("limit") or 500)
    url = str(params.get("url") or "").strip()
    if not url:
        return {"status": "error", "err": "пустой url"}
    opts = {
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": False,          # ТУТ нужен плейлист целиком
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 2,
        "extract_flat": True,
        "playlistend": limit,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    entries = list((info or {}).get("entries") or [])
    # возможна вложенность: entry -> "entries" (альбомы/каналы) — разворачиваем один уровень
    flat = []
    for e in entries:
        if e and isinstance(e.get("entries"), list):
            flat.extend(e2 for e2 in e["entries"] if e2)
        elif e:
            flat.append(e)
    tracks = [_entry_to_track(e) for e in flat[:limit] if e and e.get("title")]
    return {"status": "ok", "name": (info or {}).get("title") or "",
            "tracks": tracks, "ytdlp_version": _ytdlp_version()}


# ============================================================
# СКАЧИВАНИЕ (одна попытка; цепочка клиентов — в главном процессе)
# ============================================================
def _finalize_download(info, base_path):
    """Путь к готовому файлу: yt-dlp сам конвертирует в mp3 (FFmpegExtractAudio)."""
    if info and "requested_downloads" in info:
        for dl in info.get("requested_downloads", []):
            fp = dl.get("filepath", "")
            if fp and os.path.exists(fp):
                return fp
    for ext in ["mp3", "webm", "m4a", "ogg", "opus"]:
        candidate = f"{base_path}.{ext}"
        if os.path.exists(candidate):
            return candidate
    return None


def cmd_download(params, emit=None):
    import yt_dlp
    try:
        from yt_dlp.utils import AgeRestrictedError
    except ImportError:  # старые версии yt-dlp
        AgeRestrictedError = None

    ffmpeg_exe = prepare_ffmpeg()
    opts = dict(params.get("opts") or {})
    if ffmpeg_exe and not opts.get("ffmpeg_location"):
        opts["ffmpeg_location"] = ffmpeg_exe
    # cookiesfrombrowser в JSON приходит списком — yt-dlp ждёт кортеж
    cfb = opts.get("cookiesfrombrowser")
    if isinstance(cfb, list):
        opts["cookiesfrombrowser"] = tuple(cfb)
    # v1.4.8: JS-рантайм из бандла — без него YouTube-экстрактор живёт
    # на одном урезанном клиенте и ловит бот-стену на многих сетях
    opts = js_runtime_opts(opts)
    opts.setdefault("progress_hooks", []).append(make_hook(emit))

    url = params["url"]
    base_path = params["base_path"]

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as e:
        err_str = str(e)
        is_age = (AgeRestrictedError is not None and isinstance(e, AgeRestrictedError)) or \
                 any(x in err_str.lower() for x in
                     ("age-restricted", "age restricted", "confirm your age",
                      "sign in to confirm your age", "inappropriate"))
        if is_age:
            return {"status": "age_restricted"}
        return {"status": "error", "err": err_str[:300]}

    saved = _finalize_download(info, base_path)
    if not saved or not os.path.exists(saved):
        return {"status": "error", "err": "файл не появился на диске"}

    size = os.path.getsize(saved)
    if size < 100 * 1024:
        try:
            os.remove(saved)
        except Exception:
            pass
        return {"status": "error", "err": f"файл слишком мал ({size} байт)"}

    # v1.4.0: главы (кликабельные метки на прогресс-баре) и описание —
    # извлечены попутно, отдельного запроса к YouTube не нужно.
    # info["chapters"] — список {start_time, end_time, title} от самого
    # YouTube (авторские главы или автогенерация по таймкодам описания).
    chapters = []
    try:
        for c in (info or {}).get("chapters") or []:
            st = c.get("start_time")
            if st is None:
                continue
            chapters.append({"start": float(st),
                             "end": float(c["end_time"]) if c.get("end_time") is not None else None,
                             "title": (c.get("title") or "").strip()[:80]})
    except Exception:
        chapters = []
    description = ""
    try:
        description = (info.get("description") or "")[:40000]
    except Exception:
        pass

    return {"status": "ok", "path": saved, "size": size,
            "chapters": chapters, "description": description}


# ============================================================
# ГЛАВЫ ТРЕКА (v1.4.0) — только метаданные, без скачивания.
# Для уже закэшированных YouTube-треков: лёгкий extract_info(download=False)
# в фоновом потоке возвращает главы и описание (таймкоды из описания).
# ============================================================
def cmd_chapters(params, emit=None):
    import yt_dlp

    url = str(params.get("url") or "").strip()
    if not url:
        return {"status": "error", "err": "пустой url"}
    opts = {
        "nocheckcertificate": True,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 1,
    }
    # v1.4.8: главы берутся из полной выгрузки (player response) — она
    # требует JS-челленджи так же, как скачивание
    opts = js_runtime_opts(opts)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        return {"status": "error", "err": str(e)[:300]}

    chapters = []
    try:
        for c in (info or {}).get("chapters") or []:
            st = c.get("start_time")
            if st is None:
                continue
            chapters.append({"start": float(st),
                             "end": float(c["end_time"]) if c.get("end_time") is not None else None,
                             "title": (c.get("title") or "").strip()[:80]})
    except Exception:
        chapters = []
    duration = 0
    try:
        duration = float((info or {}).get("duration") or 0)
    except Exception:
        pass
    description = ""
    try:
        description = (info.get("description") or "")[:40000]
    except Exception:
        pass
    return {"status": "ok", "chapters": chapters, "description": description,
            "duration": duration}


# ============================================================
# ВЕРСИЯ yt-dlp (для ⚙ плеера, без импорта yt_dlp в главный процесс)
# ============================================================
def cmd_version(params, emit=None):
    return {"status": "ok", "version": _ytdlp_version(),
            "js_runtime": _qjs_version()}


# ============================================================
# RUNTIME yt-dlp (v1.4.10) — свежий бинарник вместо зашитого модуля
# ============================================================
# Хрупкость старой схемы: yt_dlp зашит в релиз плеера, YouTube ломает
# экстрактор между релизами — и скачивание умирает до следующей сборки.
# Лечение: ytdlp_runtime держит СВЕЖИЙ standalone-бинарник с GitHub-релизов
# (качает сам плеер: кнопка в ⚙ + автоисцеление при поломке скачивания).
# Воркер маршрутизирует команды: бинарник есть и новее встроенного модуля —
# работаем через его CLI (те же flat-выдачи и протокол результата), иначе —
# встроенный python-путь. Совместимость CLI-выдачи с python-путью даёт
# _entry_to_track / _finalize_download / _channel_display_name — общие.
import subprocess
import threading

_RUNTIME_CACHE = {"checked": False, "bin": None}
_CLI_VER = {}


class _RuntimeBroken(Exception):
    """Runtime-бинарник не запускается — чистим и возвращаемся в python-путь."""


def _bundled_ytdlp_version():
    try:
        import yt_dlp
        return getattr(yt_dlp.version, "__version__", "")
    except Exception:
        return ""


def _runtime_bin():
    """Путь к runtime-бинарнику | None. Правило: есть файл, маркер его версии
    новее встроенного модуля (или встроенный не читается вовсе). Живой ли
    бинарник, проверяем ЛЕНИВО — только при реальном запуске (каждый вызов
    воркера не должен платить ~0.5с за `--version`)."""
    if _RUNTIME_CACHE["checked"]:
        return _RUNTIME_CACHE["bin"]
    _RUNTIME_CACHE["checked"] = True
    try:
        import ytdlp_runtime as rt
        marker = rt.read_marker() or {}
        mv = rt.version_tuple(str(marker.get("version") or ""))
        if mv and os.path.isfile(rt.binary_path()):
            bv = rt.version_tuple(_bundled_ytdlp_version())
            if not bv or mv > bv:
                _RUNTIME_CACHE["bin"] = rt.binary_path()
    except Exception:
        _RUNTIME_CACHE["bin"] = None
    return _RUNTIME_CACHE["bin"]


def cli_version_of(bin_path):
    """Версия бинарника (кэш на процесс). Пустой ответ = бинарник бит —
    вычистить и уйти в встроенный модуль (_RuntimeBroken)."""
    if bin_path not in _CLI_VER:
        try:
            import ytdlp_runtime as rt
            v = rt._run_version(bin_path)
            if not v:
                if not rt.ensure_usable():
                    _RUNTIME_CACHE["bin"] = None
                raise _RuntimeBroken("runtime-бинарник не отвечает (--version)")
            _CLI_VER[bin_path] = v
        except _RuntimeBroken:
            raise
        except Exception:
            _CLI_VER[bin_path] = ""
    return _CLI_VER[bin_path]


def _runtime_version_label():
    """Версия для поля ytdlp_version у CLI-результатов — из маркера (без
    лишнего `--version` на каждый запуск воркера; точность — наша же запись)."""
    try:
        import ytdlp_runtime as rt
        return str((rt.read_marker() or {}).get("version") or "")
    except Exception:
        return ""


def _cli_env():
    """Окружение для CLI-потомка: UTF-8 + qjs рядом с exe в PATH —
    свежий yt-dlp найдёт JS-рантайм для челленджей без нашей подсказки."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    qjs = _qjs_path()
    if qjs:
        d = os.path.dirname(qjs)
        if d and d not in env.get("PATH", ""):
            env["PATH"] = d + os.pathsep + env.get("PATH", "")
    return env


def _cli_spawn(bin_path, args, stderr_to=None):
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        return subprocess.Popen([bin_path] + list(args), stdout=subprocess.PIPE,
                                stderr=stderr_to or subprocess.DEVNULL,
                                text=True, encoding="utf-8", env=_cli_env(), **kw)
    except OSError as e:
        # Бинарник умер на диске (битый/удалён) — вычистить и уйти в python-путь
        try:
            import ytdlp_runtime as rt
            if not rt.ensure_usable():
                _RUNTIME_CACHE["bin"] = None
        except Exception:
            pass
        raise _RuntimeBroken(str(e))


def _cli_extract_json(bin_path, args):
    """CLI -> построчный JSON из stdout (список dict). Для flat-выдач."""
    proc = _cli_spawn(bin_path, args)
    out = []
    try:
        for line in proc.stdout:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                pass
        try:
            proc.wait(timeout=15)
        except Exception:
            proc.kill()
    finally:
        try:
            proc.stdout.close()
        except Exception:
            pass
    return out


def _cli_common_args():
    return ["--no-check-certificate", "--no-warnings", "--quiet",
            "--socket-timeout", "20", "--retries", "2"]


def _cli_search_meta(bin_path, ydl_args, limit):
    """Общая обвязка flat-выдачи: список -> треки плеера (без не-видео id)."""
    lines = _cli_extract_json(bin_path, _cli_common_args()
                              + ["--flat-playlist", "--dump-json",
                                 "--playlist-end", str(limit)] + ydl_args)
    tracks = []
    for e in lines:
        if not e or not e.get("title"):
            continue
        vid = str(e.get("id") or "")
        if len(vid) != 11 or vid.startswith(("UC", "PL", "RD")):
            continue
        e.setdefault("url", f"https://www.youtube.com/watch?v={vid}")
        tracks.append(_entry_to_track(e))
    return tracks


def cli_search(bin_path, params):
    """CLI-поиск: web-выдача -> фолбэк страница YouTube Music (как python-путь)."""
    limit = int(params.get("limit") or 15)
    query = str(params.get("query") or "")
    backend, tracks, last_err = "web", [], ""
    try:
        tracks = _cli_search_meta(bin_path, [f"ytsearch{limit}:{query}"], limit)
        # web-выдача приходит в том же flat-формате; фильтр не-видео id —
        # в cli_search_meta, но для ytsearch отфильтровывать целиком нельзя:
        # там просто видео, все проходят фильтр по длине id.
    except Exception as e:
        last_err = str(e)
        tracks = []
    if not tracks:
        from urllib.parse import quote
        try:
            tracks = _cli_search_meta(
                bin_path, ["https://music.youtube.com/search?q=" + quote(query)], limit)
            backend = "music"
            tracks = tracks[:limit]
        except Exception:
            tracks = []
    result = {"status": "ok", "tracks": tracks, "backend": backend,
              "ytdlp_version": _runtime_version_label(), "engine": "runtime-cli"}
    if last_err:
        result["web_err"] = last_err[:200]
    return result


def cli_channel(bin_path, params):
    """CLI-профиль артиста: --dump-single-json даёт title + entries одним выстрелом."""
    limit = int(params.get("limit") or 50)
    channel_id = str(params.get("channel_id") or "").strip()
    if not channel_id:
        return {"status": "error", "err": "пустой channel_id"}
    if channel_id.startswith("http"):
        url = channel_id.rstrip("/") + "/videos"
    else:
        url = f"https://www.youtube.com/channel/{channel_id}/videos"
    data = _cli_extract_json(
        bin_path, _cli_common_args() + ["--flat-playlist", "--dump-single-json",
                                        "--playlist-end", str(limit), url])
    info = data[0] if data else {}
    entries = list(info.get("entries") or [])
    ch_name = _channel_display_name(info.get("title"))
    ch_id = info.get("channel_id") or channel_id
    tracks = []
    for e in entries:
        if not e:
            continue
        t = _entry_to_track(e)
        if t.get("artist") in ("", "YouTube") and ch_name:
            t["artist"] = ch_name
        if not t.get("artist_id") and ch_id:
            t["artist_id"] = ch_id
        tracks.append(t)
    return {"status": "ok", "tracks": tracks,
            "ytdlp_version": _runtime_version_label(), "engine": "runtime-cli"}


def cli_playlist(bin_path, params):
    """CLI-плейлист/радио: те же флаги, один JSON с entries."""
    limit = int(params.get("limit") or 500)
    url = str(params.get("url") or "").strip()
    if not url:
        return {"status": "error", "err": "пустой url"}
    data = _cli_extract_json(
        bin_path, _cli_common_args() + ["--flat-playlist", "--dump-single-json",
                                        "--playlist-end", str(limit), url])
    info = data[0] if data else {}
    entries = list(info.get("entries") or [])
    flat = []
    for e in entries:
        if e and isinstance(e.get("entries"), list):
            flat.extend(e2 for e2 in e["entries"] if e2)
        elif e:
            flat.append(e)
    tracks = [_entry_to_track(e) for e in flat[:limit] if e and e.get("title")]
    return {"status": "ok", "name": info.get("title") or "", "tracks": tracks,
            "ytdlp_version": _runtime_version_label(), "engine": "runtime-cli"}


def cli_chapters(bin_path, params):
    """CLI-главы: полный info-json без скачивания."""
    url = str(params.get("url") or "").strip()
    if not url:
        return {"status": "error", "err": "пустой url"}
    data = _cli_extract_json(bin_path, _cli_common_args()
                             + ["--skip-download", "--dump-json", url])
    info = data[0] if data else {}
    chapters = []
    try:
        for c in info.get("chapters") or []:
            st = c.get("start_time")
            if st is None:
                continue
            chapters.append({"start": float(st),
                             "end": float(c["end_time"]) if c.get("end_time") is not None else None,
                             "title": (c.get("title") or "").strip()[:80]})
    except Exception:
        chapters = []
    duration = 0
    try:
        duration = float(info.get("duration") or 0)
    except Exception:
        pass
    return {"status": "ok", "chapters": chapters,
            "description": (info.get("description") or "")[:40000],
            "duration": duration}


def _cli_opts_to_args(opts):
    """Dict-opts python-пути -> CLI-флаги. Переводим только то, что реально
    приходит из youtube_api.download_track / _build_attempts."""
    args = []
    if opts.get("nocheckcertificate"):
        args += ["--no-check-certificates"]
    if opts.get("quiet"):
        args += ["--quiet"]
    if opts.get("no_warnings"):
        args += ["--no-warnings"]
    if opts.get("noplaylist"):
        args += ["--no-playlist"]
    if opts.get("socket_timeout"):
        args += ["--socket-timeout", str(int(opts["socket_timeout"]))]
    if opts.get("retries"):
        args += ["--retries", str(int(opts["retries"]))]
    if opts.get("format"):
        args += ["--format", str(opts["format"])]
    if opts.get("concurrent_fragment_downloads"):
        # CLI-флаг называется --concurrent-fragments (в python-opts — concurrent_fragment_downloads)
        args += ["--concurrent-fragments", str(int(opts["concurrent_fragment_downloads"]))]
    if opts.get("http_chunk_size"):
        args += ["--http-chunk-size", str(int(opts["http_chunk_size"]))]
    if opts.get("ffmpeg_location"):
        args += ["--ffmpeg-location", str(opts["ffmpeg_location"])]
    cfb = opts.get("cookiesfrombrowser")
    if cfb:
        args += ["--cookies-from-browser", ":".join(str(x) for x in cfb if x)]
    elif opts.get("cookiefile"):
        args += ["--cookies", str(opts["cookiefile"])]
    for ex, kv in (opts.get("extractor_args") or {}).items():
        if not isinstance(kv, dict):
            continue
        parts = []
        for k, v in kv.items():
            vals = ",".join(str(x) for x in v) if isinstance(v, list) else str(v)
            parts.append(f"{k}={vals}")
        if parts:
            args += ["--extractor-args", f"{ex}:{'&'.join(parts)}"]
    for pp in opts.get("postprocessors") or []:
        if pp.get("key") == "FFmpegExtractAudio":
            args += ["--extract-audio", "--audio-format", str(pp.get("preferredcodec") or "mp3"),
                     "--audio-quality", str(pp.get("preferredquality") or "192")]
    if opts.get("outtmpl"):
        args += ["--output", str(opts["outtmpl"])]
    return args


def cli_download(bin_path, params, emit=None):
    """CLI-скачивание. Прогресс — через --progress-template в НАШ протокол
    @@PROG@done|total (эстимейт третьим полем, total приоритетнее);
    итог — --dump-json --no-simulate: одна строка JSON ПОСЛЕ обработки несёт
    filepath, главы и описание (всё, что python-путь брал из info)."""
    emit = emit or _emit_prog
    url = params["url"]
    base_path = params["base_path"]
    opts = dict(params.get("opts") or {})
    args = _cli_opts_to_args(opts) + [
        "--newline", "--progress", "--progress-template",
        "download:@@PROG@%(progress.downloaded_bytes)s|%(progress.total_bytes)s"
        "|%(progress.total_bytes_estimate)s",
        "--dump-json", "--no-simulate", url,
    ]
    proc = _cli_spawn(bin_path, args, stderr_to=subprocess.PIPE)
    print(f"@@CHILD@{proc.pid}", flush=True)  # родитель добьёт потомка при отмене

    errbuf = {"s": ""}

    def _pump_err():
        try:
            for line in proc.stderr:
                errbuf["s"] = (errbuf["s"] + line)[-2000:]
        except Exception:
            pass

    terr = threading.Thread(target=_pump_err, daemon=True)
    terr.start()

    info = None
    try:
        for line in proc.stdout:
            line = line.strip()
            if line.startswith("@@PROG@"):
                parts = line[7:].split("|")

                def _num(s):
                    try:
                        return int(float(s)) if s and s != "NA" else 0
                    except Exception:
                        return 0

                done = _num(parts[0]) if parts else 0
                tot = _num(parts[1]) if len(parts) > 1 else 0
                if not tot:
                    tot = _num(parts[2]) if len(parts) > 2 else 0
                try:
                    emit(done, tot)
                except TypeError:
                    try:
                        emit(done)
                    except Exception:
                        pass
                except Exception:
                    pass
            elif line.startswith("{"):
                try:
                    info = json.loads(line)  # последняя строка JSON — финальная
                except Exception:
                    pass
        try:
            proc.wait(timeout=20)
        except Exception:
            proc.kill()
    finally:
        try:
            proc.stdout.close()
        except Exception:
            pass
        try:
            proc.stderr.close()
        except Exception:
            pass
    terr.join(timeout=2.0)

    saved = _finalize_download(info, base_path)
    if saved and os.path.exists(saved):
        size = os.path.getsize(saved)
        if size >= 100 * 1024:
            chapters, description = [], ""
            try:
                for c in (info or {}).get("chapters") or []:
                    st = c.get("start_time")
                    if st is None:
                        continue
                    chapters.append({"start": float(st),
                                     "end": float(c["end_time"]) if c.get("end_time") is not None else None,
                                     "title": (c.get("title") or "").strip()[:80]})
            except Exception:
                chapters = []
            try:
                description = (info.get("description") or "")[:40000]
            except Exception:
                pass
            return {"status": "ok", "path": saved, "size": size,
                    "chapters": chapters, "description": description}
        _rm_quiet(saved)
        return {"status": "error", "err": f"файл слишком мал ({size} байт)"}

    err_tail = (errbuf["s"] or "").strip()
    low = err_tail.lower()
    if any(x in low for x in ("age-restricted", "age restricted", "confirm your age",
                              "inappropriate")):
        return {"status": "age_restricted"}
    err = err_tail.splitlines()[-1][:300] if err_tail else \
        (f"yt-dlp (runtime) вернул код {proc.returncode}" if proc.returncode
         else "файл не появился на диске")
    return {"status": "error", "err": err}


def _rm_quiet(path):
    try:
        os.remove(path)
    except Exception:
        pass


def cli_version(bin_path):
    return {"status": "ok", "version": cli_version_of(bin_path),
            "js_runtime": _qjs_version(), "engine": "runtime-cli"}


# ============================================================
# ВХОД
# ============================================================
def run_params(params, emit=None):
    """Точка входа для обоих режимов (subprocess и in-process fallback).
    v1.4.10: если есть свежий runtime-бинарник yt-dlp — команды идут через
    его CLI (см. выше); ломаться это не должно никогда: не запускается —
    вычистим и вернёмся к встроенному модулю."""
    cmd = params.get("cmd")
    bin_path = _runtime_bin()
    if bin_path:
        try:
            if cmd == "search":
                return cli_search(bin_path, params)
            if cmd == "channel":
                return cli_channel(bin_path, params)
            if cmd == "playlist":
                return cli_playlist(bin_path, params)
            if cmd == "version":
                return cli_version(bin_path)
            if cmd == "chapters":
                return cli_chapters(bin_path, params)
            if cmd == "download":
                return cli_download(bin_path, params, emit)
        except _RuntimeBroken:
            pass  # бинарник вычищен — ниже отработает встроенный python-путь
        except Exception as e:
            # CLI не смог (сеть/структура). Дублировать попытку встроенным
            # модулем смысла нет: та же сеть и тот же YouTube.
            return {"status": "error", "err": f"runtime yt-dlp: {str(e)[:280]}"}
    if cmd == "search":
        return cmd_search(params, emit)
    if cmd == "channel":
        return cmd_channel(params, emit)
    if cmd == "playlist":
        return cmd_playlist(params, emit)
    if cmd == "version":
        return cmd_version(params, emit)
    if cmd == "chapters":
        return cmd_chapters(params, emit)
    if cmd == "download":
        return cmd_download(params, emit)
    return {"status": "error", "err": f"неизвестная команда: {cmd}"}


def _fmt(sec):
    s = int(sec or 0)
    return f"{s // 60}:{s % 60:02d}"


if __name__ == "__main__":
    cmd_name = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        raw = sys.stdin.read()
        params = json.loads(raw) if raw else {}
        params["cmd"] = cmd_name
        _out(run_params(params))
    except Exception as e:
        _out({"status": "error", "err": str(e)[:300]})
        sys.exit(1)
