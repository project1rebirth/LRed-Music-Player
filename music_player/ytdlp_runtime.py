"""
ytdlp_runtime — RUNTIME-обновление yt-dlp для портативной сборки (v1.4.10).

ПРОБЛЕМА (хрупкость): yt-dlp зашит в exe при сборке релиза. YouTube регулярно
меняет внутренности, экстрактор устаревает — скачивание умирает до СЛЕДУЮЩЕГО
релиза плеера. В portable pip-обновление невозможно (кнопка пряталась, v1.3.24).

РЕШЕНИЕ: рядом с плеером (если каталог доступен для записи) или в каталоге
данных пользователя держим СВЕЖИЙ standalone-бинарник yt-dlp с GitHub-релизов
(yt-dlp.exe / yt-dlp_linux / yt-dlp_macos). Воркер выбирает его вместо
встроенного модуля, если его версия новее (см. yt_worker._runtime_bin).
Это же бинарник — тот, что сам проект yt-dlp обновляет чаще всего: поломка
YouTube чинится ДНЁМ, а не «когда выйдет релиз плеера».

Целостность: sha256 из GitHub API (поле digest у ассета); API недоступен
(лимит запросов) — фолбэк на PyPI для версии + статичная ссылка на релиз,
тогда проверяем только запуском (`--version`) и размером.

Модуль живёт и в главном процессе (⚙, самоисцеление), и в воркере. yt_dlp
НИКОГДА не импортируется здесь — главный процесс не должен платить ~70 MB ОЗУ.
"""
import os
import sys
import json
import time
import hashlib
import subprocess

RELEASES_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
PYPI_API = "https://pypi.org/pypi/yt-dlp/json"
STATIC_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/{name}"
_UA = "LRedMusicPlayer (github.com/project1rebirth/LRed-Music-Player)"
# Санитарный минимум размера бинарника (реальные yt-dlp: 20-45 MB).
# Константа — чтобы тесты могли её понизить под маленький стаб-файл.
MIN_BINARY_BYTES = 1_000_000

try:
    from utils import log_info, log_error
except Exception:  # нестандартная упаковка — молча работаем без лога
    def log_info(msg, *a):
        pass
    def log_error(msg, *a):
        pass


class YtdlpRuntimeError(Exception):
    """Ошибка обновления runtime-бинарника — текст для пользователя."""


# ============================================================
# Пути
# ============================================================
def _app_dir():
    return os.path.dirname(os.path.abspath(__file__))


