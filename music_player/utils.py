"""
Утилиты: логирование, кэш, настройки, универсальная загрузка картинок
"""
import os
import sys
import json
import re
import shutil
import logging
import hashlib
import urllib.request
from pathlib import Path

# v1.3.24: в переносимой сборке (PyInstaller) config.json / player.log / cache/
# создаются рядом с LRed.exe (sys.executable) — портативную папку можно
# целиком носить на флешке. При обычном запуске из исходников всё по-прежнему
# рядом с кодом. v1.3.36: macOS-исключение — sys.executable внутри
# LRed.app/Contents/MacOS, настройки в бандле пропали бы при замене .app
# на новую версию; на маке живём в стандартном каталоге приложений.
if getattr(sys, "frozen", False):
    if sys.platform == "darwin":
        APP_DIR = Path.home() / "Library" / "Application Support" / "LRed"
        APP_DIR.mkdir(parents=True, exist_ok=True)
    else:
        APP_DIR = Path(sys.executable).parent
else:
    APP_DIR = Path(__file__).parent

CACHE_DIR = APP_DIR / "cache"
COVERS_CACHE = CACHE_DIR / "covers"
AUDIO_CACHE = CACHE_DIR / "audio"
LYRICS_CACHE = CACHE_DIR / "lyrics"   # тексты песен (.json) — v1.3.18
CONFIG_FILE = APP_DIR / "config.json"
LOG_FILE = APP_DIR / "player.log"

MAX_CACHE_MB = 500  # дефолт лимита (фактический лимит живёт в config.cache_limit_mb
                    # и обслуживается CacheManager из cache_manager.py — v1.3.20)

# Sentinel: загрузка отменена (пользователь выбрал другой трек).
# Живёт здесь, чтобы audio_player и youtube_api использовали один и тот же.
CANCELLED = "cancelled"

for d in [CACHE_DIR, COVERS_CACHE, AUDIO_CACHE, LYRICS_CACHE]:
    d.mkdir(parents=True, exist_ok=True)

# v1.4.3: FileHandler создаётся ДО basicConfig — совместимость с Python 3.8
# (vermin относит encoding= внутри вызова к basicConfig, который получил этот
# kwarg только в 3.9; на самом деле у FileHandler он есть с ранних версий).
_file_log_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[_file_log_handler, logging.StreamHandler()]
)
logger = logging.getLogger("music_player")

def log_error(msg, exc=None):
    if exc:
        logger.error(f"{msg}: {exc}")
    else:
        logger.error(msg)

def log_info(msg):
    logger.info(msg)