def _exe_dir():
    """Каталог exe (frozen) или каталог модуля (исходники)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return _app_dir()


def _writable_dir(d):
    """Каталог d существует И в него можно писать (пробный файл)."""
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".mp_write_probe")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("1")
        os.remove(probe)
        return True
    except Exception:
        return False


def runtime_dir():
    """Каталог runtime-бинарника. MP_YTDLP_RUNTIME_DIR перекрывает всё (тесты).
    Порядок: рядом с exe (портативность на флешке) -> каталог данных пользователя."""
    env = (os.environ.get("MP_YTDLP_RUNTIME_DIR") or "").strip()
    if env:
        return env
    base = "LRedMusicPlayer"
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        user_dir = os.path.join(local, base, "yt-runtime")
    elif sys.platform == "darwin":
        user_dir = os.path.expanduser(
            "~/Library/Application Support/{}/yt-runtime".format(base))
    else:
        xdg = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        user_dir = os.path.join(xdg, base, "yt-runtime")
    exe_dir = os.path.join(_exe_dir(), "yt-runtime")
    # exe-каталог ценнее: всё носится одной папкой. Но в Program Files он
    # не пишется — тогда пользовательский.
    if _writable_dir(exe_dir):
        return exe_dir
    _writable_dir(user_dir)  # создаём заранее; ошибка записи всплывёт при скачивании
    return user_dir


def binary_name():
    if sys.platform == "win32":
        return "yt-dlp.exe"
    if sys.platform == "darwin":
        return "yt-dlp_macos"
    return "yt-dlp_linux"


def binary_path():
    return os.path.join(runtime_dir(), binary_name())


def marker_path():
    return os.path.join(runtime_dir(), "runtime.json")


# ============================================================
# Маркер версии (runtime.json)
# ============================================================
def read_marker():
    try:
        with open(marker_path(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _write_marker(info):
    tmp = marker_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=True, indent=1)
    os.replace(tmp, marker_path())


def installed_version():
    """Версия из маркера ('' если нет). Быстро, без запуска бинарника."""
    m = read_marker() or {}
    return str(m.get("version") or "")


def version_tuple(v):
    """'2026.12.12' -> (2026, 12, 12); мусор -> ()."""
    try:
        return tuple(int(x) for x in str(v).strip().split(".") if str(x).isdigit())
    except Exception:
        return ()


def is_newer(a, b):
    """True, если версия a строго новее b."""
    ta, tb = version_tuple(a), version_tuple(b)
    return bool(ta) and (not tb or ta > tb)


# ============================================================
# Запуск бинарника
# ============================================================
def _run_version(bin_path):
    """`yt-dlp --version` -> '2026.12.20' | '' (не запускается/мусор)."""
    try:
        kw = {}
        if os.name == "nt":
            kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        out = subprocess.run([bin_path, "--version"], capture_output=True,
                             text=True, timeout=25, **kw)
        if out.returncode == 0:
            lines = [ln.strip() for ln in (out.stdout or "").splitlines() if ln.strip()]
            if lines:
                return lines[0]
    except Exception:
        pass
    return ""


def ensure_usable():
    """Проверяет установленный бинарник запуском. Битое (оборванное) — удаляет
    вместе с маркером, чтобы воркер не вечно падал на нём. Возвращает версию | ''."""
    p = binary_path()
    if not os.path.isfile(p):
        return ""
    v = _run_version(p)
    if not v:
        log_error(f"YTDLP-RT: бинарник не запускается, удаляю: {p}")
        remove_runtime()
        return ""
    return v


# ============================================================
# Свежая версия (GitHub API, фолбэк PyPI)
# ============================================================
def latest_release():
    """Данные свежего релиза под ТЕКУЩУЮ платформу:
    {"version", "url", "name", "digest", "size"} | None. Ничего не бросает."""
    name = binary_name()
    headers = {"User-Agent": _UA, "Accept": "application/vnd.github+json"}
    # Опциональный токен (переменная окружения): снимает лимит 60 запросов/час
    # для безаутентифицированных. Пользователи его не имеют — это норм.
    tok = (os.environ.get("GITHUB_TOKEN") or "").strip()
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    try:
        import requests
        r = requests.get(RELEASES_API, timeout=15, headers=headers)
        if r.status_code == 200:
            d = r.json()
            tag = str(d.get("tag_name") or "").lstrip("v")
            for a in d.get("assets") or []:
                if a.get("name") == name:
                    return {"version": tag,
                            "url": a.get("browser_download_url") or STATIC_URL.format(name=name),
                            "name": name,
                            "digest": str(a.get("digest") or ""),
                            "size": int(a.get("size") or 0)}
            if tag:
                # релиз есть, ассета с этим именем нет (переименовали) — статичный URL
                return {"version": tag, "url": STATIC_URL.format(name=name),
                        "name": name, "digest": "", "size": 0}
    except Exception as e:
        log_error(f"YTDLP-RT: GitHub API недоступен: {str(e)[:120]}")
    # Фолбэк: версия с PyPI, ссылка статичная (digest неизвестен)
    try:
        import requests
        r = requests.get(PYPI_API, timeout=15, headers=headers)
        if r.status_code == 200:
            v = str((r.json().get("info") or {}).get("version") or "")
            if v:
                return {"version": v, "url": STATIC_URL.format(name=name),
                        "name": name, "digest": "", "size": 0}
    except Exception:
        pass
    return None


# ============================================================
# Скачивание
# ============================================================
def download(progress_cb=None, cancel_check=None):
    """Скачивает свежий бинарник в runtime_dir, проверяет sha256, пишет маркер.
    Возвращает маркер {"version", "sha256", "asset", "installed", "size"}.
    Бросает YtdlpRuntimeError с человеческим текстом; отмену тоже несёт он."""
    rel = latest_release()
    if not rel or not rel.get("version") or not rel.get("url"):
        raise YtdlpRuntimeError("не удалось узнать свежую версию (сеть недоступна?)")
    dst = binary_path()
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
    except Exception as e:
        raise YtdlpRuntimeError(f"нет места для записи: {str(e)[:80]}")

    tmp = dst + ".part"
    got, digest_hex = 0, ""
    try:
        import requests
        with requests.get(rel["url"], stream=True, timeout=(10, 60),
                          headers={"User-Agent": _UA}) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length") or 0) or int(rel.get("size") or 0)
            h = hashlib.sha256()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 16):
                    if cancel_check is not None:
                        try:
                            if cancel_check():
                                raise YtdlpRuntimeError("отменено")
                        except YtdlpRuntimeError:
                            raise
                        except Exception:
                            pass
                    if chunk:
                        h.update(chunk)
                        got += len(chunk)
                        f.write(chunk)
                        if callable(progress_cb):
                            try:
                                progress_cb(got, total)
                            except Exception:
                                pass
        digest_hex = h.hexdigest()
    except YtdlpRuntimeError:
        _rm(tmp)
        raise
    except Exception as e:
        _rm(tmp)
        raise YtdlpRuntimeError(f"скачивание не удалось: {str(e)[:120]}")

    digest = (rel.get("digest") or "").lower()
    if digest.startswith("sha256:"):
        digest = digest.split(":", 1)[1]
    if digest and digest_hex.lower() != digest:
        _rm(tmp)
        raise YtdlpRuntimeError("sha256 не совпал — файл повреждён или подменён")
    if got < MIN_BINARY_BYTES:
        _rm(tmp)
        raise YtdlpRuntimeError(f"файл слишком мал ({got} байт)")
    if os.name != "nt":
        try:
            os.chmod(tmp, 0o755)
        except Exception:
            pass
    os.replace(tmp, dst)
    info = {"version": rel["version"], "sha256": digest_hex,
            "asset": rel["name"], "installed": time.strftime("%Y-%m-%d %H:%M:%S"),
            "size": got}
    try:
        _write_marker(info)
    except Exception as e:
        log_error(f"YTDLP-RT: маркер не записан: {str(e)[:80]}")
    log_info(f"YTDLP-RT: установлен {rel['version']} ({got / 1e6:.1f} MB) -> {dst}")
    return info


def _rm(path):
    try:
        os.remove(path)
    except Exception:
        pass


def remove_runtime():
    """Полный снос runtime-установки (битый бинарник, откат)."""
    for f in (binary_path(), marker_path(), binary_path() + ".part"):
        _rm(f)


def status():
    """Карточка для ⚙: {"installed", "latest", "path"} (сеть может отсутствовать)."""
    st = {"installed": "", "latest": None, "path": binary_path()}
    if os.path.isfile(binary_path()):
        st["installed"] = ensure_usable() or installed_version()
    rel = latest_release()
    if rel:
        st["latest"] = rel["version"]
    return st


def can_heal_from(version=""):
    """True, если runtime поможет: свежая версия в сети НОВЕЕ указанной/установленной."""
    cur = version or installed_version()
    rel = latest_release()
    if not rel or not rel.get("version"):
        return None  # сеть недоступна — судить нельзя
    return is_newer(rel["version"], cur)