def load_config():
    defaults = {
        "soundcloud": {"client_id": None},
        "metadata": {
            "source": "auto"   # auto | deezer | itunes | musicbrainz | off
        },
        "queue": {
            "loop": True,             # зацикливать список по кругу
            "repeat_one": False,      # 🔁 повтор текущего трека (v1.3.23)
            "recommend_on_end": True, # рекомендации, когда список закончился
            "fallback_enabled": True, # автопереход при ошибке трека
            "fallback_limit": 6,      # макс. попыток подряд
            # v1.4.0: умный предзагрузчик — сколько секунд до конца текущего
            # трека начинать качать следующий в кэш (0 = выключить)
            "prefetch_sec": 18
        },
        "youtube": {
            "allow_explicit": False,  # разрешить треки 18+ (обход age-gate)
            "cookies": ""             # браузер (chrome/firefox/edge) или путь к cookies.txt
        },
        "ui": {
            "icon_mode": "emoji",    # emoji | plain
            "theme": "dark",         # ключ темы из themes.THEMES (или "custom")
            "layout": "default",     # v1.3.32: вид интерфейса default|spotify|nuclear (старые classic|compact|mini мигрируют)
            "lyrics_open": False,    # панель «Текст песни» открыта при старте
            # v1.4.13: «Своя тема» — полная палитра (24 ключа themes.REQUIRED_KEYS)
            # + база, от которой она собрана. None = пользователь ещё не собирал.
            "custom_theme": None,
            # v1.4.13: обои фона — путь к нормализованной PNG в каталоге конфига,
            # режим (cover|tile|center), затемнение и «просвечивание панелей» в %
            "wallpaper": {"path": None, "mode": "cover", "dim": 40, "tint": 0}
        },
        "volume": 0.7,
        # Скорость/тон (v1.4.0): Nightcore / Slowed+Reverb через встроенный
        # ffmpeg. rate — темп 0.75..1.5, pitch — полутона -6..+6, echo — эхо.
        "speed": {
            "rate": 1.0,
            "pitch": 0.0,
            "echo": False
        },
        "cache_limit_mb": 500,
        # Возобновление (v1.3.29): последний игравший трек сохраняется при выходе,
        # при следующем запуске ▶ продолжает с сохранённой секунды. last — данные
        # времени исполнения (трек+позиция), в defaults их нет сознательно.
        "playback": {
            "resume": True,
            # v1.4.6 gapless: следующий трек подгружается в mixer.music.queue()
            # и начинается без паузы. Опция, по умолчанию ВЫКЛ (аудио-поведение
            # не меняется молча). Линейная очередь и цикл; со Speed/Pitch/EQ и
            # в перемешивании — обычный переход.
            "gapless": False
        },
        # v1.4.6 Last.fm скробблинг: ключи автора (одни на всех пользователей
        # сборки) + сессионный ключ конкретного пользователя. Без ключей секция
        # в ⚙ показывает подсказку, фича считается выключенной.
        "lastfm": {
            "enabled": False,
            "api_key": "",
            "api_secret": "",
            "session_key": "",
            "username": ""
        },
        # Кэш (v1.3.20): по умолчанию аудио-кэш переживает перезапуск —
        # повтор избранного/свежих треков мгновенный даже после закрытия плеера.
        "cache": {
            "keep_audio_on_exit": True
        },
        # Мастер первого запуска (v1.3.20): False = показать окно настройки
        # (тема -> язык -> остальное). Записывается в True после завершения.
        "setup_done": False
    }
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            for key, val in defaults.items():
                if key not in cfg:
                    cfg[key] = val
                elif isinstance(val, dict):
                    for k, v in val.items():
                        if k not in cfg[key]:
                            cfg[key][k] = v
            return cfg
        except Exception as e:
            log_error("Ошибка загрузки конфига", e)
            # v1.3.30-фикс: битый config.json больше не затирается дефолтами.
            # Раньше сюда падали при прерванной записи (kill/сбой питания) и
            # settings пользователя (тема, cookies SoundCloud, громкость,
            # resume) молча уничтожались. Пробуем бэкап, дефолты — лишь если
            # и бэкап не читается.
            backup = Path(str(CONFIG_FILE) + ".bak")
            if backup.exists():
                try:
                    with open(backup, "r", encoding="utf-8") as f:
                        cfg = json.load(f)
                    log_info("Конфиг восстановлен из бэкапа")
                    for key, val in defaults.items():
                        if key not in cfg:
                            cfg[key] = val
                        elif isinstance(val, dict):
                            for k, v in val.items():
                                if k not in cfg[key]:
                                    cfg[key][k] = v
                    save_config(cfg)
                    return cfg
                except Exception as e2:
                    log_error("Бэкап конфига тоже повреждён", e2)
    save_config(defaults)
    return defaults

def save_config(cfg):
    # v1.3.30-фикс: атомарная запись (tmp + os.replace) + бэкап — по образцу
    # favorites_manager. Прежняя прямая open(..., "w") при сбое посреди записи
    # оставляла битый JSON, а load_config затем затирал настройки дефолтами.
    try:
        tmp = Path(str(CONFIG_FILE) + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        if CONFIG_FILE.exists():
            shutil.copy2(str(CONFIG_FILE), str(CONFIG_FILE) + ".bak")
        else:
            # Бэкап и при самой первой записи — как в favorites_manager
            shutil.copy2(str(tmp), str(CONFIG_FILE) + ".bak")
        os.replace(str(tmp), str(CONFIG_FILE))
    except Exception as e:
        log_error("Ошибка сохранения конфига", e)

def get_cache_path(url, subdir="covers"):
    h = hashlib.md5(url.encode()).hexdigest()
    ext = ".jpg" if subdir == "covers" else ".mp3"
    return CACHE_DIR / subdir / f"{h}{ext}"

def safe_id(value, fallback="no_id"):
    """Идентификатор трека для ИМЕНИ файла кэша (v1.4.11, аудит
    безопасности): только [A-Za-z0-9_-] и капа 64 символа.

    Трек может прийти не только из живого поиска, но и из импортированного
    плейлиста / старой библиотеки — id вида «../../evil» больше не может
    вывести путь кэш-файла за пределы каталога кэша (path traversal).
    Реальные id всех источников (цифровые SC/Deezer/HearThis, [A-Za-z0-9_-]
    YouTube/YTM/Audius) санитайзер не меняет — кэш не инвалидируется."""
    s = re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))[:64]
    return s or fallback

def cache_exists(url, subdir="covers"):
    return get_cache_path(url, subdir).exists()

# v1.4.11 (аудит): обложка больше 10 MB — не обложка. URL обложки может
# прийти из импортированного плейлиста/старой библиотеки — огромный (или
# бесконечный) ответ не должен съедать ОЗУ, поэтому читаем кусками.
COVER_MAX_BYTES = 10 * 1024 * 1024


def capped_read(resp, cap=COVER_MAX_BYTES, chunk=65536):
    """Байты ответа urlopen (файловой объект) кусками, с капой размера.
    Превышение капы поднимает ValueError — вызывающий ловит как ошибку сети."""
    buf = bytearray()
    while True:
        part = resp.read(chunk)
        if not part:
            break
        buf.extend(part)
        if len(buf) > cap:
            raise ValueError(f"ответ больше {cap // (1024 * 1024)} MB — не обложка")
    return bytes(buf)


def capped_read_requests(resp, cap=COVER_MAX_BYTES, chunk=65536):
    """Байты requests-ответа (запрос со stream=True) кусками, с капой.
    Соединение закрывается в любом случае (finally)."""
    try:
        buf = bytearray()
        for part in resp.iter_content(chunk):
            buf.extend(part)
            if len(buf) > cap:
                raise ValueError(f"ответ больше {cap // (1024 * 1024)} MB — не обложка")
        return bytes(buf)
    finally:
        try:
            resp.close()
        except Exception:
            pass


def save_to_cache(url, data, subdir="covers"):
    path = get_cache_path(url, subdir)
    # v1.4.11 (аудит подключений): обложка (байты) уже в кэше — НЕ
    # перекачиваем и не перезаписываем (SoundCloud/HearThis звали это без
    # проверки — каждая игра трека качала обложку заново). Текстовые записи
    # (кэш client_id SC) обновляются как раньше — ротация id не ломается.
    if isinstance(data, bytes) and path.exists():
        return str(path)
    try:
        mode = "wb" if isinstance(data, bytes) else "w"
        # v1.3.30-фикс: атомарная запись (tmp + os.replace). Прежние два потока
        # могли писать один файл параллельно — рваный файл оставался в кэше
        # навсегда (cache_exists() дальше говорил «есть» и не перекачивал).
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, mode, encoding="utf-8" if mode == "w" else None) as f:
            f.write(data)
        os.replace(str(tmp), str(path))
        cleanup_cache()
        return str(path)
    except Exception as e:
        log_error(f"Ошибка кэширования {url}", e)
        return None

def load_from_cache(url, subdir="covers", binary=True):
    path = get_cache_path(url, subdir)
    if not path.exists():
        return None
    try:
        mode = "rb" if binary else "r"
        with open(path, mode, encoding="utf-8" if not binary else None) as f:
            return f.read()
    except Exception as e:
        log_error(f"Ошибка чтения кэша {url}", e)
        return None

# Ленивые обёртки над CacheManager (v1.3.20): единый учёт audio+covers+lyrics,
# лимит из config.cache_limit_mb, защита играющего файла, удаление EQ-вариантов.
# Импорт внутри функций — cache_manager.py импортирует константы отсюда,
# обратный импорт на верхнем уровне дал бы цикл.

def get_cache_manager():
    from cache_manager import cache_manager
    return cache_manager


def sync_cache_limit_from_config(cfg=None):
    """Прочитать cache_limit_mb из конфига в менеджер. Зовётся при старте и
    после сохранения настроек. Возвращает текущий лимит."""
    try:
        cm = get_cache_manager()
        cm.set_limit((cfg or load_config()).get("cache_limit_mb", MAX_CACHE_MB))
        return cm.limit_mb
    except Exception as e:
        log_error("cache limit sync", e)
        return MAX_CACHE_MB


def cleanup_cache():
    """LRU-подрезка кэша до лимита (совместимая обёртка — зовётся из
    audio_player после каждой скачки)."""
    try:
        get_cache_manager().cleanup()
    except Exception as e:
        log_error("Ошибка очистки кэша", e)


# Кэш размера кэша на диске: статус-бар спрашивает его часто, а полный проход
# по сотням файлов кэша — лишний дисковый I/O (на low-end с HDD это заметно).
# Обновляем не чаще раза в 30 сек, после скачивания кэш и так подрезается.


def get_cache_size_mb():
    """Суммарный размер кэша (audio+covers+lyrics) в MB — теперь через
    CacheManager, который кэширует размеры каталогов на 30 сек."""
    try:
        return get_cache_manager().stats()["total"]
    except Exception as e:
        log_error("cache size", e)
        return 0.0

def download_image_urllib(url, save_path, timeout=10):
    if not url:
        return False
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        # v1.4.11 (аудит): кусками с капой — огромный ответ не съедает ОЗУ
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = capped_read(resp)
        with open(save_path, "wb") as f:
            f.write(data)
        return True
    except Exception as e:
        log_error(f"Ошибка загрузки изображения {url}", e)
        return False


# ============================================================
# Имена YouTube-каналов vs имя артиста (профиль артиста v1.4.7)
# ============================================================


def normalize_channel_name(name):
    """Нормализация имени YouTube-канала для сверки с именем артиста
    (профиль артиста v1.4.7). «Radiohead - Topic» / «RadioheadVEVO» /
    «Radiohead Official Artist» -> «radiohead»; пунктуация в пробел.
    Пустое/None -> "". Ничего не бросает."""
    s = str(name or "").lower().strip()
    if not s:
        return ""
    s = re.sub(r"[-\u2013\u2014]\s*topic\s*$", "", s)
    s = re.sub(r"(official\s+)?artist\s+channel\s*$", "", s)
    s = re.sub(r"(official\s*)?vevo\s*$", "", s)
    s = re.sub(r"\bofficial\b", " ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def channel_name_score(ch_name, artist):
    """Сходство имени канала с именем артиста: 3 = точное совпадение
    (после нормализации, включая склейку «ImagineDragons»/«Imagine Dragons»),
    2 = вхождение одного в другое (>= 4 символов — отсекает «X» против
    «XXX Remix»), 0 = не совпало. Пустые имена -> 0."""
    n = normalize_channel_name(ch_name)
    a = normalize_channel_name(artist)
    if not n or not a:
        return 0
    if n == a:
        return 3
    ns, as_ = n.replace(" ", ""), a.replace(" ", "")
    if ns == as_:
        return 3
    if len(ns) >= 4 and len(as_) >= 4 and (ns in as_ or as_ in ns):
        return 2
    return 0
