"""
LRed (LowRamed Music Player) v1.3.37 (8 Engines + Layout Modes: Default / Spotify / Nuclear)
SoundCloud + Bandcamp + YouTube + Deezer + iTunes + Audius + HearThis + ccMixter
v1.3.37: починка хоткеев, три бага: 1) глобальные медиа-клавиши были МЕРТВЫ
ВО ВСЕХ замороженных сборках — pynput выбирает бэкенд динамическим импортом
(pynput.keyboard._win32/_xorg), PyInstaller его не видел, from pynput import
keyboard падал с ImportError и except молча отключал хоткеи; бэкенды добавлены
в hiddenimports spec; 2) letter-хоткеи (Ctrl+T/F/L) не работали в русской
раскладке — ЙЦУКЕН даёт keysym Cyrillic_ie/a/el, латинские биндинги не
срабатывали; добавлен generic-диспетчер _hotkey_ctrl_any (специфичные биндинги
выигрывают — дублей нет, в полях ввода не глушится); 3) Key.media_stop
отсутствует в X11-перечне pynput — AttributeError на Linux глотался bare
except, stop не работал; теперь getattr. Диагностика: статус pynput в player.log.
v1.3.31: «режимы интерфейса» — три плотности одного UI, выбор кнопкой 🖼 или в ⚙:
Классический (960x820, всё на месте), Компактный (800x640, без био и ползунков
эквалайзера — для игры под музыку в углу экрана), Мини-плеер (480x560, карточка
= строка «Артист — Трек»). Выбор переживает перезапуск (config.ui.layout),
цвета не трогаются — за них отвечает система тем; порядок панелей карточки
восстанавливается канонический (forget->pack, pack() на уже упакованном виджете
переносит его в конец очереди упаковщика).
v1.3.30: проверка на баги — надёжное хранение: атомарная запись config.json/
history.json/плейлистов/текста песен (tmp + os.replace) + восстановление из
.bak (сбой питания больше не затирает настройки дефолтами); None-длительности
API (SoundCloud/Deezer/iTunes) не роняют поиск; негативный кэш обложек 404
работает (1 HEAD вместо запроса на каждом треке); Ctrl+T в поле ввода больше
не меняет тему; двойной клик по неподобранному пункту плейлиста играет найденное;
🔀-проход сбрасывается при смене очереди (id() -> ссылка на список).
v1.3.29: «удобные функции» — то, чего в ежедневном использовании не хватало:
🔀 перемешивание очереди (кнопка в панели управления, честный полный обход
списка без повторов до конца прохода, состояние переживает перезапуск);
⏱ таймер сна (15/30/45/60/90 мин, обратный отсчёт у кнопки, по истечении
воспроизведение останавливается); горячие клавиши окна (Space — пауза,
Ctrl+→/← — трек, Ctrl+↑/↓ — громкость, Delete — удалить из избранного/
плейлиста, Esc — панель текста, Ctrl+1..4 — вкладки, F5 — обновить поиск/ленту,
поля ввода не перехватываются); 📋 «Копировать: исполнитель — трек» во всех
контекстных меню (строка + ссылка в буфер — поделиться треком одним пунктом);
⏵ возобновление: при выходе запоминается последний трек и секунда, при
запуске карточка показывает «Продолжить: …», ▶ продолжает с сохранённого
места (галочка в ⚙, stream-радио ищется с нуля — там позиции нет).
v1.3.28: вкладка «♦ Плейлисты» — импорт плейлистов из сервисов и файлов:
по ссылке (YouTube/YouTube Music через yt-dlp, Spotify через публичную
embed-страницу, Deezer через публичный API — без ключей и логина), файлом
(M3U/M3U8, PLS, XSPF, CSV Exportify, TXT, JSON — экспорт VLC/foobar2000/
MediaMonkey и почти всех онлайн-конвертеров) и вставкой списка
«Исполнитель - Трек» (VK Музыка, Яндекс Музыка, Apple Music — то, что
экспортом не вытащить). Пункты автоматически подбираются в источниках
плеера (YouTube полными, дальше Deezer/Audius/HearThis) в фоновом потоке
с кнопкой «Стоп»; неподобранное видно честно. Двойной клик по неподобранному
подбирает и играет сразу. Локальные mp3 и радио-стримы из M3U/PLS играются
напрямую (source=local/stream). Экспорт обратно в M3U/TXT/JSON (ПКМ по
плейлисту); JSON-экспорт переносится между машинами с подобранными треками.
Хранение playlists.json (+бэкап) в APP_DIR, атомарная запись, дедуп по имени.
ИСПРАВЛЕНО ИЗБРАННОЕ: favorites.json/history.json жили рядом с кодом — в
переносимой сборке (PyInstaller) это каталог _internal/временная папка и
избранное терялось при перезапуске/обновлении; теперь пишутся в APP_DIR
(рядом с config.json) с автоматическим переносом старых данных. Битые
записи (без title/duration_str — старые версии JSON) больше не роняют
вкладку (нормализация при загрузке), бэкап создаётся и при первой записи,
дедуп по (id, source) сравнивает ключи как строки (id бывают int и str),
add() сохраняет artist_id и stream_url.
yt_worker: новая команда playlist (flat-извлечение плейлиста без скачивания).

v1.3.27: ренейм проекта — LRed (LowRamed Music Player).
v1.3.24: переносимая сборка Windows (MusicPlayer.exe, PyInstaller через GitHub
Actions) — скачал-распаковал-запустил: Python и pip не нужны; config/лог/кэш
живут рядом с exe, yt-dlp-воркер работает внутри того же exe (флаг --yt-worker),
ffmpeg — встроенный из imageio-ffmpeg.
v1.3.22: починен поиск YouTube (воркер запускается с PYTHONIOENCODING=utf-8 — на
русской Windows кириллический запрос декодировался в cp1251-абракадабру и YouTube
честно отвечал «0 треков»; + фолбэк поиска через страницу YouTube Music + разовое
предупреждение об устаревшем yt-dlp + кнопка «Обновить yt-dlp» в ⚙; печать
результатов воркера всегда ASCII — никогда больше 'charmap' codec can't encode);
профиль артиста: ПКМ/двойной клик по колонке «Артист» открывает окно с треками
автора (YouTube-канал / SC / Audius / HearThis / Deezer top / iTunes songs),
двойной клик в окне запускает трек и делает его очередью; лента рекомендаций
умнее: семенами стали и недавние прослушивания (history.json, кап 100), а всё
избранное и услышанное исключается из ленты — без повторов и случайностей.
v1.3.21: лента рекомендаций песен — вкладка «✨ Рекомендации»: персональные
пункты по избранным трекам (SC related / Audius / HearThis «похожее») +
глобальные тренды и андиграунд Audius (без ключей), столбец «Почему» с причиной
попадания в ленту, жанр/период переживают перезапуск; сборка в фоне,
дедуп и TTL-кэш в recommendations.py — перевкладка не жжёт сеть.
v1.3.20: источники ремиксов (HearThis.at — «SoundCloud для ремиксов», ccMixter —
сайт целиком про ремиксы на CC), мастер первого запуска в стиле установщика
Windows (тема -> язык -> остальное, только на самом первом старте) и переделка
кэша: единый CacheManager (audio+covers+lyrics, лимит из config, LRU, защита
играющего трека, EQ-варианты удаляются вместе с оригиналом), аудио-кэш по
умолчанию переживает перезапуск, кэш результатов поиска с TTL, раздел «Кэш» в ⚙.
Метаданные: карточка трека (обложка, альбом, год, жанры, био) + окно «О треке»
для любого трека из поиска/избранного (ПКМ).
Текст песни как в Spotify (🎤 / Ctrl+L): синхронизированные строки LRCLIB/.lrc,
подсветка по ходу песни, клик по строке = перемотка.
Low-end: yt-dlp живёт в отдельном процессе, ОЗУ-кэши с лимитами, низкий
приоритет процесса — 2-4 GB ОЗУ хватает и плееру, и игре одновременно.
"""
import os
import sys
import re
import json
import queue
import time
import webbrowser
import random
import urllib.request
import threading
import subprocess   # кнопка «Обновить yt-dlp» в ⚙ (v1.3.22)
import gc  # размет мусора после тяжёлых пайплайнов (PIL/Tk циклы) — только после крупных событий
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import (log_info, log_error, load_config, save_config, get_cache_size_mb,
                   sync_cache_limit_from_config, get_cache_manager,
                   get_cache_path, download_image_urllib, safe_id, APP_DIR)
from soundcloud_api import SoundCloudAPI
from bandcamp_api import BandcampAPI
from youtube_api import YouTubeAPI, normalize_chapters
from deezer_api import DeezerAPI
from itunes_api import iTunesAPI
from audius_api import AudiusAPI
from hearthis_api import HearThisAPI
from ccmixter_api import CcMixterAPI
from audio_player import AudioPlayer, CANCELLED
from metadata_api import MetadataFetcher
from favorites_manager import FavoritesManager
from history import HistoryManager
from playlist_manager import PlaylistManager
from playlist_import import (from_url as pl_from_url, from_file as pl_from_file,
                             from_text as pl_from_text, match_entry as pl_match_entry)
from artist_profile import ArtistProfiles, REASON_NO_ID
from recommendations import RecommendationsFeed, MAX_SEEDS, FEED_GENRES
from lyrics import LyricsFetcher, LyricsPanel
from icons import (load_font, build_icons, ui_family, ui_font, set_user_font,
                   apply_ui_font, apply_font_choice, set_font_mode,
                   list_ui_families, vector_photo)
# COLORS — ЖИВОЙ словарь текущей темы, единственный экземпляр лежит в themes.py
# (импорт объекта, а не копия: apply_theme() мутирует его, и все видят новую палитру).
from themes import (THEMES, THEME_ORDER, apply_theme, is_valid_theme, next_theme,
                    BRAND_COLORS, COLORS, CUSTOM_KEY, CUSTOM_PALETTE,
                    set_custom_palette, clear_custom_palette, validate_theme,
                    CUSTOM_PLACEHOLDER, derive_simple_palette)
import wallpaper as WP

# Группы редактируемых цветов «Своей темы» (⚙ → «Настроить свою тему и фон...»):
# сервисные бейджи (accent_bc/yt/dz/it/au/hh/cc) пользователь не трогает —
# они приходят от базовой темы, где уже приспособлены для текста.
CUSTOM_GROUPS = (
    ("cust_group_bg", ("bg", "bg_secondary", "bg_tertiary", "zebra")),
    ("cust_group_text", ("fg", "fg_secondary")),
    ("cust_group_accent", ("accent", "accent_fg", "accent_hover", "progress_fill")),
    ("cust_group_panels", ("border", "hover", "selection", "selection_fg",
                           "btn_bg", "btn_hover", "btn_active", "progress_bg")),
)
# Палитра-заглушка карточки/чипа «Своя» — в themes.py (v1.4.14): wizard.py
# не может импортировать main (цикл), а карточка «Своя» нужна и в мастере.

# Консоль Windows (cp1251/cp866) не умеет печатать é и прочие не-ASCII символы:
# любой print с названием трека падал с UnicodeEncodeError ('charmap' codec
# can't encode). errors="replace" — нечитаемые символы превращаются в «?»,
# вместо того чтобы ронять поток вывода (v1.3.22).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:
        pass

VERSION = "1.4.19"

# Список источников (v1.3.20): (display_name, source_key, badge_короткий).
# Один реестр вместо повторяющихся кортежей — новый источник дописывается
# в одном месте, всё остальное (комбобокс, бейджи, ярлыки списков) берётся отсюда.
SOURCES = (
    ("SoundCloud", "soundcloud", "SC"),
    ("Bandcamp", "bandcamp", "BC"),
    # v1.4.8: источник — YouTube Music (поиск через music.youtube.com):
    # песни вместо случайных видео, настоящий канал артиста в каждой строке.
    # Ключ "youtube" не меняем — config/избранное/кэш/плейлисты совместимы.
    ("YouTube Music", "youtube", "YTM"),
    ("Audius", "audius", "AU"),
    ("HearThis", "hearthis", "HT"),   # ремиксы/бутлеги — «SoundCloud для ремиксов»
    ("ccMixter", "ccmixter", "CC"),    # целиком про ремиксы, Creative Commons
    # v1.4.6: Deezer и iTunes — в самый низ. Это единственные источники,
    # отдающие 30-секундные ПРЕВЬЮ вместо полного трека — вверху списка они
    # читались как «основные», а ловили пользователя на обрезку.
    ("Deezer", "deezer", "DZ"),
    ("iTunes", "itunes", "iT"),
)
SOURCE_KEYS = tuple(k for _, k, _ in SOURCES)
SOURCE_LABELS = {k: lbl for _, k, lbl in SOURCES}
SOURCE_DISPLAY = {k: disp for disp, k, _ in SOURCES}   # key -> полное имя (v1.3.22)
# «local» и «stream» — локальные файлы и интернет-стримы из импортированных
# M3U/XSPF/PLS (v1.3.28): играются напрямую (play_file / play_url), в поиске
# не участвуют и в комбобокс не входят.
SOURCE_KEYS = SOURCE_KEYS + ("local", "stream")
SOURCE_LABELS["local"] = "📁"
SOURCE_LABELS["stream"] = "🌐"

# Лента рекомендаций (v1.3.22): сколько пунктов показываем; семена — из
# избранного И недавней истории прослушиваний (реальный капа — MAX_SEEDS
# в recommendations.py, сборка — в _feed_seeds_and_exclude).
FEED_LIMIT = 32

# Жанры ленты (v1.4.11): реестр живёт в recommendations.FEED_GENRES и знает
# для каждого жанра свои маршруты (Audius-тренды / категория HearThis /
# поиск по ключевому слову — все значения проверены живыми запросами).
# Здесь — только подписи для комбобокса: ru-локализованные / en-как-значение.
# Порядок и группировка: электроника -> ниша (hardtekk/breakcore/...) ->
# бас/брейки -> чилл -> хип-хоп -> рок -> прочее.

# TTL-кэш результатов поиска (v1.3.20): повторный поиск того же запроса
# мгновенный и без похода в сеть (rate-лимиты HearThis/центров не жгутся).
SEARCH_TTL_SEC = 300
SEARCH_CACHE_MAX = 32

# v1.4.0: «Радио по треку» — размер очереди радио и минимум живых треков,
# ниже которого дополняем поиском по артисту
RADIO_SIZE = 25
RADIO_MIN_FILL = 8

# Максимум fallback-попыток по умолчанию (защита от бесконечного переключения).
# Настраивается в шестерёнке (⚙) и хранится в config.json -> queue.fallback_limit
MAX_FALLBACK_DEPTH = 6

# Активный набор иконок (emoji | plain). Обновляется через build_icons() из настроек.
FA = build_icons("emoji")

# Размеры обложек: карточка метаданных (внизу окна) и окно «О треке» (ПКМ по треку)
COVER_SIZE = 110
INFO_COVER_SIZE = 160

def src_badges():
    """Бейдж источника в карточке метаданных: имя -> (текст, фон, цвет текста).
    Цвета берутся из ТЕКУЩЕЙ палитры при каждом вызове — в v1.3.14 кортежи
    фиксировались при импорте и после смены темы бейдж оставался старого цвета."""
    return {
        "soundcloud": ("SoundCloud", COLORS["accent"], "#ffffff"),
        "bandcamp": ("Bandcamp", COLORS["accent_bc"], "#ffffff"),
        "youtube": ("YouTube Music", COLORS["accent_yt"], "#ffffff"),
        "deezer": ("Deezer", COLORS["accent_dz"], "#1a1a1a"),
        "itunes": ("iTunes", COLORS["accent_it"], "#ffffff"),
        "audius": ("Audius", COLORS["accent_au"], "#ffffff"),
        "hearthis": ("HearThis", COLORS["accent_hh"], "#ffffff"),
        "ccmixter": ("ccMixter", COLORS["accent_cc"], "#0d1f14"),
    }


# ============================================================
# УДОБНЫЕ ФУНКЦИИ (v1.3.29) — чистые помощники без Tk.
# Живут на уровне модуля, чтобы scripts/test_qol.py проверял их
# без запуска GUI: формат копирования, выбор в перемешивании,
# обратный отсчёт таймера сна, «перехватывать ли клавишу».
# ============================================================

# Классы Tk/ttk-виджетов, которым Space/Delete/стрелки нужны для своей работы
# (ввод текста, выбор значения). Глухой перехват ломал бы набор запроса в поиске
# и значения в комбобоксах/спинбоксах эквалайзера.
TEXT_INPUT_CLASSES = ("Entry", "Text", "Combobox", "Spinbox", "TCombobox", "TSpinbox")
# Кнопки тоже не перехватываем: у Tk-кнопки Space = нажатие (двойной запуск
# команды иначе). Treeview/Label/Scale — перехватываем, там клавиши свободны.
BUTTON_CLASSES = ("Button", "TButton")


def is_text_input(widget):
    """True, если фокус в поле ввода или на кнопке — Space/Delete/стрелки
    не должны обрабатываться плеером. Нет виджета/он уже разрушен — True
    (безопаснее не перехватывать)."""
    if widget is None:
        return True
    try:
        cls = widget.winfo_class()
    except Exception:
        return True
    return cls in TEXT_INPUT_CLASSES or cls in BUTTON_CLASSES


def is_typing(widget):
    """True, ТОЛЬКО если фокус в поле ввода текста (v1.3.30). В отличие от
    is_text_input: None (фокус на окне, а не виджете) и кнопки — не считаются
    вводом. Хоткеи Ctrl+T / Ctrl+L / Ctrl+1..4 / F5 не должны глушиться, когда
    пользователь просто ходит по кнопкам/окну — глушились лишь в наборе текста,
    чтобы Ctrl+T в Entry не менял тему и не переставлял символы одновременно."""
    if widget is None:
        return False
    try:
        cls = widget.winfo_class()
    except Exception:
        return False
    return cls in TEXT_INPUT_CLASSES


def track_share_text(track):
    """Строка «Артист — Трек [ссылка]» для копирования в буфер обмена.
    Части, которых нет, не выводятся (без лишних «— » и «[]»); не-словарь
    и пустота — пустая строка (копировать нечего). Ссылка — любая из
    известных ключей: url / permalink_url / origin_url (пункты плейлистов
    из импорта несут ссылку сервиса именно в origin_url)."""
    if not isinstance(track, dict):
        return ""
    artist = str(track.get("artist", "") or "").strip()
    title = str(track.get("title", "") or "").strip()
    name = f"{artist} — {title}" if artist and title else (title or artist)
    url = (str(track.get("url", "") or "").strip()
           or str(track.get("permalink_url", "") or "").strip()
           or str(track.get("origin_url", "") or "").strip())
    if not name:
        return url
    return f"{name} [{url}]" if url else name


def pick_shuffle(total, current_idx, played):
    """Случайный индекс очереди в режиме 🔀: из ещё не сыгранных, текущий
    исключён. Все треки уже сыграны (или очередь пуста) -> None — вызывающий
    код решает: новый проход по кругу или стоп. Полный обход без повторов —
    «случайность» в плеерах, которая повторяет трек два раза подряд, бесит."""
    if total <= 0:
        return None
    played = played or set()
    candidates = [i for i in range(total) if i != current_idx and i not in played]
    if not candidates:
        return None
    return random.choice(candidates)


def fmt_countdown(seconds):
    """Остаток таймера сна как «М:СС» для подписи у кнопки (2:05, 0:59);
    отрицательное значение (после тика на границе) = 0:00."""
    s = max(0, int(seconds))
    return f"{s // 60}:{s % 60:02d}"


# Варианты таймера сна (минуты) — и для диалога, и для проверки в тесте.
SLEEP_CHOICES = (15, 30, 45, 60, 90)

I18N = {
    "ru": {
        "search_tab": "\U0001F50D Поиск", "fav_tab": "\u2665 Избранное",
        "rec_tab": "\u2728 Рекомендации", "rec_refresh": "Обновить ленту",
        "rec_genre": "Жанр:", "rec_genre_all": "Все жанры", "rec_time": "Период:",
        "rec_time_week": "Неделя", "rec_time_month": "Месяц", "rec_time_all": "Всё время",
        "rec_col_reason": "ПОЧЕМУ В ЛЕНТЕ",
        "rec_loading": "Собираем ленту...",
        "rec_empty": "Лента пуста — нажмите \u21bb и попробуйте ещё раз",
        "rec_empty_net": "Лента пуста: источники трендов недоступны (проверьте сеть)",
        "rec_count": "В ленте: {}",
        "rec_ok": "Лента обновлена: {}",
        "rec_reason_trend": "Тренд Audius", "rec_reason_underground": "Андиграунд Audius",
        "rec_reason_chart": "Чарт Deezer",
        "rec_reason_htcat": "Популярно на HearThis",
        "rec_reason_genre": "Жанр: {}",
        "rec_reason_similar": "Похоже на: {}",
        "tooltip_rec_refresh": "Обновить ленту рекомендаций",
        "search_placeholder": "Поиск...", "limit": "Лимит:", "meta": "Мета:",
        "meta_auto": "Авто", "meta_off": "Выкл",
        "col_num": "#", "col_artist": "ИСПОЛНИТЕЛЬ", "col_title": "ТРЕК",
        "col_dur": "⏱", "col_src": "📡", "col_fav": "♥",
        "nothing_playing": "Ничего не воспроизводится", "dash": "—",
        "ready": "Готов", "stopped": "Остановлено", "paused": "Пауза",
        "seek_fwd": "+10 сек", "seek_bwd": "-10 сек",
        "fav_play_all": "Воспроизвести всё", "fav_del_sel": "Удалить выбранное",
        "fav_clear": "Очистить список", "fav_count": "Всего: {}",
        "fav_empty": "Избранное пусто", "fav_added": "Добавлено: {}",
        "fav_removed": "Удалено: {}", "fav_already": "Уже в избранном: {}",
        "fav_cleared": "Избранное очищено",
        "confirm_clear": "Очистить весь список избранного?",
        "confirm_title": "Подтверждение",
        "searching": "Поиск {}: {} (limit={})...",
        "searching_auto": "Поиск по ВСЕМ источникам: {} (limit={})...",
        "src_auto_label": "Авто (все)",
        "auto_search_note": "Авто: {} из {} источников",
        "set_import_header": "Импорт из старой версии",
        "set_import_btn": "📂 Импорт любимых и плейлистов...",
        "set_import_hint": "Выбери папку старой установки LRed (или распакованной portable-версии): любимые и плейлисты вольются в текущую библиотеку, дубликаты пропустятся",
        "import_pick_dir": "Папка старой версии LRed",
        "import_done": "Импорт: ❤ +{} (дублей {}), плейлисты +{} (пунктов +{}, дублей {})",
        "import_nothing": "В выбранной папке данных LRed не найдено (favorites.json / playlists.json)",
        "import_bad_dir": "Не удалось прочитать выбранную папку",
        "results": "{}: {} треков | ♥:{} | Кэш: {} MB",
        "error_search": "Ошибка поиска {}",
        "error_source": "Неизвестный источник: {}",
        "error_play": "Не удалось воспроизвести трек.\nФайл битый или заблокирован.",
        "error_download": "[{}] Ошибка: не удалось скачать",
        # v1.4.8: бот-стена YouTube на всех клиентах — честная подсказка вместо безликой ошибки
        "yt_bot_wall": "[YOUTUBE] YouTube требует вход: включи cookies в ⚙ → YouTube — или трек возьмётся с другого источника",
        "error_link": "[{}] Ошибка: ссылка недоступна",
        "error_playback": "[{}] Ошибка воспроизведения",
        "age_restricted": "Трек 18+ — пропущен (можно разрешить в ⚙ настройках).",
        "age_title": "18+", "age_msg": "Этот трек требует авторизации 18+ на YouTube.",
        "yt18_fail": "18+ не обошли — добавьте cookies в ⚙ или выберите другой трек.",
        "queue_searching": "Подбираем рекомендацию...",
        "downloading": "[{}] Скачано: {:.1f} MB...",
        "downloading_of": "[{}] Скачано: {:.1f} / {:.1f} MB...",
        "genre": "Жанр: {}", "album": "Альбом: {}", "year": "Год: {}",
        "status_ok": "OK", "status_no": "НЕТ",
        "lang_ru": "Русский", "lang_en": "English",
        "tray_show": "Показать", "tray_exit": "Выход",
        "context_add": "Добавить в избранное",
        "context_remove": "Удалить из избранного",
        "context_play": "Воспроизвести",
        "context_artist": "Профиль артиста",
        "artist_win_title": "Артист: {}",
        "artist_loading": "Загружаем треки артиста...",
        "artist_tracks_count": "{} треков",
        "artist_empty": "У артиста нет треков (или источник не отдал список)",
        "artist_unsupported": "Источник {} не поддерживает профили артистов",
        "artist_no_id": "Для этого трека нет id артиста — откройте профиль из выдачи поиска",
        "artist_error": "Ошибка загрузки профиля артиста",
        "artist_fallback": "Источник трека недоступен — треки собраны по имени артиста с других источников",
        "artist_hint": "Подсказка: двойной клик по колонке «Артист» открывает профиль",
        # v1.4.18: панель управления окна профиля
        "artist_play_all": "▶ Играть всё",
        "artist_shuffle": "🔀 В перемешку",
        "artist_filter": "Фильтр:",
        "set_ytdlp_ver": "Версия yt-dlp: {}",
        "set_ytdlp_update": "Обновить yt-dlp (pip)",
        "set_ytdlp_runtime": "Скачать свежий yt-dlp (runtime)",
        "set_ytdlp_updating": "Обновляем yt-dlp...",
        "set_ytdlp_done": "yt-dlp обновлён до {}",
        "set_ytdlp_current": "yt-dlp уже свежий ({})",
        "set_ytdlp_fail": "Не удалось обновить yt-dlp ({}), сделайте это вручную: pip install -U yt-dlp",
        "set_ytdlp_old": " (устарел — поиск YouTube может не работать, обновите)",
        "set_ytdlp_runtime_ver": "\nRuntime yt-dlp: {} (свежий, воркер использует его)",
        "set_ytdlp_autoheal": "Автообновлять yt-dlp при поломке скачивания (YouTube меняет внутренности — плеер сам скачает свежий)",
        "yt_outdated": "[YOUTUBE] yt-dlp устарел: обнови в ⚙ («Скачать свежий yt-dlp») или подожди — плеер попробует сам; трек возьмётся с другого источника",
        "set_js_ok": "\nJS-рантайм для YouTube: {} — обход проверок работает",
        "set_js_missing": "\nJS-рантайм не найден — часть YouTube-треков может не качаться",
        "tooltip_play_all": "Воспроизвести всё избранное",
        "tooltip_del": "Удалить выбранный трек",
        "tooltip_clear": "Очистить избранное",
        "fallback_next": "⤼ Следующий трек: {}",
        "auto_source_swap": "⟳ {} не отдал трек — тот же трек с {}",
        "auto_source_none": "⟳ Той же песни на других источниках нет",
        "fallback_rec": "⤼ Рекомендация: {}",
        "fallback_wrap": "⤼ Избранное с начала: {}",
        "fallback_limit": "[FALLBACK] Лимит попыток исчерпан",
        "queue_end_rec": "⤼ Очередь закончилась — рекомендация: {}",
        "loop_start": "⟲ Список по кругу — с начала",
        "repeat_one": "🔁 Повтор текущего трека",
        "tooltip_repeat_off": "🔁 Повтор: выкл (клик — повторы/цикл/радио)",
        "tooltip_repeat_one": "🔁 Повтор одного трека (клик — список по кругу)",
        "tooltip_repeat_all": "🔁 Список по кругу (клик — радио)",
        "tooltip_repeat_radio": "📡 Радио: по концу очереди плеер играет похожие треки (клик — выкл)",
        "repeat_mode_off": "Повтор выключен",
        "repeat_mode_one": "🔁 Повтор трека",
        "repeat_mode_all": "🔁 Список по кругу",
        "repeat_mode_radio": "📡 Радио: очередь продолжится похожими треками",
        "repeat_again": "🔁 Повтор: {}",
        "repeat_on": "🔁 Повтор трека включён",
        "repeat_off": "Повтор трека выключен",
        "no_results": "Ничего не найдено: {}",
        # v1.4.19: режим «Обложки» в поиске + пустое состояние
        "view_grid": "Обложки",
        "view_list": "Список",
        "tooltip_view_grid": "Поиск: вид обложками или списком",
        "search_empty_hint": "Введите запрос и нажмите Enter — треки появятся здесь",
        "settings_title": "Настройки",
        "settings_queue": "Очередь и воспроизведение",
        "set_loop": "Зацикливать список по кругу",
        "set_rec": "Продолжать рекомендациями после конца списка",
        "set_fb": "Автопереход на следующий трек при ошибке (fallback)",
        "set_auto_source": "Авто-источник: если трек не качается, взять его же с другого (SoundCloud → Audius → HearThis → YouTube)",
        # v1.4.6 gapless
        "set_gapless": "Gapless — следующий трек без паузы (линейная очередь и цикл; со Speed/Pitch/EQ и в перемешивании — обычный переход)",
        "gapless_switched": "• gapless",
        # v1.4.6 превью 30с
        "dur_preview": "{} •30с",
        "auto_source_on": "Авто-источник: вкл",
        "auto_source_off": "Авто-источник: выкл",
        "preview_status": " {} • 30-сек. ПРЕВЬЮ — полная версия на других источниках",
        "preview_dialog": "Deezer и iTunes отдают только 30-секундные превью — это ограничение сервисов, не плеера. Полный трек ищется на SoundCloud/Bandcamp/YouTube/Audius/HearThis/ccMixter.\n\nОкно показывается один раз за сессию; строки с превью помечены «•30с» в списке.",
        "preview_title": "30-секундное превью",
        # v1.4.6 кнопка скачивания
        "tooltip_download": "Скачивание: сохранить трек на диск (с тегами и обложкой), авто-источник, папка кэша",
        "dl_download": "Скачать играющий трек на диск…",
        "dl_no_track": "Нет играющего или выбранного трека",
        "dl_auto_source": "Авто-источник (докачать с другого источника)",
        "dl_open_cache": "Открыть папку кэша",
        "dl_cache_size": "Кэш аудио: {} MB",
        "dl_downloaded": "Скачано: {}",
        # v1.4.6 Last.fm
        "lfm_header": "Last.fm скробблинг",
        "lfm_status_on": "Подключено: {}",
        "lfm_status_off": "Не подключено",
        "lfm_status_nokeys": "Нужны API-ключи (config.json → lastfm: api_key, api_secret) — см. README",
        "lfm_connect": "Подключить Last.fm…",
        "lfm_check": "Я одобрил — проверить",
        "lfm_disconnect": "Отключить",
        "lfm_enabled": "Скробблинг включён",
        "lfm_opening": "Last.fm: одобри доступ в браузере, затем «Я одобрил — проверить»",
        "lfm_ok": "Last.fm: скробблинг включён для {}",
        "lfm_fail": "Last.fm: не удалось — {}",
        "lfm_off": "Last.fm: отключено",
        "set_fb_limit": "Лимит fallback-попыток подряд:",
        "set_ui": "Интерфейс",
        "set_icons": "Эмодзи-иконки (выкл. — простые символы)",
        "set_save": "Сохранить",
        "set_cancel": "Отмена",
        "tooltip_settings": "Настройки плеера",
        "set_yt_header": "YouTube и 18+",
        "set_yt18": "Разрешить треки 18+ (обход возрастного ограничения)",
        "set_yt_cookies": "Cookies (chrome/firefox/edge или путь к cookies.txt):",
        "set_yt_alt": "Скачивание YouTube через альтернативу (test):",
        "set_yt_alt_off": "Выключено (yt-dlp)",
        "set_yt_alt_hint": "Cobalt / Invidious / Piped — открытые API альтернатив youtube-dl: прямая аудио-ссылка одним запросом, без yt-dlp. Если бэкенд не ответит — плеер сам вернётся на yt-dlp.",
        "set_yt_alt_instance": "URL инстанса (пусто = официальный api.cobalt.tools):",
        "set_yt_alt_key": "Ключ API (официальному Cobalt обязателен):",
        "set_sc_header": "SoundCloud",
        "set_sc_cid": "client_id (если SoundCloud недоступен — вставьте свой, см. README):",
        "set_sc_cid_hint": "Оставьте пустым, чтобы использовать авто-поиск.",
        "info": "О треке",
        "info_title": "О треке",
        "info_loading": "Загружаем метаданные...",
        "info_no_meta": "Метаданные не найдены",
        "info_about": "Об исполнителе",
        "info_duration": "Длительность: {}",
        "info_close": "Закрыть",
        "theme_dark": "Тёмная", "theme_black": "Чёрная (OLED)", "theme_light": "Светлая",
        "theme_latte": "Латте", "theme_ocean": "Океан", "theme_sunset": "Синтвейв",
        "theme_forest": "Лес", "theme_gta6": "GTA VI", "theme_cyber": "Киберпанк",
        "theme_garland": "Гирлянда", "theme_candycane": "Палочка-конфета",
        "theme_snow": "Снежная", "theme_mandarin": "Мандариновая",
        "theme_nynight": "Новогодняя ночь",
        "theme_custom": "Своя",
        "theme_changed": "Тема: {}",
        "theme_picker_title": "Выбор темы",
        "theme_hint": "Клик — предпросмотр • Двойной клик — применить • Ctrl+T — следующая",
        "tooltip_theme": "Выбрать тему (Ctrl+T — следующая)",
        "cust_open_editor": "Настроить свою тему и фон...",
        "cust_title": "Своя тема и фон",
        "cust_base": "База:",
        "cust_take_base": "Взять за основу",
        # v1.4.18: простой режим — три цвета вместо 24 свотчей
        "cust_quick": "Быстро: три цвета",
        "cust_quick_hint": "Выберите фон, текст и акцент — остальные тона подстроятся сами",
        "cust_q_bg": "Фон",
        "cust_q_fg": "Текст",
        "cust_q_accent": "Акцент",
        "cust_advanced": "Показать все 24 цвета",
        "cust_group_bg": "Фоны",
        "cust_group_text": "Текст",
        "cust_group_accent": "Акцент",
        "cust_group_panels": "Панели и границы",
        "cust_contrast_ok": "Контраст: всё читабельно",
        "cust_contrast_warn": "Контраст: {}",
        "cust_wallpaper": "Фоновая картинка",
        "cust_wp_none": "не выбрана",
        "cust_wp_choose": "Файл...",
        "cust_wp_clear": "Убрать",
        "cust_wp_mode": "Режим:",
        "wp_cover": "Заполнить",
        "wp_tile": "Замостить",
        "wp_center": "По центру",
        "cust_wp_dim": "Затемнение:",
        "cust_wp_tint": "Просвечивание панелей:",
        "wp_open_err": "Не удалось открыть картинку",
        "wp_bad_theme_cfg": "Собранная тема повреждена — включена Тёмная",
        # v1.4.15: обложка-фон, восстановление очереди, память позиций
        "wp_auto": "Фон из обложки трека",
        "wp_auto_active": "Обложка текущего трека",
        "wp_auto_hint": "Обои автоматически меняются под обложку играющего трека (режим/затемнение выше — те же)",
        "set_qrestore": "Восстанавливать очередь при запуске (вместе с последним треком)",
        "set_posmem": "Помнить позицию треков (подкасты: продолжить с 37:12)",
        "pos_resume": "Продолжаю с {}",
        "cust_saved": "Своя тема сохранена",
        "set_theme": "Тема интерфейса:",
        # v1.3.32: вид интерфейса — три настоящие раскладки
        "tooltip_layout": "Вид интерфейса: Default / Spotify / Nuclear",
        "iface_default": "Default",
        "iface_spotify": "Spotify",
        "iface_nuclear": "Nuclear",
        "status_layout": "Интерфейс: {}",
        "set_layout": "Вид интерфейса:",
        # v1.4.12: выбор шрифта интерфейса (живой предпросмотр)
        "set_font": "Шрифт интерфейса:",
        "set_font_default": "Default (как раньше)",
        "set_font_auto": "Авто (как в системе)",
        "set_font_hint": "Применяется сразу, без перезапуска. «Default» — как было до v1.4.12 (Segoe UI). «Авто» — подбор с кириллицей (Segoe UI → Noto Sans → DejaVu Sans).",
        "set_font_fail": "Шрифт не найден в системе",
        "status_font": "Шрифт: {}",
        "nav_home": "Главная",
        "nav_search": "Поиск",
        "nav_library": "Медиатека",
        "nav_playlists": "Плейлисты",
        "queue_title": "Очередь",
        "queue_empty": "Пусто — включите трек",
        "tooltip_lyrics": "Текст песни (Ctrl+L)",
        "lyrics_title": "Текст песни",
        "lyrics_shift_hint": "Синхронизация текста (±0.5 с)",
        "lyrics_loading": "Ищем текст...",
        "lyrics_state_synced": "Синхронизировано",
        "lyrics_state_plain": "Без таймингов",
        "lyrics_state_local": "Локальный .lrc • синхронизировано",
        "lyrics_state_local_plain": "Локальный файл • без таймингов",
        "lyrics_state_instrumental": "Инструментал — слов нет",
        "lyrics_state_none": "Текст не найден — положите .lrc рядом с файлом трека",
        "lyrics_state_error": "Сеть недоступна — текст не загрузился",
        "lyrics_no_track": "Включите трек — текст ищется по нему",
        "lyrics_follow": "↓ к текущей строке",
        "eq_off": "Выкл", "eq_bass": "Басы", "eq_vocal": "Вокал",
        "eq_rock": "Рок", "eq_electronic": "Электро", "eq_vshape": "V-форма",
        "eq_custom": "Свои",
        "eq_processing": "Эквалайзер: обработка...",
        "eq_applied": "Эквалайзер применён",
        "eq_error": "Ошибка эквалайзера",
        # ===== СКОРОСТЬ/ТОН (v1.4.0): Nightcore / Slowed+Reverb =====
        "speed_title": "Скорость и тон",
        "speed_tempo": "Скорость",
        "speed_pitch": "Тон (полутона)",
        "speed_echo": "Эхо (slowed + reverb)",
        "speed_preset_nc": "Найткор",
        "speed_preset_slowed": "Slowed + Reverb",
        "speed_preset_off": "Сбросить",
        "speed_apply": "Применить",
        "speed_processing": "Скорость: обработка...",
        "speed_applied": "Скорость применена",
        "speed_error": "Ошибка скорости",
        "tooltip_speed": "Скорость и тон — Nightcore / Slowed+Reverb",
        "speed_active": "Скорость {} / тон {}",  # подпись активных значений
        # ===== ОКНО «ЗВУК» (v1.4.2): EQ + скорость/тон в одном месте =====
        "sound_title": "Эквалайзер и скорость",
        "eq_section": "Эквалайзер",
        "eq_mid_row": "Середина",
        "eq_treble_row": "Верха",
        "eq_freq_lbl": "Частота",
        "eq_width_lbl": "Ширина",
        "tooltip_sound": "Эквалайзер и скорость/тон — Nightcore / Slowed+Reverb",
        # ===== РАДИО ПО ТРЕКУ (v1.4.0) =====
        "radio_by_track": "Радио по треку",
        "radio_searching": "Радио: ищем похожие...",
        "radio_filled": "Радио: {} треков в очереди",
        "radio_empty": "Радио: похожих не нашлось",
        # ===== ПРЕДЗАГРУЗКА (v1.4.0) =====
        # ===== ГЛАВЫ (v1.4.0) =====
        "chapters_fetched": "Главы: {}",
        # ===== ЭКСПОРТ (v1.4.0) =====
        "export_save": "Сохранить на диск…",
        "export_mp3": "MP3 (обложка и теги)",
        "export_ogg": "OGG (теги)",
        "export_preparing": "Экспорт: подготовка...",
        "export_downloading": "Экспорт: трек не в кэше — качаем...",
        "export_done": "Сохранено: {}",
        "export_fail": "Экспорт не удался: {}",
        "export_default_name": "{} - {}",  # артист - название
        "set_cache_header": "Кэш",
        "set_cache_info": "Аудио: {} MB  •  Обложки: {} MB  •  Тексты: {} MB",
        "set_cache_limit": "Лимит кэша (МБ):",
        "set_cache_keep": "Хранить аудио-кэш между запусками (быстрый повтор треков)",
        "set_cache_clear": "Очистить кэш",
        "cache_cleared": "Кэш очищен: {} MB",
        "diag_title": "Диагностика сети",
        "diag_btn": "Диагностика сети",
        "diag_hint": ("Любой HTTP-ответ = источник жив (даже 403 — это ответ сервера).\n"
                      "«Недоступен» = сеть/блокировка провайдера или перехват HTTPS "
                      "(антивирус/прокси) — проверьте исключения для LRed."),
        "diag_ok": "жив ({} мс)",
        "diag_alive": "отвечает, но не выдаёт треки (HTTP {})",
        "diag_dead": "НЕДОСТУПЕН ({})",
        "diag_client": "client_id жив",
        "diag_noclient": "client_id не получен",
        "diag_run": "Проверяем…",
        "diag_done": "Диагностика: {} из {} источников живы (подробности в player.log)",
        "cache_confirm": "Очистить весь кэш (аудио, обложки, тексты)?",
        "search_cached": "{}: {} треков (из кэша, свежее {} сек назад)",
        "rec_hearthis": "fallback HearThis",
        # ===== ПЛЕЙЛИСТЫ (v1.3.28): импорт из сервисов/файлов/текста =====
        "pl_tab": "\u2666 Плейлисты",
        "pl_import": "Импорт…", "pl_play": "Играть всё",
        "pl_match": "Подобрать треки", "pl_stop": "Стоп",
        "pl_delete": "Удалить плейлист",
        "pl_count": "Плейлистов: {}",
        "pl_empty": "Плейлистов нет — нажмите «Импорт»",
        "pl_no_sel": "Плейлист не выбран",
        "pl_tracks": "Треков: {} | Подобрано: {}",
        "tooltip_pl_import": "Импорт плейлиста из ссылки/файла/текста",
        "tooltip_pl_play": "Воспроизвести плейлист (подобранные треки)",
        "tooltip_pl_match": "Найти треки в источниках плеера",
        "tooltip_pl_delete": "Удалить выбранный плейлист",
        "pl_dlg_title": "Импорт плейлиста",
        "pl_dlg_url_lbl": "Ссылка на плейлист (YouTube / Spotify / Deezer):",
        "pl_dlg_url_ph": "https://open.spotify.com/playlist/...",
        "pl_dlg_file_lbl": "Или файл плейлиста (M3U / PLS / XSPF / CSV / TXT / JSON):",
        "pl_dlg_file_btn": "Выбрать файл…",
        "pl_dlg_text_lbl": "Или вставьте список «Исполнитель - Трек» (VK / Яндекс / Apple Music):",
        "pl_dlg_text_ph": "Радио فعал - Облака\nSkillet - Monster",
        "pl_dlg_hint": ("По ссылке: YouTube / Spotify (публичные) / Deezer.\n"
                        "Файлы берите экспортом из других плееров и сервисов.\n"
                        "Для остального — скопируйте треки списком и вставьте текстом."),
        "pl_dlg_import": "Импорт",
        "pl_dlg_cancel": "Отмена",
        "pl_importing": "Импорт плейлиста…",
        "pl_import_ok": "Импортировано: «{}» — {} треков",
        "pl_import_fail": "Импорт не удался: {}",
        "pl_import_empty": "Импорт вернул пустой список",
        "pl_del_confirm": "Удалить плейлист «{}»?",
        "pl_match_start": "Подбор треков плейлиста…",
        "pl_match_progress": "Подбор: {}/{} | {}",
        "pl_match_done": "Подбор завершён: {} из {} треков найдено",
        "pl_match_stopped": "Подбор остановлен: {} из {}",
        "pl_play_ok": "Плейлист «{}»: {} треков ({} не подобраны)",
        "pl_no_matched": "В плейлисте нет подобранных треков — сначала «Подобрать треки»",
        "pl_ctx_play": "Воспроизвести",
        "pl_ctx_fav": "Добавить в избранное",
        "pl_ctx_remove": "Убрать из плейлиста",
        "pl_ctx_info": "О треке",
        "pl_ctx_export": "Экспорт…",
        "pl_export_m3u": "Плейлист M3U (*.m3u)",
        "pl_export_txt": "Список TXT (*.txt)",
        "pl_export_json": "Экспорт LRed JSON (*.json)",
        "pl_export_ok": "Экспортировано: {}",
        "pl_export_fail": "Экспорт не удался: {}",
        "pl_status_found": "найден ({})",
        "pl_status_none": "не найден",
        "pl_status_local": "локальный файл",
        "pl_added_fav": "Добавлено в избранное: {}",
        "pl_removed": "Убрано из плейлиста: {}",
        "pl_auto_match": "Подбираем «{}»…",
        "pl_auto_match_fail": "«{}» не найден в источниках",
        "pl_stream": "стрим",
        # v1.3.29: удобные функции
        "tooltip_shuffle": "Перемешивание очереди — случайный порядок без повторов до конца списка",
        "shuffle_on": "🔀 Перемешивание включено",
        "shuffle_off": "Перемешивание выключено",
        "tooltip_sleep": "Таймер сна — остановить воспроизведение через заданное время",
        "sleep_title": "Таймер сна",
        "sleep_hint": "Остановить воспроизведение через:",
        "sleep_off": "Выключить таймер",
        "sleep_min": "{} мин",
        "sleep_set": "⏱ Таймер сна: {} мин",
        "sleep_canceled": "Таймер сна выключен",
        "sleep_fired": "⏱ Таймер сна: воспроизведение остановлено",
        "context_copy": "Копировать: исполнитель — трек",
        "copied": "Скопировано: {}",
        "volume_set": "Громкость: {}%",
        "resume_card": "Продолжить: {}",
        "resume_status": "▶ — продолжить с сохранённого места ({})",
        "set_resume": "Возобновлять последний трек после запуска (▶ — с сохранённой позиции)",
        "hotkeys_hint": "Горячие клавиши: Space — пауза · Ctrl+→/← — трек · Ctrl+↑/↓ — громкость · F5 — обновить",
    },
    "en": {
        "search_tab": "\U0001F50D Search", "fav_tab": "\u2665 Favorites",
        "rec_tab": "\u2728 For You", "rec_refresh": "Refresh feed",
        "rec_genre": "Genre:", "rec_genre_all": "All genres", "rec_time": "Period:",
        "rec_time_week": "Week", "rec_time_month": "Month", "rec_time_all": "All time",
        "rec_col_reason": "WHY IN FEED",
        "rec_loading": "Building the feed...",
        "rec_empty": "Feed is empty — press \u21bb and try again",
        "rec_empty_net": "Feed is empty: trend sources unreachable (check your connection)",
        "rec_count": "{} in feed",
        "rec_ok": "Feed refreshed: {}",
        "rec_reason_trend": "Audius trending", "rec_reason_underground": "Audius underground",
        "rec_reason_chart": "Deezer chart",
        "rec_reason_htcat": "HearThis popular",
        "rec_reason_genre": "Genre: {}",
        "rec_reason_similar": "Similar to: {}",
        "tooltip_rec_refresh": "Refresh recommendations feed",
        "search_placeholder": "Search...", "limit": "Limit:", "meta": "Meta:",
        "meta_auto": "Auto", "meta_off": "Off",
        "col_num": "#", "col_artist": "ARTIST", "col_title": "TRACK",
        "col_dur": "⏱", "col_src": "📡", "col_fav": "♥",
        "nothing_playing": "Nothing playing", "dash": "—",
        "ready": "Ready", "stopped": "Stopped", "paused": "Paused",
        "seek_fwd": "+10 sec", "seek_bwd": "-10 sec",
        "fav_play_all": "Play all", "fav_del_sel": "Remove selected",
        "fav_clear": "Clear list", "fav_count": "Total: {}",
        "fav_empty": "Favorites is empty", "fav_added": "Added: {}",
        "fav_removed": "Removed: {}", "fav_already": "Already in favorites: {}",
        "fav_cleared": "Favorites cleared",
        "confirm_clear": "Clear all favorites?",
        "confirm_title": "Confirm",
        "searching": "Searching {}: {} (limit={})...",
        "searching_auto": "Searching ALL sources: {} (limit={})...",
        "src_auto_label": "Auto (all)",
        "auto_search_note": "Auto: {} from {} sources",
        "set_import_header": "Import from an older version",
        "set_import_btn": "📂 Import favorites & playlists...",
        "set_import_hint": "Pick the folder of your old LRed install (or an extracted portable build): favorites and playlists merge into the current library, duplicates are skipped",
        "import_pick_dir": "Old LRed folder",
        "import_done": "Import: favorites +{} ({} dupes), playlists +{} (entries +{}, dupes {})",
        "import_nothing": "No LRed data found in the selected folder (favorites.json / playlists.json)",
        "import_bad_dir": "Could not read the selected folder",
        "results": "{}: {} tracks | ♥:{} | Cache: {} MB",
        "error_search": "Search error {}",
        "error_source": "Unknown source: {}",
        "error_play": "Failed to play track.\nFile is corrupted or blocked.",
        "error_download": "[{}] Error: download failed",
        # v1.4.8: bot wall on every client — honest hint instead of a bare error
        "yt_bot_wall": "[YOUTUBE] YouTube wants a sign-in: enable cookies in ⚙ → YouTube — or the track will be fetched from another source",
        "error_link": "[{}] Error: link unavailable",
        "error_playback": "[{}] Playback error",
        "age_restricted": "18+ track skipped (can be allowed in ⚙ settings).",
        "age_title": "18+", "age_msg": "This track requires 18+ authorization on YouTube.",
        "yt18_fail": "18+ bypass failed — add cookies in ⚙ settings or pick another track.",
        "queue_searching": "Picking a recommendation...",
        "downloading": "[{}] Downloaded: {:.1f} MB...",
        "downloading_of": "[{}] Downloaded: {:.1f} / {:.1f} MB...",
        "genre": "Genre: {}", "album": "Album: {}", "year": "Year: {}",
        "status_ok": "OK", "status_no": "NO",
        "lang_ru": "Russian", "lang_en": "English",
        "tray_show": "Show", "tray_exit": "Exit",
        "context_add": "Add to favorites",
        "context_remove": "Remove from favorites",
        "context_play": "Play",
        "context_artist": "Artist profile",
        "artist_win_title": "Artist: {}",
        "artist_loading": "Loading artist tracks...",
        "artist_tracks_count": "{} tracks",
        "artist_empty": "The artist has no tracks (or the source returned nothing)",
        "artist_unsupported": "Source {} does not support artist profiles",
        "artist_no_id": "No artist id for this track — open the profile from search results",
        "artist_error": "Error loading artist profile",
        "artist_fallback": "Track source unreachable — tracks matched by artist name from other sources",
        "artist_hint": "Tip: double-click the Artist column to open the profile",
        # v1.4.18: artist window control panel
        "artist_play_all": "▶ Play all",
        "artist_shuffle": "🔀 Shuffle",
        "artist_filter": "Filter:",
        "set_ytdlp_ver": "yt-dlp version: {}",
        "set_ytdlp_update": "Update yt-dlp (pip)",
        "set_ytdlp_runtime": "Download fresh yt-dlp (runtime)",
        "set_ytdlp_updating": "Updating yt-dlp...",
        "set_ytdlp_done": "yt-dlp updated to {}",
        "set_ytdlp_current": "yt-dlp is up to date ({})",
        "set_ytdlp_fail": "Failed to update yt-dlp ({}); do it manually: pip install -U yt-dlp",
        "set_ytdlp_old": " (outdated — YouTube search may fail, please update)",
        "set_ytdlp_runtime_ver": "\nRuntime yt-dlp: {} (fresh, used by the worker)",
        "set_ytdlp_autoheal": "Auto-update yt-dlp when downloading breaks (YouTube changes internals — the player fetches a fresh one itself)",
        "yt_outdated": "[YOUTUBE] yt-dlp is outdated: update in ⚙ (“Download fresh yt-dlp”) or wait — the player will try itself; the track will be fetched from another source",
        "set_js_ok": "\nJS runtime for YouTube: {} — checks are solved locally",
        "set_js_missing": "\nNo JS runtime — some YouTube tracks may fail to download",
        "tooltip_play_all": "Play all favorites",
        "tooltip_del": "Remove selected track",
        "tooltip_clear": "Clear favorites",
        "fallback_next": "⤼ Next track: {}",
        "auto_source_swap": "⟳ {} failed — same track from {}",
        "auto_source_none": "⟳ Same track not found on other sources",
        "fallback_rec": "⤼ Recommended: {}",
        "fallback_wrap": "⤼ Favorites from start: {}",
        "fallback_limit": "[FALLBACK] Attempt limit reached",
        "queue_end_rec": "⤼ Queue ended — recommendation: {}",
        "loop_start": "⟲ Looping list from the start",
        "repeat_one": "Repeat current track",
        "tooltip_repeat_off": "🔁 Repeat: off (click — repeat/loop/radio)",
        "tooltip_repeat_one": "🔁 Repeat one track (click — loop the list)",
        "tooltip_repeat_all": "🔁 Loop the list (click — radio)",
        "tooltip_repeat_radio": "📡 Radio: when the queue ends, similar tracks keep playing (click — off)",
        "repeat_mode_off": "Repeat off",
        "repeat_mode_one": "🔁 Repeat track",
        "repeat_mode_all": "🔁 Loop the list",
        "repeat_mode_radio": "📡 Radio: queue continues with similar tracks",
        "repeat_again": "🔁 Repeating: {}",
        "repeat_on": "Track repeat ON",
        "repeat_off": "Track repeat OFF",
        "no_results": "Nothing found: {}",
        # v1.4.19: cover grid in search + empty state
        "view_grid": "Covers",
        "view_list": "List",
        "tooltip_view_grid": "Search: covers or list view",
        "search_empty_hint": "Type a query and press Enter — tracks appear here",
        "settings_title": "Settings",
        "settings_queue": "Queue & playback",
        "set_loop": "Loop the list",
        "set_rec": "Continue with recommendations after the list ends",
        "set_fb": "Auto-skip to next track on error (fallback)",
        "set_auto_source": "Auto source: if a track fails to download, fetch the same one from another source (SoundCloud → Audius → HearThis → YouTube)",
        # v1.4.6 gapless
        "set_gapless": "Gapless — next track starts without a pause (linear queue & loop; with Speed/Pitch/EQ or shuffle — normal switch)",
        "gapless_switched": "• gapless",
        # v1.4.6 30s previews
        "dur_preview": "{} •30s",
        "auto_source_on": "Auto source: on",
        "auto_source_off": "Auto source: off",
        "preview_status": " {} • 30s PREVIEW — full version available on other sources",
        "preview_dialog": "Deezer and iTunes only serve 30-second previews — that is a limitation of those services, not the player. The full track can be found on SoundCloud/Bandcamp/YouTube/Audius/HearThis/ccMixter.\n\nThis dialog shows once per session; preview rows are marked '•30s' in the list.",
        "preview_title": "30-second preview",
        # v1.4.6 download button
        "tooltip_download": "Download: save the track to disk (with tags and cover), auto source, cache folder",
        "dl_download": "Download the playing track to disk…",
        "dl_no_track": "No playing or selected track",
        "dl_auto_source": "Auto source (fetch from another source)",
        "dl_open_cache": "Open cache folder",
        "dl_cache_size": "Audio cache: {} MB",
        "dl_downloaded": "Downloaded: {}",
        # v1.4.6 Last.fm
        "lfm_header": "Last.fm scrobbling",
        "lfm_status_on": "Connected: {}",
        "lfm_status_off": "Not connected",
        "lfm_status_nokeys": "API keys required (config.json → lastfm: api_key, api_secret) — see README",
        "lfm_connect": "Connect Last.fm…",
        "lfm_check": "I approved — check",
        "lfm_disconnect": "Disconnect",
        "lfm_enabled": "Scrobbling enabled",
        "lfm_opening": "Last.fm: approve access in the browser, then press 'I approved — check'",
        "lfm_ok": "Last.fm: scrobbling enabled for {}",
        "lfm_fail": "Last.fm: failed — {}",
        "lfm_off": "Last.fm: disconnected",
        "set_fb_limit": "Fallback attempts in a row:",
        "set_ui": "Interface",
        "set_icons": "Emoji icons (off — plain symbols)",
        "set_save": "Save",
        "set_cancel": "Cancel",
        "tooltip_settings": "Player settings",
        "set_yt_header": "YouTube & 18+",
        "set_yt18": "Allow 18+ tracks (age-gate bypass)",
        "set_yt_cookies": "Cookies (chrome/firefox/edge or path to cookies.txt):",
        "set_yt_alt": "YouTube download via alternative backend (test):",
        "set_yt_alt_off": "Off (yt-dlp)",
        "set_yt_alt_hint": "Cobalt / Invidious / Piped — open APIs of youtube-dl alternatives: a direct audio link in one request, no yt-dlp. If the backend is down the player falls back to yt-dlp itself.",
        "set_yt_alt_instance": "Instance URL (empty = official api.cobalt.tools):",
        "set_yt_alt_key": "API key (required by official Cobalt):",
        "set_sc_header": "SoundCloud",
        "set_sc_cid": "client_id (if SoundCloud is unavailable — paste yours, see README):",
        "set_sc_cid_hint": "Leave empty to use automatic discovery.",
        "info": "Track info",
        "info_title": "Track info",
        "info_loading": "Loading metadata...",
        "info_no_meta": "No metadata found",
        "info_about": "About the artist",
        "info_duration": "Duration: {}",
        "info_close": "Close",
        "theme_dark": "Dark", "theme_black": "Black (OLED)", "theme_light": "Light",
        "theme_latte": "Latte", "theme_ocean": "Ocean", "theme_sunset": "Synthwave",
        "theme_forest": "Forest", "theme_gta6": "GTA VI", "theme_cyber": "Cyberpunk",
        "theme_garland": "Garland", "theme_candycane": "Candy Cane",
        "theme_snow": "Snowy", "theme_mandarin": "Tangerine",
        "theme_nynight": "New Year Night",
        "theme_custom": "Custom",
        "theme_changed": "Theme: {}",
        "theme_picker_title": "Pick a theme",
        "theme_hint": "Click — preview • Double-click — apply • Ctrl+T — next",
        "tooltip_theme": "Pick a theme (Ctrl+T — next)",
        "cust_open_editor": "Customize theme & wallpaper...",
        "cust_title": "Custom theme & wallpaper",
        "cust_base": "Base:",
        "cust_take_base": "Use as base",
        # v1.4.18: quick mode — three colors instead of 24 swatches
        "cust_quick": "Quick: three colors",
        "cust_quick_hint": "Pick background, text and accent — the rest is derived automatically",
        "cust_q_bg": "Background",
        "cust_q_fg": "Text",
        "cust_q_accent": "Accent",
        "cust_advanced": "Show all 24 colors",
        "cust_group_bg": "Backgrounds",
        "cust_group_text": "Text",
        "cust_group_accent": "Accent",
        "cust_group_panels": "Panels & borders",
        "cust_contrast_ok": "Contrast: everything readable",
        "cust_contrast_warn": "Contrast: {}",
        "cust_wallpaper": "Background image",
        "cust_wp_none": "not set",
        "cust_wp_choose": "File...",
        "cust_wp_clear": "Remove",
        "cust_wp_mode": "Mode:",
        "wp_cover": "Fill",
        "wp_tile": "Tile",
        "wp_center": "Center",
        "cust_wp_dim": "Dimming:",
        "cust_wp_tint": "Panel transparency:",
        "wp_open_err": "Could not open the image",
        "wp_bad_theme_cfg": "Saved custom theme is broken — Dark enabled",
        # v1.4.15: cover wallpaper, queue restore, position memory
        "wp_auto": "Track cover as wallpaper",
        "wp_auto_active": "Current track's cover",
        "wp_auto_hint": "Wallpaper follows the playing track's cover art (mode/dim above still apply)",
        "set_qrestore": "Restore queue on launch (together with the last track)",
        "set_posmem": "Remember track positions (podcasts: resume at 37:12)",
        "pos_resume": "Resuming at {}",
        "cust_saved": "Custom theme saved",
        "set_theme": "Interface theme:",
        # v1.3.32: interface shells
        "tooltip_layout": "Interface: Default / Spotify / Nuclear",
        "iface_default": "Default",
        "iface_spotify": "Spotify",
        "iface_nuclear": "Nuclear",
        "status_layout": "Interface: {}",
        "set_layout": "Interface:",
        # v1.4.12: UI font picker (live preview)
        "set_font": "Interface font:",
        "set_font_default": "Default (as before)",
        "set_font_auto": "Auto (system default)",
        "set_font_hint": "Applied instantly, no restart needed. “Default” — as before v1.4.12 (Segoe UI). “Auto” — the built-in Cyrillic-safe pick (Segoe UI → Noto Sans → DejaVu Sans).",
        "set_font_fail": "Font not found on this system",
        "status_font": "Font: {}",
        "nav_home": "Home",
        "nav_search": "Search",
        "nav_library": "Your Library",
        "nav_playlists": "Playlists",
        "queue_title": "Queue",
        "queue_empty": "Empty — play a track",
        "tooltip_lyrics": "Lyrics (Ctrl+L)",
        "lyrics_title": "Lyrics",
        "lyrics_shift_hint": "Lyrics sync (±0.5 s)",
        "lyrics_loading": "Searching lyrics...",
        "lyrics_state_synced": "Time-synced",
        "lyrics_state_plain": "Unsynced",
        "lyrics_state_local": "Local .lrc • time-synced",
        "lyrics_state_local_plain": "Local file • unsynced",
        "lyrics_state_instrumental": "Instrumental — no words",
        "lyrics_state_none": "No lyrics found — drop an .lrc next to the track file",
        "lyrics_state_error": "Network unavailable — lyrics not loaded",
        "lyrics_no_track": "Play a track first — lyrics are looked up by it",
        "lyrics_follow": "↓ to current line",
        "eq_off": "Off", "eq_bass": "Bass", "eq_vocal": "Vocal",
        "eq_rock": "Rock", "eq_electronic": "Electronic", "eq_vshape": "V-Shape",
        "eq_custom": "Custom",
        "eq_processing": "Equalizer: processing...",
        "eq_applied": "Equalizer applied",
        "eq_error": "Equalizer error",
        # ===== SPEED/PITCH (v1.4.0): Nightcore / Slowed+Reverb =====
        "speed_title": "Speed & Pitch",
        "speed_tempo": "Speed",
        "speed_pitch": "Pitch (semitones)",
        "speed_echo": "Echo (slowed + reverb)",
        "speed_preset_nc": "Nightcore",
        "speed_preset_slowed": "Slowed + Reverb",
        "speed_preset_off": "Reset",
        "speed_apply": "Apply",
        "speed_processing": "Speed: processing...",
        "speed_applied": "Speed applied",
        "speed_error": "Speed error",
        "tooltip_speed": "Speed & pitch — Nightcore / Slowed+Reverb",
        "speed_active": "Speed {} / pitch {}",
        # ===== SOUND WINDOW (v1.4.2): EQ + speed/pitch in one place =====
        "sound_title": "EQ & Speed",
        "eq_section": "Equalizer",
        "eq_mid_row": "Mid",
        "eq_treble_row": "Treble",
        "eq_freq_lbl": "Freq",
        "eq_width_lbl": "Width",
        "tooltip_sound": "Equalizer and speed/pitch — Nightcore / Slowed+Reverb",
        # ===== RADIO BY TRACK (v1.4.0) =====
        "radio_by_track": "Radio by this track",
        "radio_searching": "Radio: finding similar tracks...",
        "radio_filled": "Radio: {} tracks queued",
        "radio_empty": "Radio: no similar tracks found",
        # ===== PRE-FETCH (v1.4.0) =====
        # ===== CHAPTERS (v1.4.0) =====
        "chapters_fetched": "Chapters: {}",
        # ===== EXPORT (v1.4.0) =====
        "export_save": "Save to disk…",
        "export_mp3": "MP3 (cover and tags)",
        "export_ogg": "OGG (tags)",
        "export_preparing": "Export: preparing...",
        "export_downloading": "Export: not cached — downloading...",
        "export_done": "Saved: {}",
        "export_fail": "Export failed: {}",
        "export_default_name": "{} - {}",
        "set_cache_header": "Cache",
        "set_cache_info": "Audio: {} MB  •  Covers: {} MB  •  Lyrics: {} MB",
        "set_cache_limit": "Cache limit (MB):",
        "set_cache_keep": "Keep audio cache between launches (instant replays)",
        "set_cache_clear": "Clear cache",
        "cache_cleared": "Cache cleared: {} MB",
        "diag_title": "Network diagnostics",
        "diag_btn": "Network diagnostics",
        "diag_hint": ("Any HTTP response means the source is alive (even 403 is an answer).\n"
                      "'Unreachable' = ISP network/block or HTTPS interception "
                      "(antivirus/proxy) — check firewall exceptions for LRed."),
        "diag_ok": "alive ({} ms)",
        "diag_alive": "answers, but no tracks (HTTP {})",
        "diag_dead": "UNREACHABLE ({})",
        "diag_client": "client_id alive",
        "diag_noclient": "client_id missing",
        "diag_run": "Checking…",
        "diag_done": "Diagnostics: {} of {} sources alive (details in player.log)",
        "cache_confirm": "Clear the whole cache (audio, covers, lyrics)?",
        "search_cached": "{}: {} tracks (from cache, {} sec ago)",
        "rec_hearthis": "HearThis fallback",
        # ===== PLAYLISTS (v1.3.28): import from services / files / text =====
        "pl_tab": "\u2666 Playlists",
        "pl_import": "Import…", "pl_play": "Play all",
        "pl_match": "Match tracks", "pl_stop": "Stop",
        "pl_delete": "Delete playlist",
        "pl_count": "Playlists: {}",
        "pl_empty": "No playlists yet — press Import",
        "pl_no_sel": "No playlist selected",
        "pl_tracks": "Tracks: {} | Matched: {}",
        "tooltip_pl_import": "Import a playlist from a link / file / text",
        "tooltip_pl_play": "Play the playlist (matched tracks)",
        "tooltip_pl_match": "Find the tracks in player's sources",
        "tooltip_pl_delete": "Delete the selected playlist",
        "pl_dlg_title": "Import playlist",
        "pl_dlg_url_lbl": "Playlist link (YouTube / Spotify / Deezer):",
        "pl_dlg_url_ph": "https://open.spotify.com/playlist/...",
        "pl_dlg_file_lbl": "Or a playlist file (M3U / PLS / XSPF / CSV / TXT / JSON):",
        "pl_dlg_file_btn": "Choose file…",
        "pl_dlg_text_lbl": "Or paste an 'Artist - Track' list (VK / Yandex / Apple Music):",
        "pl_dlg_text_ph": "Artist One - Clouds\nSkillet - Monster",
        "pl_dlg_hint": ("Links: YouTube / Spotify (public) / Deezer.\n"
                        "Files: use playlists exported from other players/services.\n"
                        "Otherwise — copy the track list and paste it as text."),
        "pl_dlg_import": "Import",
        "pl_dlg_cancel": "Cancel",
        "pl_importing": "Importing playlist…",
        "pl_import_ok": "Imported: «{}» — {} tracks",
        "pl_import_fail": "Import failed: {}",
        "pl_import_empty": "Import returned an empty list",
        "pl_del_confirm": "Delete playlist «{}»?",
        "pl_match_start": "Matching playlist tracks…",
        "pl_match_progress": "Matching: {}/{} | {}",
        "pl_match_done": "Matching done: {} of {} tracks found",
        "pl_match_stopped": "Matching stopped: {} of {}",
        "pl_play_ok": "Playlist «{}»: {} tracks ({} unmatched)",
        "pl_no_matched": "No matched tracks in the playlist — use Match tracks first",
        "pl_ctx_play": "Play",
        "pl_ctx_fav": "Add to favorites",
        "pl_ctx_remove": "Remove from playlist",
        "pl_ctx_info": "Track info",
        "pl_ctx_export": "Export…",
        "pl_export_m3u": "M3U playlist (*.m3u)",
        "pl_export_txt": "TXT list (*.txt)",
        "pl_export_json": "LRed JSON export (*.json)",
        "pl_export_ok": "Exported: {}",
        "pl_export_fail": "Export failed: {}",
        "pl_status_found": "found ({})",
        "pl_status_none": "not found",
        "pl_status_local": "local file",
        "pl_added_fav": "Added to favorites: {}",
        "pl_removed": "Removed from playlist: {}",
        "pl_auto_match": "Matching «{}»…",
        "pl_auto_match_fail": "«{}» not found in sources",
        "pl_stream": "stream",
        # v1.3.29: quality-of-life
        "tooltip_shuffle": "Shuffle queue — random order, no repeats until the list is done",
        "shuffle_on": "🔀 Shuffle on",
        "shuffle_off": "Shuffle off",
        "tooltip_sleep": "Sleep timer — stop playback after a set time",
        "sleep_title": "Sleep timer",
        "sleep_hint": "Stop playback after:",
        "sleep_off": "Turn timer off",
        "sleep_min": "{} min",
        "sleep_set": "⏱ Sleep timer: {} min",
        "sleep_canceled": "Sleep timer off",
        "sleep_fired": "⏱ Sleep timer: playback stopped",
        "context_copy": "Copy: artist — track",
        "copied": "Copied: {}",
        "volume_set": "Volume: {}%",
        "resume_card": "Resume: {}",
        "resume_status": "▶ — continue from saved position ({})",
        "set_resume": "Resume last track on launch (▶ continues from saved position)",
        "hotkeys_hint": "Hotkeys: Space — play/pause · Ctrl+→/← — track · Ctrl+↑/↓ — volume · F5 — refresh",
    }
}

# ===== ВИД ИНТЕРФЕЙСА (v1.3.32) =====
# Три НАСТОЯЩИЕ раскладки на одних и тех же живых виджетах: оболочки (шеллы)
# перестраивают геометрию вокруг notebook / карточки / пульта, одни и те же
# деревья-поиск-избранное-лента-плейлисты не пересоздаются — состояние и
# логика полностью общие. Цвета не трогаются — за них отвечает система тем.
# default — текущий интерфейс: вкладки сверху, карточка и пульт внизу.
# spotify — как веб-плеер Spotify: слева сайдбар-навигация (вкладки спрятаны),
#           снизу узкий player-бар (карточка + пульт), EQ прячется.
# nuclear — как плеер Nuclear: слева узкая иконочная рейка, сверху баннер
#           «сейчас играет» с пультом, справа панель Очереди.
# Ключи — значения config.ui.layout; name_key — строки I18N для меню/⚙.
INTERFACES = {
    "default": {
        "name_key": "iface_default",
        "geometry": "960x820", "minsize": (820, 660), "tabs": True,
        "card_cover": True, "card_details": True, "card_bio": True, "eq": False,
    },
    "spotify": {
        "name_key": "iface_spotify",
        "geometry": "1100x760", "minsize": (900, 620), "tabs": False,
        "card_cover": True, "card_details": False, "card_bio": False, "eq": False,
    },
    "nuclear": {
        "name_key": "iface_nuclear",
        "geometry": "1180x780", "minsize": (980, 640), "tabs": False,
        "card_cover": True, "card_details": True, "card_bio": False, "eq": False,
    },
}

# Миграция старых значений config.ui.layout (v1.3.31 плотности) в виды:
# компактные плотности не имели собственной раскладки — уходят в Default.
_INTERFACE_ALIASES = {"classic": "default", "compact": "default", "mini": "default"}

# Пункты навигации сайдбара Spotify и рейки Nuclear: ключ вкладки, иконка FA,
# ключ I18N. Один источник для обоих видов.
_NAV_ITEMS = (
    ("rec", "home", "nav_home"),
    ("search", "search", "nav_search"),
    ("fav", "library", "nav_library"),
    ("pl", "playlist", "nav_playlists"),
)


class ClickableProgressbar(tk.Canvas):
    """Кликабельный прогресс-бар. v1.4.0: метки глав (кликабельные засечки
    на баре — клик в ±4 px от засечки перематывает на начало главы,
    наведение показывает подсказку с названием и временем)."""
    def __init__(self, parent, height=8, bg_color=None, fill_color=None, command=None,
                 marker_command=None, **kwargs):
        self._bg_color = bg_color or COLORS["progress_bg"]
        self._fill_color = fill_color or COLORS["accent"]
        self._command = command
        self._marker_command = marker_command
        self._value = 0.0
        self._markers = []   # [(ratio, seconds, title), ...] — главы
        self._width = kwargs.pop("width", 200)
        super().__init__(parent, height=height, bg=self._bg_color,
                         highlightthickness=0, bd=0, **kwargs)
        self.bind("<Configure>", self._on_resize)
        self.bind("<Button-1>", self._on_click)
        self._draw()

    def _on_resize(self, event):
        self._width = event.width
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self._width
        h = int(self["height"])
        self.create_rectangle(0, 0, w, h, fill=self._bg_color, outline="")
        fill_w = max(0, int(w * self._value))
        if fill_w > 0:
            self.create_rectangle(0, 0, fill_w, h, fill=self._fill_color, outline="")
        # засечки глав — тонкие вертикальные штрихи поперёк бара
        for ratio, _sec, _title in self._markers:
            x = max(0, min(w - 1, int(w * ratio)))
            self.create_rectangle(x - 1, 0, x + 1, h,
                                  fill=COLORS["fg_secondary"], outline="")

    def _on_click(self, event):
        if self._width <= 0:
            return
        # клик рядом с засечкой главы -> переход на начало главы
        if self._marker_command and self._markers:
            hit = self.marker_at_x(event.x, tol=4)
            if hit is not None:
                self._marker_command(hit)
                return
        ratio = max(0.0, min(1.0, event.x / self._width))
        if self._command:
            self._command(ratio)

    def set_value(self, value):
        self._value = max(0.0, min(1.0, value))
        self._draw()

    def set_markers(self, chapters, duration):
        """chapters: [{"start": сек, "title": str}] | [] — пересчитать засечки."""
        self._markers = []
        try:
            if chapters and duration > 0:
                self._markers = [
                    (max(0.0, min(1.0, ch["start"] / duration)), ch["start"],
                     ch.get("title") or "")
                    for ch in chapters]
        except Exception:
            self._markers = []
        self._draw()

    def marker_at_x(self, x, tol=4):
        """Глава рядом с координатой x (±tol px): (seconds, title) | None.
        Ближайшая по расстоянию, чтобы соседние главы не спорили."""
        if self._width <= 0 or not self._markers:
            return None
        best = None
        best_d = tol + 1
        for ratio, sec, title in self._markers:
            d = abs(x - ratio * self._width)
            if d <= tol and d < best_d:
                best, best_d = (sec, title), d
        return best

    def set_colors(self, bg_color, fill_color):
        """Перекраска при смене темы (фон дорожки + цвет заполнения)."""
        self._bg_color = bg_color
        self._fill_color = fill_color
        self._draw()


class LRed:
    def __init__(self, root):
        self.root = root
        self.root.title(f"LRed v{VERSION}")
        self.root.geometry("960x820")
        self.root.configure(bg=COLORS["bg"])
        self.root.minsize(820, 660)
        try:
            self.root.iconbitmap(default="")
        except:
            pass

        self.config = load_config()
        self.lang = self.config.get("lang", "ru")
        if self.lang not in I18N:
            self.lang = "ru"

        # Тема интерфейса: применяется ДО построения UI.
        # Читаем config -> ui.theme; если старый конфиг держал theme на верхнем
        # уровне (как было у части пользователей после обновления) — тоже принимаем.
        # v1.4.13: палитра «Своей темы» загружается ДО валидации ключа — иначе
        # config.ui.theme == "custom" без загруженной палитры честно отвалится в dark.
        _ct = (self.config.get("ui", {}) or {}).get("custom_theme") or {}
        if _ct.get("palette"):
            _ok, _probs = set_custom_palette(_ct["palette"])
            if not _ok:
                log_error("custom theme: " + "; ".join(_probs[:4]))
        _cfg_theme = self.config.get("ui", {}).get("theme") or self.config.get("theme") or "dark"
        if _cfg_theme == CUSTOM_KEY and not is_valid_theme(CUSTOM_KEY):
            log_error("custom theme palette missing — falling back to dark")
            _cfg_theme = "dark"
        self.theme_key = _cfg_theme if is_valid_theme(_cfg_theme) else "dark"

        # v1.4.13: обои фона — состояние читается здесь, применяется после
        # построения UI (нужны готовые страницы вкладок)
        _wpc = (self.config.get("ui", {}) or {}).get("wallpaper") or {}
        self._wp = {
            "path": str(_wpc.get("path") or ""),
            "mode": _wpc.get("mode") if _wpc.get("mode") in WP.MODES else "cover",
            "dim": WP.clamp_dim(_wpc.get("dim", 40)),
            "tint": WP.clamp_tint(_wpc.get("tint", 0)),
            # v1.4.15: «Фон из обложки трека» — auto_path это нормализованная
            # обложка (_auto_cover.png); path остаётся пользовательским выбором
            "auto": bool(_wpc.get("auto", False)),
            "auto_path": str(_wpc.get("auto_path") or ""),
        }
        self._wp_photo = None        # GC-ссылка на PhotoImage элемента
        self._wp_element = None      # имя текущего ttk-элемента
        self._wp_key = None          # ключ последнего рендера (путь+mtime+размер+dim+bg+mode)
        self._wp_avg = None          # средний цвет картинки (для подмеса панелей)
        self._wp_job = None          # after-джоб дебаунса перерендера на ресайзе

        # Настройки очереди/fallback (шестерёнка ⚙ -> config.json -> queue)
        qcfg = self.config.get("queue", {})
        self.loop_enabled = bool(qcfg.get("loop", True))
        # 🔁 Повтор текущего трека — кнопка в панели управления (v1.3.23)
        self.repeat_one = bool(qcfg.get("repeat_one", False))
        self.recommend_on_end = bool(qcfg.get("recommend_on_end", True))
        self.fallback_enabled = bool(qcfg.get("fallback_enabled", True))
        # v1.4.5: опция «Авто-источник» — если трек не скачивается со своего
        # источника, плеер ищет ту же песню на другом и качает оттуда.
        self.auto_source = bool(qcfg.get("auto_source", True))
        # v1.4.6 gapless (v1.4.11: по умолчанию ВКЛ для новых конфигов — пауза
        # между скачанными треками была главной жалобой; у тех, кто явно
        # сохранил выкл в ⚙, значение сохраняется)
        self.gapless_enabled = bool(self.config.get("playback", {}).get("gapless", True))
        # v1.4.6 Last.fm: ключи автора + сессия пользователя из config.json
        _lfm = self.config.get("lastfm", {}) or {}
        self._lfm_api_key = str(_lfm.get("api_key", "") or "")
        self._lfm_api_secret = str(_lfm.get("api_secret", "") or "")
        self._lfm_session = str(_lfm.get("session_key", "") or "")
        self._lfm_username = str(_lfm.get("username", "") or "")
        self._lfm_enabled = bool(_lfm.get("enabled", False)) and bool(self._lfm_session)
        self._lfm_token = None          # токен в процессе авторизации
        self._lfm_track_started = 0.0   # время начала играющего трека (правило Last.fm)
        self._lfm_prev_track = None     # трек, который скробблится при переходе/конце
        try:
            self.fallback_limit = max(1, min(10, int(qcfg.get("fallback_limit", MAX_FALLBACK_DEPTH))))
        except Exception:
            self.fallback_limit = MAX_FALLBACK_DEPTH

        # Удобные функции (v1.3.29):
        # 🔀 перемешивание очереди — config.queue.shuffle, кнопка в панели;
        self.shuffle_mode = bool(qcfg.get("shuffle", False))
        self._shuffle_played = set()   # индексы, уже сыгранные в текущем проходе
        self._shuffle_list = None      # ссылка на список очереди — смена списка = новый проход
                                       # (v1.3.30-фикс: раньше был id(); ссылка держит объект живым,
                                       #  поэтому адрес не может переиспользоваться новым списком)
        # ⏱ таймер сна — только на сессию (после перезапуска таймер честно сброшен)
        self._sleep_job = None         # after-id финального останова
        self._sleep_tick = None        # after-id тика обратного отсчёта
        self._sleep_deadline = None    # time.monotonic() момента останова
        # ⏵ возобновление — config.playback (resume + last{track, position})
        pcfg = self.config.get("playback", {})
        self.resume_enabled = bool(pcfg.get("resume", True))
        self._resume_start_at = None   # секунда старта предзагруженного трека
        self._resume_pending = False   # карточка предзагружена, ждём ▶
        # v1.4.15: восстановление очереди + память позиций треков.
        # positions живёт прямо в config.playback (тот же dict) — все
        # обновления персистятся общим save_config() без лишних записей.
        self.queue_restore_enabled = bool(pcfg.get("restore_queue", True))
        self.remember_positions = bool(pcfg.get("remember_positions", True))
        _poscfg = pcfg.get("positions")
        self.positions = dict(_poscfg) if isinstance(_poscfg, dict) else {}
        while len(self.positions) > 200:      # страховка от ручных правок конфига
            self.positions.pop(next(iter(self.positions)), None)
        pcfg["positions"] = self.positions
        self._pos_resume_hint = None   # (seq, sec) — подсказка «Продолжаю с …»
        # v1.4.16: стейт автосейва «что играет» (тик в _schedule_ui_update).
        # sig — последняя записанная на диск сигнатура состояния
        # (play_seq, длина очереди, idx, бакет позиции //10)
        self._autosave_sig = None

        # Лента рекомендаций (v1.3.21): жанр/период переживают перезапуск
        fcfg = self.config.get("feed", {})
        self.feed_genre = str(fcfg.get("genre", "") or "")
        self.feed_time = fcfg.get("time", "week")
        if self.feed_time not in ("week", "month", "allTime"):
            self.feed_time = "week"

        # Набор иконок: emoji или plain (меняется в настройках)
        self.icon_mode = self.config.get("ui", {}).get("icon_mode", "emoji")
        if self.icon_mode not in ("emoji", "plain"):
            self.icon_mode = "emoji"
        FA.update(build_icons(self.icon_mode))
        emoji_font = self.icon_mode == "emoji"

        # Вид интерфейса (v1.3.32): default | spotify | nuclear — переживает
        # перезапуск через config.ui.layout; старые значения v1.3.31
        # (classic/compact/mini) мигрируют в default. Применится в конце
        # _build_ui, когда все панели уже созданы и упакованы.
        self.layout_key = self.config.get("ui", {}).get("layout") or "default"
        self.layout_key = _INTERFACE_ALIASES.get(self.layout_key, self.layout_key)
        if self.layout_key not in INTERFACES:
            self.layout_key = "default"
        self._layout_var = tk.StringVar(value=self.layout_key)

        apply_theme(self.theme_key)  # палитра готова до создания любых виджетов
        self.root.configure(bg=COLORS["bg"])  # окно в цвете СТАРТОВОЙ темы (не только dark)
        # Реестр тематических виджетов: (widget, {опция: роль-цвета}) — живая смена темы
        self._themed = []
        self._reg(self.root, bg="bg")  # фон самого окна тоже перекрашивается
        # Хуки контролов выбора тем (галерея/чипы настроек): их рамки/подписи
        # перекрашиваются при каждом предпросмотре; снимаются при закрытии окна
        self._theme_ui_hooks = []

        # YouTube 18+: разрешение обхода age-gate + cookies (⚙ -> config.json -> youtube)
        ycfg = self.config.get("youtube", {})
        self.yt18_enabled = bool(ycfg.get("allow_explicit", False))
        self.yt_cookies = str(ycfg.get("cookies", "") or "")
        # v1.4.10 (test): альтернативные бэкенды скачивания YouTube
        # (Cobalt/Invidious/Piped — yt_alt_api.py); пусто = yt-dlp как всегда
        self.yt_alt_backend = str(ycfg.get("alt_backend", "") or "")
        self.yt_alt_base = str(ycfg.get("alt_instance", "") or "").strip()
        self.yt_alt_key = str(ycfg.get("alt_key", "") or "").strip()
        # v1.4.10: самоисцеление yt-dlp (runtime-обновление при поломке
        # скачивания) — флаг живёт в youtube_api, читается воркером-потомком
        self.yt_auto_update = bool(ycfg.get("auto_update", True))
        try:
            import youtube_api as _yta
            _yta.AUTO_HEAL = self.yt_auto_update
        except Exception:
            pass
        # SoundCloud: ручной client_id из настроек (внутри SoundCloudAPI читает сам)
        self.sc_cid_manual = str(self.config.get("soundcloud", {}).get("client_id") or "")

        self.fa_font = load_font(self.root, size=14, emoji=emoji_font)
        self.fa_font_big = load_font(self.root, size=18, emoji=emoji_font)
        self.fa_font_small = load_font(self.root, size=11, emoji=emoji_font)

        self.sc_api = SoundCloudAPI()
        self.bc_api = BandcampAPI()
        self.yt_api = YouTubeAPI()
        # v1.4.10 (test): альтернативный бэкенд скачивания применяется сразу
        self.yt_api.alt_backend = self.yt_alt_backend
        self.yt_api.alt_base = self.yt_alt_base
        self.yt_api.alt_key = self.yt_alt_key
        self.dz_api = DeezerAPI()
        self.it_api = iTunesAPI()
        self.au_api = AudiusAPI()
        self.hh_api = HearThisAPI()   # ремиксы/бутлеги (v1.3.20)
        self.ccm_api = CcMixterAPI()  # ремиксы на Creative Commons (v1.3.20)
        self.player = AudioPlayer()
        self.meta_fetcher = MetadataFetcher()
        self.fav_mgr = FavoritesManager()
        # История прослушиваний (v1.3.22): семена ленты + исключение услышанного
        self.hist_mgr = HistoryManager()
        # Плейлисты (v1.3.28): импорт из сервисов/файлов/текста + подбор треков
        self.pl_mgr = PlaylistManager()
        self._pl_selected_id = None    # id выбранного плейлиста на вкладке
        self._pl_entries = []          # пункты выбранного плейлиста (для тултипов/подсветки)
        self._pl_matching = False      # идёт ли подбор в фоне
        self._pl_match_cancel = False  # кнопка «Стоп»
        self._pl_match_seq = 0         # поколение подбора (импорт нового — отмена старого)
        self._pl_auto_seq = 0          # поколение автоподбора одного трека (двойной клик)
        # Профиль артиста (v1.3.22): единый диспетчер треков автора по artist_id
        self.artist_profiles = ArtistProfiles(
            yt_api=self.yt_api, sc_api=self.sc_api, au_api=self.au_api,
            hh_api=self.hh_api, dz_api=self.dz_api, it_api=self.it_api,
            cc_api=self.ccm_api,   # v1.3.25: фолбэк-поиск по имени артиста
        )
        # Лента рекомендаций (v1.3.21): сборщик с TTL-кэшом, API инъецируются
        self.rec_feed = RecommendationsFeed(au_api=self.au_api, sc_api=self.sc_api, hh_api=self.hh_api,
                                            dz_api=self.dz_api, it_api=self.it_api)
        # Лимит дискового кэша из config.cache_limit_mb (v1.3.20: реально
        # работает — CacheManager подрезает audio+covers+lyrics по нему)
        self.cache_limit_mb = sync_cache_limit_from_config(self.config)
        # Аудио-кэш переживает перезапуск (v1.3.20, настройка в ⚙)
        self.keep_audio_on_exit = bool(self.config.get("cache", {}).get("keep_audio_on_exit", True))

        self.current_results = []
        self.current_track_idx = -1
        self.cover_photo = None
        self._update_job = None
        self._search_after_id = None
        # Поколение поиска (v1.4.1): устаревший поток не встраивает ответ в
        # список — иначе при гонке «Enter vs дебаунс печати» дублировался
        # весь список (_play_seq на поиск не реагирует, он только про плеер)
        self._search_seq = 0
        self.tray_icon = None
        self._fav_results = []
        self.playlist_context = "search"  # "search" | "favorites"
        # Лента рекомендаций (v1.3.21): пункты/поколение/флаги ленивой загрузки
        self._feed_results = []
        self._feed_loaded = False
        self._feed_seq = 0
        self._feed_refreshing = False
        # Потокобезопасная очередь вызовов UI (worker-потоки не трогают Tk напрямую)
        self._ui_queue = queue.Queue()
        # Очередь: поколение запуска (мгновенная отмена устаревших загрузок) и
        # ключи битых треков в текущей цепочке fallback
        self._play_seq = 0
        self._failed_keys = set()
        # v1.4.5 «Авто-источник»: песня -> уже опробованные источники,
        # чтобы цепочка подмен не ходила по кругу (капа 200 записей)
        self._as_tried = {}
        # Живая смена EQ: поколение обработки + флаг «слайдеры двигает пресет»
        # (tk.Scale шлёт command при программном var.set — без флага пресет
        # мгновенно превращался бы в «Свои»)
        self._eq_seq = 0
        self._eq_preset_guard = False
        # v1.4.0: живая смена скорости/тона — поколение обработки
        self._speed_seq = 0
        # v1.4.0: главы трека {(source, id): [{"start", "title"}]},
        # поколение фетча и текущая подпись главы у прогресс-бара
        self._chapters = {}
        self._chapters_seq = 0
        self._chapter_label_text = ""
        # v1.4.0: трек под курсором контекстного меню (радио/экспорт)
        self._ctx_last_track = None
        # Сдвиг текста песни (калибровка ± из шапки панели), мс — глобальный,
        # как в Spotify: у некоторых треков/источников метки системно врут
        self._lyrics_shift_ms = int(self.config.get("lyrics_shift_ms", 0) or 0)
        self._last_placeholder = self.t("search_placeholder")
        # Зеркало выбора мета-источника (чтобы worker-потоки не читали Tk-переменные)
        self._meta_source_key = self.config.get("metadata", {}).get("source", "auto")
        # Тултип: одно окно на все виджеты
        self._tooltip_win = None
        self._tooltip_after = None
        self._vol_save_id = None
        # TTL-кэш результатов поиска (v1.3.20): {(src,q,limit): (ts, results)}.
        # Повторный поиск того же — мгновенно и без сети; LRU-капа SEARCH_CACHE_MAX.
        self._search_cache = {}
        # Реестр виджетов открытого окна настроек (для живого предпросмотра темы)
        self._dialog_themed = []
        # Векторные PIL-иконки (v1.4.2): реестры кнопок/меток-иконок и вкладок.
        # Никаких юникод-глифов на кнопках: «□-тофу» на системах без нужного
        # шрифта физически невозможен, стиль и толщина у всех иконок единые.
        self._vec_btns = []
        self._vec_labels = []
        self._vec_headings = []
        self._tab_imgs = {}
        self._tab_icons = {"search": "search", "fav": "heart", "rec": "star", "pl": "playlist"}
        self._sound_win = None
        self._speed_win = None
        self._theme_ui_hooks.append(self._refresh_vector_icons)
        self._cover_is_real = False
        self._badge_state = ("", True)

        # Текст песни (v1.3.18): панель 🎤 / Ctrl+L, ленивая загрузка —
        # сеть ходит только когда панель открыта (low-end friendly)
        self._lyrics_open = bool(self.config.get("ui", {}).get("lyrics_open", False))
        self.lyrics_panel = None
        self._lyrics_state = None      # {"key": track_key, "result": {...}}
        self._lyrics_seq = 0           # поколение фетча — отмена при смене трека
        self._lyrics_fetcher = LyricsFetcher()
        # Окно профиля артиста (v1.3.22): {window, tree, tracks, seq} | None
        self._artist_win = None

        # Шрифт интерфейса (v1.4.12): выбор из config.ui.font. v1.4.14:
        # None/нет ключа = «Default» — вид ДО v1.4.12 (Segoe UI как раньше,
        # Tk молча подставлял фолбэк), "auto" = честный подбор с кириллицей,
        # имя семейства = это семейство. Применяется ДО построения UI;
        # живая смена — из окна настроек.
        set_font_mode("default", self.root)   # база: старый вид (детерминизм тестов)
        _font_cfg = (self.config.get("ui", {}) or {}).get("font")
        if _font_cfg == "auto":
            set_font_mode("auto", self.root)
        elif _font_cfg and str(_font_cfg) != "default":
            if not set_user_font(str(_font_cfg), self.root):
                log_info("[FONT] Семейство из config.ui.font не найдено, авто-подбор: " + str(_font_cfg))
        self.ui_family = ui_family(self.root)
        self._init_tray()
        self._init_hotkeys()
        self._setup_styles()
        self._build_ui()
        # v1.4.13: обои фона — страницы вкладок построены, применяем + дебаунс ресайза
        self.root.bind("<Configure>", self._on_root_configure)
        self._wallpaper_integrate(retint=True)
        self._restore_eq_config()  # EQ переживает перезапуск (v1.3.19)
        self._restore_speed_config()  # скорость/тон переживает перезапуск (v1.4.0)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._pump_ui_queue()
        self._schedule_ui_update()
        # Горячие клавиши окна: Ctrl+T — следующая тема, Ctrl+F — фокус в поиск,
        # Ctrl+L — текст песни; v1.3.29 — полный набор удобных клавиш:
        # Space (пауза), Ctrl+→/← (трек), Ctrl+↑/↓ (громкость), Delete (удалить
        # из избранного/плейлиста), Esc (панель текста), Ctrl+1..4 (вкладки),
        # F5 (обновить поиск/ленту). Поля ввода и кнопки не перехватываются.
        self.root.bind("<Control-t>", self._hotkey_next_theme)
        self.root.bind("<Control-f>", self._hotkey_focus_search)
        self.root.bind("<Control-T>", self._hotkey_next_theme)
        self.root.bind("<Control-l>", self._hotkey_toggle_lyrics)
        self.root.bind("<Control-L>", self._hotkey_toggle_lyrics)
        self.root.bind("<space>", self._hotkey_space)
        self.root.bind("<Control-Right>", self._hotkey_next_track)
        self.root.bind("<Control-Left>", self._hotkey_prev_track)
        self.root.bind("<Control-Up>", lambda e: self._hotkey_volume(+0.05))
        self.root.bind("<Control-Down>", lambda e: self._hotkey_volume(-0.05))
        self.root.bind("<Delete>", self._hotkey_delete)
        self.root.bind("<Escape>", self._hotkey_escape)
        self.root.bind("<F5>", self._hotkey_refresh)
        for _n in range(1, 5):
            self.root.bind(f"<Control-Key-{_n}>", lambda e, n=_n: self._hotkey_tab(n))
        # v1.3.37: русская раскладка. Ctrl+т/а/л на ЙЦУКЕН дают keysym
        # Cyrillic_ie/a/el — латинские <Control-t/f/l> НЕ срабатывали, и в РУ
        # раскладке letter-хоткеи были мертвы. Специфичные биндинги выше
        # выигрывают по специфичности (Tk: на один bindtag — самый точный),
        # generic-ловит только те Ctrl+клавиши, что не поймали свои биндинги.
        self.root.bind("<Control-KeyPress>", self._hotkey_ctrl_any)
        self.root.bind("<Control-Shift-KeyPress>", self._hotkey_ctrl_any)

        self.player.on_track_end = self._on_track_end
        # v1.4.6 gapless: бесшовный переход mixer на файл из queue()
        self.player.on_track_switched = self._on_track_switched

        # ⏵ Возобновление (v1.3.29): если в прошлом запуске что-то играло —
        # карточка сразу показывает «Продолжить: …», ▶/Space стартует с
        # сохранённой секунды (само воспроизведение НЕ включается).
        self._preload_resume()

        # Статус-строка «источники: OK/НЕТ»: у всех источников, кроме
        # SoundCloud, нет этапа авторизации — все считаются OK при старте.
        sc_ok = self.t("status_ok") if self.sc_api.client_id else self.t("status_no")
        src_status = f"SC:{sc_ok} BC:OK YT:OK DZ:OK iT:OK AU:OK HT:OK CC:OK"
        log_info(f"[INFO] Launch v{VERSION} | Lang:{self.lang} | Setup:{'done' if self.config.get('setup_done') else 'skip'}")
        log_info(f"[INFO] {src_status} | Meta:ON | Fav:{len(self.fav_mgr.get_all())}"
                 + (f" | Resume:{self._resume_start_at or 0}s" if self._resume_pending else ""))
        base_status = (
            f"{src_status} | Meta:ON | ♥:{len(self.fav_mgr.get_all())} | "
            f"♫:{len(self.pl_mgr.get_all())} | ✨:{len(self._feed_results)} | "
            f"Cache:{get_cache_size_mb()}MB"
        )
        if self._resume_pending:
            # Подсказка о возобновлении важнее сводки — пользователь сразу
            # видит, что ▶ продолжит с сохранённого места (v1.3.29)
            self._ui_set_status(self._resume_hint_text())
        else:
            self._ui_set_status(base_status)

    def t(self, key, *args):
        s = I18N.get(self.lang, I18N["ru"]).get(key, key)
        if args:
            return s.format(*args)
        return s

    def _ui(self, func):
        """Выполняет функцию в главном потоке GUI (thread-safe через очередь).
        Вызовы Tk/Tkinter из worker-потоков на некоторых сборках Tcl зависают или
        падают — поэтому всё идёт через очередь, которую разгребает главный поток."""
        self._ui_queue.put(func)

    def _pump_ui_queue(self):
        """Разгребает очередь UI-задач в главном потоке.
        Адаптивный интервал: после полезной работы проверяем через 50 мс,
        при пустой очереди — через 150 мс. В простое CPU почти не тратится,
        но задержка любого события не превышает 150 мс."""
        did_work = False
        try:
            while True:
                func = self._ui_queue.get_nowait()
                did_work = True
                try:
                    func()
                except Exception as e:
                    log_error("UI queue task", e)
        except queue.Empty:
            pass
        try:
            self.root.after(50 if did_work else 150, self._pump_ui_queue)
        except Exception:
            pass  # окно уже уничтожено

    def _ui_set_status(self, text):
        self._ui(lambda: self.status_label.configure(text=text))

    def _ui_show_error(self, title, msg):
        self._ui(lambda: messagebox.showerror(title, msg))

    def _ui_show_warning(self, title, msg):
        self._ui(lambda: messagebox.showwarning(title, msg))

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=COLORS["bg_secondary"], foreground=COLORS["fg"],
                       fieldbackground=COLORS["bg_tertiary"], bordercolor=COLORS["border"])
        style.configure("Custom.Treeview", background=COLORS["bg_secondary"], foreground=COLORS["fg"],
                       fieldbackground=COLORS["bg_secondary"], rowheight=34, borderwidth=0)
        style.configure("Custom.Treeview.Heading", background=COLORS["bg_tertiary"], foreground=COLORS["fg"],
                       font=ui_font(9, "bold"), borderwidth=0)
        style.map("Custom.Treeview", background=[("selected", COLORS["selection"])],
                  foreground=[("selected", COLORS["selection_fg"])])
        style.configure("Custom.Vertical.TScrollbar", background=COLORS["bg_tertiary"],
                       troughcolor=COLORS["bg_secondary"], borderwidth=0, arrowsize=12)
        style.configure("Custom.TCombobox", fieldbackground=COLORS["bg_tertiary"],
                       background=COLORS["bg_tertiary"], foreground=COLORS["fg"], arrowcolor=COLORS["fg"])
        style.map("Custom.TCombobox", fieldbackground=[("readonly", COLORS["bg_tertiary"])],
                  selectbackground=[("readonly", COLORS["selection"])])
        style.configure("Custom.TNotebook", background=COLORS["bg"], tabmargins=[2, 5, 2, 0])
        style.configure("Custom.TNotebook.Tab", background=COLORS["bg_tertiary"], foreground=COLORS["fg"],
                        font=ui_font(10), padding=[12, 5])
        style.map("Custom.TNotebook.Tab", background=[("selected", COLORS["accent"])],
                  foreground=[("selected", COLORS["accent_fg"])], expand=[("selected", [1, 1, 1, 0])])
        # v1.4.13: страницы вкладок — ttk-фреймы: без обоев фон = цвет темы,
        # с обоями стиль "Img.TFrame" (image-элемент — картинка видна во всех
        # внутренних отступах страницы). Перекрашивается здесь же при каждой теме.
        style.configure("Bg.TFrame", background=COLORS["bg"])

    # ============================================================
    # ТЕМЫ ИНТЕРФЕЙСА — живое переключение без рестарта (config -> ui.theme)
    # Палитры лежат в themes.py; COLORS мутируется, виджеты перенастраиваются
    # по реестру ролей. Ноль картинок, ноль таймеров — на low-end бесплатно.
    # ============================================================
    def _reg(self, widget, **spec):
        """Регистрирует виджет: spec = {опция Tk: роль палитры}.
        При смене темы перенастраивается; закрытые диалоги выкидываются из реестра."""
        widget._theme_spec = spec
        self._themed.append((widget, spec))
        return widget

    def _apply_theme_pass(self, registry):
        """Перенастраивает живые виджеты реестра под текущую палитру."""
        alive = []
        for w, spec in registry:
            try:
                if not w.winfo_exists():
                    continue
                w.configure(**{k: COLORS[role] for k, role in spec.items()})
                alive.append((w, spec))
            except tk.TclError:
                continue  # виджет уничтожен или опция не применима
            except Exception as e:
                log_error("Theme pass", e)
        return alive

    def _theme_name(self, key):
        return self.t(f"theme_{key}")

    # ============================================================
    # ОБОИ ФОНА (v1.4.13): картинка в ttk-image-элементе страниц вкладок —
    # видна во всех внутренних отступах страниц; «просвечивание панелей»
    # подмешивает средний цвет картинки в фоновые роли палитры (текст
    # и акценты не трогаются — читабельность сохраняется). Тк-фреймы не умеют
    # настоящую прозрачность — честная альтернатива: панельные цвета
    # вычисляются от картинки, а реальные пиксели видны в отступах.
    # Tk 9 не умеет element_modify/element_delete — элемент пересоздаётся
    # с новым именем (lred.bgN), layout переключается на свежий; прежние
    # элементы остаются неиспользуемыми (стоимость — запись в стиле).
    # ============================================================
    def _wp_effective_path(self):
        """v1.4.15: какой файл рисовать на обоях. Авто-режим «Фон из обложки»
        имеет приоритет, если обложка уже готова; иначе пользовательская
        картинка (или пусто — обоев нет)."""
        wp = getattr(self, "_wp", None)
        if wp and wp.get("auto"):
            ap = wp.get("auto_path") or ""
            if ap and os.path.exists(ap):
                return ap
        return (wp.get("path") if wp else "") or ""

    def _wallpaper_integrate(self, retint=True):
        """Синхронизирует обои с состоянием self._wp и текущей палитрой.
        retint=True — палитра только что восстановлена apply_theme(), можно
        подмешивать средний цвет; False — COLORS уже подмешан (ресайз)."""
        wp = getattr(self, "_wp", None)
        if wp is None:
            return
        style = ttk.Style()
        path = self._wp_effective_path()
        active = bool(path) and os.path.exists(path)
        if not active:
            self._wp_photo = None
            self._wp_key = None
            self._wp_avg = None
            style.configure("Bg.TFrame", background=COLORS["bg"])
            for f in getattr(self, "_tabs", {}).values():
                try:
                    f.configure(style="Bg.TFrame")
                except tk.TclError:
                    pass
            return
        # размер: до первого <Configure> winfo_width отдаёт 1 — рисуем 900x600,
        # реальный размер придёт с дебаунсом ресайза
        w = self.root.winfo_width() or 0
        h = self.root.winfo_height() or 0
        if w < 120 or h < 120:
            w, h = 900, 600
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = 0
        rkey = (path, mtime, w, h, wp["dim"], COLORS["bg"], wp["mode"])
        if rkey != self._wp_key or self._wp_photo is None:
            img = WP.render(path, w, h, wp["dim"], COLORS["bg"], wp["mode"])
            if img is None:
                # картинка пропала/битая — честно откатываемся на цвет темы
                log_error("wallpaper: render failed for " + path)
                self._wp["path"] = ""
                self._wallpaper_fallback_status()
                self._wallpaper_integrate(retint=False)
                return
            from PIL import ImageTk  # локально: ImageTk нужен только здесь
            photo = ImageTk.PhotoImage(img, master=self.root)
            self._wp_n = getattr(self, "_wp_n", 0) + 1
            ename = f"lred.bg{self._wp_n}"
            try:
                style.element_create(ename, "image", photo, sticky="nsew")
                style.layout("Img.TFrame", [(ename, {"sticky": "nsew"})])
            except tk.TclError as e:
                log_error("wallpaper: element_create failed", e)
                self._wp["path"] = ""
                self._wallpaper_fallback_status()
                self._wallpaper_integrate(retint=False)
                return
            self._wp_photo = photo   # GC: пока жива ссылка, живо Tcl-изображение
            self._wp_element = ename
            self._wp_key = rkey
            self._wp_avg = WP.average_hex(path)
        for f in getattr(self, "_tabs", {}).values():
            try:
                f.configure(style="Img.TFrame")
            except tk.TclError:
                pass
        if retint:
            t = WP.clamp_tint(wp.get("tint") or 0) / 100.0
            if t > 0 and self._wp_avg:
                for role in WP.TINT_ROLES:
                    COLORS[role] = WP.mix_hex(COLORS[role], self._wp_avg, t)

    def _wallpaper_fallback_status(self):
        lbl = getattr(self, "status_label", None)
        if lbl is not None and lbl.winfo_exists():
            self._ui_set_status(self.t("wp_open_err"))

    def _on_root_configure(self, event):
        """Дебаунс перерендера обоев при ресайзе окна (150 мс после тишины)."""
        if event.widget is not self.root:
            return
        wp = getattr(self, "_wp", None)
        if not wp or not self._wp_effective_path():
            return
        key = (event.width, event.height)
        if getattr(self, "_wp_size_key", None) == key:
            return
        self._wp_size_key = key
        if self._wp_job:
            try:
                self.root.after_cancel(self._wp_job)
            except Exception:
                pass
        self._wp_job = self.root.after(150, self._wp_resize_now)

    def _wp_resize_now(self):
        self._wp_job = None
        try:
            self._wallpaper_integrate(retint=False)
        except Exception as e:
            log_error("wallpaper resize", e)

    def _set_theme(self, key, save=True):
        """Переключает тему на лету. save=False — предпросмотр из окна настроек."""
        if not is_valid_theme(key):
            return False
        self.theme_key = key
        apply_theme(key)
        # v1.4.13: обои — подмес среднего цвета картинки в «фоновые» роли
        # (просвечивание панелей) ДО _setup_styles/реестра, чтобы всё
        # перекрасилось уже подмешанными цветами; затем стиль страниц.
        self._wallpaper_integrate(retint=True)
        self._setup_styles()
        self._themed = self._apply_theme_pass(self._themed)
        if self._dialog_themed:
            self._dialog_themed = self._apply_theme_pass(self._dialog_themed)
        # Особые виджеты вне реестра
        self.progress_bar.set_colors(COLORS["progress_bg"], COLORS["progress_fill"])
        for tree in (self.tree, self.fav_tree, self.rec_tree):
            tree.tag_configure("playing", foreground=COLORS["accent"])
            tree.tag_configure("even", background=COLORS["zebra"])
            tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self._update_lang_buttons()
        self._set_source_badge(*self._badge_state)
        self._on_source_change()  # бренд-цвет рамки поля поиска не зависит от темы
        if not self._cover_is_real:
            self._set_default_cover()  # заглушка обложки перекрашивается
        if self._lyrics_open and self.lyrics_panel is not None:
            try:
                self.lyrics_panel.refresh_theme()
            except tk.TclError:
                pass
        if self.search_var.get() == self._last_placeholder:
            self.search_entry.configure(fg=COLORS["fg_secondary"])
        if save:
            self.config.setdefault("ui", {})["theme"] = key
            save_config(self.config)
            log_info(f"Theme: {key}")
            self._ui_set_status(self.t("theme_changed", self._theme_name(key)))
        # Рамки/подписи открытых контролов выбора тем (галерея, чипы настроек)
        for hook in list(self._theme_ui_hooks):
            try:
                hook()
            except tk.TclError:
                pass
        return True

    def _cycle_theme(self):
        """Следующая тема по кругу — кнопка 🎨 в шапке и Ctrl+T."""
        nxt = next_theme(self.theme_key)
        self._set_theme(nxt, save=True)

    def _hotkey_next_theme(self, event=None):
        # v1.3.30-фикс: guard от полей ввода — Ctrl+T в Entry переставлял
        # два символа (класс-биндинг) и затем менял тему. Фокус на окне/кнопке
        # тему менять не мешает — guard только для набора текста.
        if is_typing(self.root.focus_get()):
            return None
        self._cycle_theme()
        return "break"

    def _hotkey_focus_search(self, event=None):
        self.search_entry.focus_set()
        return "break"

    # Русская (и родственные кириллические) раскладка: keysym буквы и символ
    # на клавише латинской буквы. ЙЦУКЕН-позиции: T->е, F->а, L->л;
    # с Shift/CapsLock — заглавные. Сверка идёт и по keysym, и по event.char:
    # Windows/Linux Tk называют кириллические keysym'ы одинаково, но char
    # подстраховывает, если keysym-имя вдруг другое.
    CTRL_KEYSYM_ALIASES = {
        "Cyrillic_ie": "t", "Cyrillic_IE": "t",
        "Cyrillic_a": "f", "Cyrillic_A": "f",
        "Cyrillic_el": "l", "Cyrillic_EL": "l",
    }
    CTRL_CHAR_ALIASES = {"е": "t", "Е": "t", "а": "f", "А": "f", "л": "l", "Л": "l"}
    CTRL_LETTER_ACTIONS = {
        "t": "_hotkey_next_theme",
        "f": "_hotkey_focus_search",
        "l": "_hotkey_toggle_lyrics",
    }

    def _hotkey_ctrl_any(self, event=None):
        """Generic Ctrl+клавиша (v1.3.37): dispatch РУ-раскладки на латинские
        хоткеи. Вызывается ТОЛЬКО для комбинаций без специфичного биндинга —
        Ctrl+Right/1..4/T и т.п. не доходят сюда, двойного срабатывания нет.
        В полях ввода не перехватываем (Ctrl+а = выделить всё в Entry)."""
        ks = getattr(event, "keysym", "") or ""
        latin = self.CTRL_KEYSYM_ALIASES.get(ks)
        if not latin:
            ch = getattr(event, "char", "") or ""
            latin = self.CTRL_CHAR_ALIASES.get(ch)
        if not latin:
            return None
        if is_typing(self.root.focus_get()):
            return None
        handler = getattr(self, self.CTRL_LETTER_ACTIONS[latin], None)
        if handler:
            handler()
            return "break"
        return None

    # ============================================================
    # ГАЛЕРЕЯ ТЕМ — визуальный выбор вместо слепого перебора.
    # Каждая карточка рисуется ЦВЕТАМИ СВОЕЙ темы (мини-макет: заголовок,
    # бейджи источников, прогресс-бар), поэтому карточки не перекрашиваются
    # при предпросмотре — меняется только рамка выбранной. Клик — живой
    # предпросмотр, двойной клик — применить. Ноль картинок — low-end ок.
    # ============================================================
    @staticmethod
    def _bind_tree(widget, seq, handler):
        """Вешает обработчик на виджет и всех потомков (иначе дети съедают клик)."""
        try:
            widget.bind(seq, handler)
        except tk.TclError:
            return
        for ch in widget.winfo_children():
            LRed._bind_tree(ch, seq, handler)

    def _theme_preview(self, key):
        """Живой предпросмотр из галереи/чипов: применяется на лету, конфиг не трогает."""
        if self._set_theme(key, save=False):
            self._ui_set_status(self.t("theme_changed", self._theme_name(key)))

    def _open_theme_picker(self):
        # окно уже открыто — просто поднимаем поверх, а не плодим копии
        win = getattr(self, "_theme_win", None)
        if win is not None:
            try:
                if win.winfo_exists():
                    win.deiconify()
                    win.lift()
                    win.focus_force()
                    return
            except tk.TclError:
                self._theme_win = None

        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w
        win = tk.Toplevel(self.root)
        self._theme_win = win
        win.title(self.t("theme_picker_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.resizable(False, False)
        theme_before = self.theme_key
        self._picker_done = False

        dlg(tk.Label(win, text=self.t("theme_picker_title"), bg=COLORS["bg"], fg=COLORS["accent"],
                     font=ui_font(11, "bold"), anchor="w"),
            bg="bg", fg="accent").pack(fill="x", padx=16, pady=(12, 2))

        # v1.4.14: галерея в прокручиваемом холсте (колёсико + полоса): 15
        # карточек в 4 колонки не влезали в высоту на низких экранах — нижний
        # ряд (где жила «Своя») был «обрубком» и её не находили.
        holder = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        holder.pack(fill="both", expand=False, padx=12, pady=(2, 4))
        try:
            _canvas_h = min(430, max(240, win.winfo_screenheight() - 360))
        except Exception:
            _canvas_h = 430
        canvas = tk.Canvas(holder, bg=COLORS["bg"], highlightthickness=0, bd=0,
                           height=_canvas_h)
        canvas.pack(side=tk.LEFT, fill="both", expand=True)
        sb = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        sb.pack(side=tk.RIGHT, fill="y")
        canvas.configure(yscrollcommand=sb.set)
        grid = dlg(tk.Frame(canvas, bg=COLORS["bg"]), bg="bg")
        canvas.create_window((0, 0), window=grid, anchor="nw", tags="inner")
        grid.bind("<Configure>",
                  lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        cards = {}
        # v1.4.11: тем 14 — галерея в 4 колонки (было 3×3); при малом числе — 3
        _cols = 3 if len(THEME_ORDER) <= 9 else 4

        def _pal_of(key):
            """Палитра карточки: встроенная тема или собранная «Своя» (заглушка, если пусто)."""
            if key in THEMES:
                return THEMES[key]
            return dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else dict(CUSTOM_PLACEHOLDER)

        def _make_card(idx, pal, key):
            r, c = divmod(idx, _cols)
            cell = tk.Frame(grid, bg=COLORS["bg"])
            cell.grid(row=r, column=c, padx=6, pady=6)
            card = tk.Frame(cell, bg=pal["bg"], width=156, height=96, cursor="hand2",
                            highlightthickness=2, highlightbackground=pal["border"],
                            highlightcolor=pal["border"])
            card.pack()
            card.pack_propagate(False)
            top = tk.Frame(card, bg=pal["bg"])
            top.pack(fill="x", padx=8, pady=(7, 0))
            tk.Label(top, text="Aa ♪", bg=pal["bg"], fg=pal["fg"],
                     font=ui_font(11, "bold")).pack(side=tk.LEFT)
            badges = tk.Frame(top, bg=pal["bg"])
            badges.pack(side=tk.RIGHT)
            for color in (pal["accent_dz"], pal["accent_bc"], pal["accent_it"]):
                tk.Frame(badges, bg=color, width=14, height=8).pack(side=tk.LEFT, padx=(3, 0))
            pb = tk.Frame(card, bg=pal["progress_bg"], height=6)
            pb.pack(fill="x", padx=8, pady=(6, 0))
            pb.pack_propagate(False)
            tk.Frame(pb, bg=pal["progress_fill"], width=90, height=6).pack(side=tk.LEFT)
            tk.Label(card, text=self._theme_name(key), bg=pal["bg"], fg=pal["fg_secondary"],
                     font=ui_font(8)).pack(side=tk.BOTTOM, anchor="w", padx=8, pady=(0, 5))
            cards[key] = card

        # v1.4.14: карточка «Своя» — ПЕРВАЯ, левый верхний угол (была 15-й внизу
        # галереи и не была видна без прокрутки). Вне THEME_ORDER — цикл Ctrl+T
        # из 14 тем не меняется. Пусто -> заглушка и клик открывает редактор;
        # собрано -> клик предпросмотр, двойной — применить.
        _order = [CUSTOM_KEY] + list(THEME_ORDER)
        for i, key in enumerate(_order):
            _make_card(i, _pal_of(key), key)

        def _wheel(e):
            delta = getattr(e, "delta", 0) or 0
            if getattr(e, "num", None) == 4 or delta > 0:
                canvas.yview_scroll(-2, "units")
            elif getattr(e, "num", None) == 5 or delta < 0:
                canvas.yview_scroll(2, "units")
            return "break"
        for _seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            canvas.bind(_seq, _wheel, add="+")
            LRed._bind_tree(grid, _seq, _wheel)

        def _on_card(key, dbl=False):
            def handler(_e):
                if key == CUSTOM_KEY and not CUSTOM_PALETTE:
                    # ещё не собрана — клик/двойной открывают редактор, не предпросмотр
                    self._open_custom_theme_editor()
                    return "break"
                if dbl:
                    if self.theme_key != key:
                        self._theme_preview(key)
                    _apply_close()
                else:
                    self._theme_preview(key)
                return "break"
            return handler

        for key, card in cards.items():
            LRed._bind_tree(card, "<Button-1>", _on_card(key))
            LRed._bind_tree(card, "<Double-Button-1>", _on_card(key, dbl=True))

        def _rings():
            for k, card in cards.items():
                if k == self.theme_key:
                    ring = _pal_of(k)["accent"] if k == CUSTOM_KEY else COLORS["fg"]
                elif k == CUSTOM_KEY:
                    ring = _pal_of(k)["accent"]     # заметность «Своей» (v1.4.14)
                else:
                    ring = _pal_of(k)["border"]
                card.configure(highlightbackground=ring, highlightcolor=ring)
        self._theme_ui_hooks.append(_rings)
        _rings()

        def _apply_close():
            self._picker_done = True
            if self.theme_key != theme_before:
                self._set_theme(self.theme_key, save=True)
            win.destroy()

        def _cancel_close():
            self._picker_done = True
            if self.theme_key != theme_before:
                self._set_theme(theme_before, save=False)
            win.destroy()

        self._picker_apply = _apply_close      # двойной клик / кнопка «Сохранить»
        self._picker_cancel = _cancel_close    # Esc / крестик / «Отмена»

        def _destroyed(e=None):
            if e is not None and e.widget is not win:
                return
            if _rings in self._theme_ui_hooks:
                self._theme_ui_hooks.remove(_rings)
            self._dialog_themed = []
            self._theme_win = None
            if not self._picker_done and self.theme_key != theme_before:
                self._set_theme(theme_before, save=False)

        win.bind("<Destroy>", _destroyed)
        win.protocol("WM_DELETE_WINDOW", _cancel_close)
        win.bind("<Escape>", lambda _e: _cancel_close())

        dlg(tk.Label(win, text=self.t("theme_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(8), anchor="w"),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16)
        btns = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        btns.pack(fill="x", padx=16, pady=(8, 12))
        dlg(tk.Button(btns, text=self.t("set_save"), command=_apply_close,
                      bg=COLORS["accent"], fg=COLORS["accent_fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9, "bold"), padx=14, pady=4),
            bg="accent", fg="accent_fg").pack(side=tk.RIGHT)
        dlg(tk.Button(btns, text=self.t("set_cancel"), command=_cancel_close,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=14, pady=4),
            bg="btn_bg", fg="fg").pack(side=tk.RIGHT, padx=(0, 8))

        # Центрируем галерею над главным окном
        win.update_idletasks()
        try:
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - w) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - h) // 3)
            win.geometry(f"+{x}+{y}")
        except Exception:
            pass

    # ============================================================
    # РЕДАКТОР «СВОЯ ТЕМА И ФОН» (v1.4.13): сборка палитры из базовой темы
    # (свотчи по группам + живой предпросмотр) и настройка фоновой картинки
    # (файл/режим/затемнение/просвечивание панелей). «Сохранить» пишет
    # config.ui.custom_theme + ui.wallpaper и включает ключ "custom";
    # «Отмена» возвращает тему/палитру/обои, которые были до окна.
    # ============================================================
    def _open_custom_theme_editor(self, host=None):
        # h = хост окна: App (по умолчанию) или адаптер мастера
        # (_EditorHost в wizard.py, v1.4.14: редактор открывается и
        # из мастера первого запуска — свои окно/конфиг/перекраска).
        _host = host or self
        # окно уже открыто — поднимаем поверх
        old = getattr(_host, "_cust_win", None)
        if old is not None:
            try:
                if old.winfo_exists():
                    old.deiconify(); old.lift(); old.focus_force()
                    return
            except tk.TclError:
                _host._cust_win = None

        _host._dialog_themed = []
        dlg = lambda w, **spec: _host._dialog_themed.append((w, spec)) or w
        win = tk.Toplevel(_host.root)
        _host._cust_win = win
        win.title(_host.t("cust_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(_host.root)
        win.resizable(False, False)

        # что было до окна — для честной «Отмены»
        _pal_before = dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else None
        _wp_before = dict(_host._wp)
        _theme_before = _host.theme_key
        _cust_done = [False]

        # рабочее состояние редактора: база и палитра (полный dict из 24 ключей)
        base = _host.config.get("ui", {}).get("custom_theme", {}) or {}
        base = base.get("base") if base.get("base") in THEMES else \
            (_host.theme_key if _host.theme_key in THEMES else "dark")
        pal = dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else dict(THEMES[base])
        _host._cust_edit_pal = pal

        dlg(tk.Label(win, text=_host.t("cust_title"), bg=COLORS["bg"], fg=COLORS["accent"],
                     font=ui_font(11, "bold"), anchor="w"),
            bg="bg", fg="accent").pack(fill="x", padx=16, pady=(12, 2))

        # ===== база =====
        base_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        base_row.pack(fill="x", padx=16, pady=(4, 0))
        dlg(tk.Label(base_row, text=_host.t("cust_base"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(9)),
            bg="bg", fg="fg_secondary").pack(side=tk.LEFT)
        base_var = tk.StringVar(value=_host._theme_name(base))
        base_combo = ttk.Combobox(base_row, textvariable=base_var, width=16, state="readonly",
                                  values=[_host._theme_name(k) for k in THEME_ORDER],
                                  font=ui_font(9), style="Custom.TCombobox")
        base_combo.pack(side=tk.LEFT, padx=(6, 6))

        def _base_from_lbl(lbl):
            for k in THEME_ORDER:
                if _host._theme_name(k) == lbl:
                    return k
            return "dark"

        def _swatch_fg(hex_color):
            """Текст свотча читается на любом фоне: светлый/тёмный по яркости."""
            r, g, b = WP.hex_rgb(hex_color)
            return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else "#ffffff"

        def _refresh_swatches():
            for key, btn in swatches.items():
                btn.configure(bg=pal[key], fg=_swatch_fg(pal[key]))

        def _take_base(_e=None):
            k = _base_from_lbl(base_var.get())
            pal.update(dict(THEMES[k]))
            _refresh_swatches()
            _refresh_quick()
            _refresh_warn()
            _preview()

        base_combo.bind("<<ComboboxSelected>>", _take_base)
        dlg(tk.Button(base_row, text=_host.t("cust_take_base"), command=_take_base,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=10, pady=3),
            bg="btn_bg", fg="fg").pack(side=tk.LEFT)

        # ===== v1.4.18: БЫСТРО — три цвета =====
        # Простой режим: фон / текст / акцент, остальную палитру выводит
        # derive_simple_palette (themes.py). Подробные 24 свотча — под
        # тумблером «Показать все 24 цвета» (по умолчанию скрыты: окно
        # компактнее, а «своя тема» занимает три клика, а не двадцать четыре).
        quick_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        quick_row.pack(fill="x", padx=16, pady=(10, 0))
        dlg(tk.Label(quick_row, text=_host.t("cust_quick"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(9, "bold")),
            bg="bg", fg="fg_secondary").pack(anchor="w")
        dlg(tk.Label(quick_row, text=_host.t("cust_quick_hint"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(8), anchor="w"),
            bg="bg", fg="fg_secondary").pack(anchor="w")
        qbtns = dlg(tk.Frame(quick_row, bg=COLORS["bg"]), bg="bg")
        qbtns.pack(anchor="w", pady=(3, 0))
        quick_swatches = {}
        _QKEYS = (("bg", "cust_q_bg"), ("fg", "cust_q_fg"), ("accent", "cust_q_accent"))

        def _quick_pick(qkey):
            def handler():
                from tkinter import colorchooser
                res = colorchooser.askcolor(
                    color=pal[qkey], parent=win,
                    title=f"{_host.t('cust_quick')}: {_host.t('cust_q_' + qkey)}")
                if not res or not res[1]:
                    return
                trio = {"bg": pal["bg"], "fg": pal["fg"], "accent": pal["accent"]}
                trio[qkey] = str(res[1]).lower()
                pal.update(derive_simple_palette(trio["bg"], trio["fg"], trio["accent"]))
                _refresh_swatches()
                _refresh_quick()
                _refresh_warn()
                _preview()
            return handler

        for _qkey, _lbl in _QKEYS:
            _qb = tk.Button(qbtns, text=_host.t(_lbl), bg=pal[_qkey],
                            fg=_swatch_fg(pal[_qkey]), relief=tk.FLAT, cursor="hand2",
                            font=ui_font(9, "bold"), width=10, padx=4, pady=6,
                            command=_quick_pick(_qkey))
            _qb.pack(side=tk.LEFT, padx=(0, 8))
            quick_swatches[_qkey] = _qb

        def _refresh_quick():
            for _qkey, _qb in quick_swatches.items():
                _qb.configure(bg=pal[_qkey], fg=_swatch_fg(pal[_qkey]))

        # тумблер подробных свотчей (по умолчанию скрыты)
        adv_var = tk.BooleanVar(value=False)

        def _toggle_adv():
            if adv_var.get():
                grid.pack(fill="x", pady=(6, 0))
            else:
                grid.pack_forget()

        dlg(tk.Checkbutton(win, text=_host.t("cust_advanced"), variable=adv_var,
                           command=_toggle_adv, bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                           selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                           activeforeground=COLORS["fg"], highlightthickness=0,
                           font=ui_font(8), anchor="w"),
            bg="bg", fg="fg_secondary", selectcolor="bg_tertiary",
            activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=(8, 0))
        adv_holder = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        adv_holder.pack(fill="x", padx=16)

        # ===== свотчи по группам (подробный режим) =====
        # v1.4.18: сетка живёт в adv_holder и НЕ упакована — подробные
        # свотчи скрыты до включения тумблера «Показать все 24 цвета»
        grid = dlg(tk.Frame(adv_holder, bg=COLORS["bg"]), bg="bg")
        swatches = {}

        def _pick(key):
            def handler():
                from tkinter import colorchooser
                res = colorchooser.askcolor(color=pal[key], parent=win,
                                            title=f"{_host._theme_name(CUSTOM_KEY)}: {key}")
                if not res or not res[1]:
                    return
                pal[key] = str(res[1]).lower()
                _refresh_swatches()
                _refresh_quick()
                _refresh_warn()
                _preview()
            return handler

        for gi, (gkey, keys) in enumerate(CUSTOM_GROUPS):
            r, c = divmod(gi, 2)
            gframe = dlg(tk.LabelFrame(grid, text=_host.t(gkey), bg=COLORS["bg_secondary"],
                                       fg=COLORS["fg_secondary"], font=ui_font(9)),
                         bg="bg_secondary", fg="fg_secondary")
            gframe.grid(row=r, column=c, padx=(0, 8), pady=(0, 6), sticky="nsew")
            for ii, key in enumerate(keys):
                rr, cc = divmod(ii, 2)
                btn = tk.Button(gframe, text=key, bg=pal[key], fg="#ffffff",
                                relief=tk.FLAT, cursor="hand2", font=ui_font(8),
                                width=12, padx=2, pady=3, command=_pick(key))
                btn.grid(row=rr, column=cc, padx=3, pady=3)
                swatches[key] = btn

        warn_lbl = dlg(tk.Label(win, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                font=ui_font(8), anchor="w", wraplength=560, justify="left"),
                       bg="bg", fg="fg_secondary")
        warn_lbl.pack(fill="x", padx=16, pady=(4, 0))

        def _refresh_warn():
            probs = validate_theme(pal)
            if probs:
                warn_lbl.configure(text=_host.t("cust_contrast_warn", "; ".join(probs[:3])),
                                   fg=COLORS["accent_yt"])
            else:
                warn_lbl.configure(text=_host.t("cust_contrast_ok"), fg=COLORS["fg_secondary"])

        # ===== фоновая картинка =====
        wp_lbl_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        wp_lbl_row.pack(fill="x", padx=16, pady=(8, 0))
        dlg(tk.Label(wp_lbl_row, text=_host.t("cust_wallpaper"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(9)),
            bg="bg", fg="fg_secondary").pack(anchor="w")
        wp_path_lbl = dlg(tk.Label(wp_lbl_row, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                                   font=ui_font(8), anchor="w"),
                          bg="bg", fg="fg")
        wp_path_lbl.pack(anchor="w", padx=(8, 0))

        def _refresh_wp_lbl():
            # v1.4.15: в авто-режиме честно показываем, что рисует обложка трека
            if _host._wp.get("auto") and _host._wp.get("auto_path"):
                name = _host.t("wp_auto_active")
            else:
                name = os.path.basename(_host._wp.get("path") or "") or _host.t("cust_wp_none")
            wp_path_lbl.configure(text=name)

        def _preview():
            """Живой предпросмотр: палитра в CUSTOM_PALETTE + обои из _host._wp."""
            set_custom_palette(pal)
            _host._set_theme(CUSTOM_KEY, save=False)

        def _choose_img():
            p = filedialog.askopenfilename(
                parent=win, title=_host.t("cust_wallpaper"),
                filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"),
                           ("All files", "*.*")])
            if not p:
                return
            dest = WP.normalize_import(p, str(APP_DIR / "backgrounds"))
            if not dest:
                _host._ui_set_status(_host.t("wp_open_err"))
                return
            _host._wp["path"] = dest
            _refresh_wp_lbl()
            _preview()

        def _clear_img():
            _host._wp["path"] = ""
            _refresh_wp_lbl()
            _preview()

        wp_btns = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        wp_btns.pack(anchor="w", padx=16, pady=(4, 0))
        dlg(tk.Button(wp_btns, text=_host.t("cust_wp_choose"), command=_choose_img,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=10, pady=3),
            bg="btn_bg", fg="fg").pack(side=tk.LEFT)
        dlg(tk.Button(wp_btns, text=_host.t("cust_wp_clear"), command=_clear_img,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=10, pady=3),
            bg="btn_bg", fg="fg").pack(side=tk.LEFT, padx=(6, 0))
        dlg(tk.Label(wp_btns, text=_host.t("cust_wp_mode"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(9)),
            bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(12, 4))
        wp_mode_var = tk.StringVar(value=_host.t(f"wp_{_host._wp.get('mode') or 'cover'}"))
        wp_mode = ttk.Combobox(wp_btns, textvariable=wp_mode_var, width=10, state="readonly",
                               values=[_host.t("wp_cover"), _host.t("wp_tile"), _host.t("wp_center")],
                               font=ui_font(9), style="Custom.TCombobox")
        wp_mode.pack(side=tk.LEFT)

        _MODE_BY_LBL = {_host.t("wp_cover"): "cover", _host.t("wp_tile"): "tile",
                        _host.t("wp_center"): "center"}

        def _wp_mode_change(_e=None):
            _host._wp["mode"] = _MODE_BY_LBL.get(wp_mode_var.get(), "cover")
            _preview()

        wp_mode.bind("<<ComboboxSelected>>", _wp_mode_change)

        # v1.4.15: «Фон из обложки трека» — обои автоматически меняются под
        # обложку играющего трека (локальные файлы: встроенная обложка через
        # WP.extract_cover, стримы: artwork_url из кэша обложек). Выключено —
        # пользовательская картинка возвращается немедленно.
        wp_auto_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        wp_auto_row.pack(fill="x", padx=16, pady=(6, 0))
        wp_auto_var = tk.BooleanVar(value=bool(_host._wp.get("auto")))

        def _wp_auto_toggle():
            on = bool(wp_auto_var.get())
            _host._wp["auto"] = on
            if not on:
                _host._wp["auto_path"] = ""
                _refresh_wp_lbl()
                _preview()
            else:
                _refresh_wp_lbl()
                _host._wallpaper_auto_apply(_host.player.current_track or {})
                _preview()

        dlg(tk.Checkbutton(wp_auto_row, text=_host.t("wp_auto"), variable=wp_auto_var,
                           command=_wp_auto_toggle, bg=COLORS["bg"], fg=COLORS["fg"],
                           selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                           activeforeground=COLORS["fg"], highlightthickness=0,
                           font=ui_font(9), anchor="w"),
            bg="bg", fg="fg", selectcolor="bg_tertiary",
            activebackground="bg", activeforeground="fg").pack(fill="x")
        dlg(tk.Label(wp_auto_row, text=_host.t("wp_auto_hint"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(8), anchor="w",
                     wraplength=430, justify=tk.LEFT),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=(20, 0))

        # затемнение (0..80) и просвечивание панелей (0..60)
        def _scale_row(label_key, value, maxv, apply):
            row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
            row.pack(fill="x", padx=16, pady=(2, 0))
            dlg(tk.Label(row, text=f"{_host.t(label_key)} {value}%", bg=COLORS["bg"],
                         fg=COLORS["fg_secondary"], font=ui_font(9)),
                bg="bg", fg="fg_secondary").pack(side=tk.LEFT)
            val_lbl = row.winfo_children()[-1]

            def on_move(v):
                apply(int(float(v)))
                val_lbl.configure(text=f"{_host.t(label_key)} {int(float(v))}%")

            s = ttk.Scale(row, from_=0, to=maxv, value=value, command=on_move, length=200)
            s.pack(side=tk.LEFT, padx=(8, 0))
            return val_lbl

        def _set_dim(v):
            _host._wp["dim"] = WP.clamp_dim(v)
            _preview()

        def _set_tint(v):
            _host._wp["tint"] = WP.clamp_tint(v)
            _preview()

        _scale_row("cust_wp_dim", _host._wp.get("dim", 40), WP.MAX_DIM_PCT, _set_dim)
        _scale_row("cust_wp_tint", _host._wp.get("tint", 0), WP.MAX_TINT, _set_tint)
        _refresh_wp_lbl()
        _refresh_warn()

        # ===== Сохранить / Отмена =====
        btns = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        btns.pack(fill="x", padx=16, pady=(10, 12))

        def _save():
            _cust_done[0] = True
            ok, probs = set_custom_palette(pal)
            if not ok:  # теоретически недостижимо: свотчи держат hex всех ключей
                _host._ui_set_status(_host.t("wp_bad_theme_cfg"))
                return
            _host.config.setdefault("ui", {})["custom_theme"] = {
                "palette": dict(CUSTOM_PALETTE), "base": _base_from_lbl(base_var.get())}
            _host.config.setdefault("ui", {})["wallpaper"] = dict(_host._wp)
            if probs:
                log_error("custom theme saved with contrast warnings: " + "; ".join(probs[:4]))
            _host._set_theme(CUSTOM_KEY, save=True)  # пишет ui.theme + save_config
            _host._ui_set_status(_host.t("cust_saved"))
            win.destroy()

        def _cancel():
            _cust_done[0] = True
            if _pal_before:
                set_custom_palette(_pal_before)
            else:
                clear_custom_palette()
            _host._wp.clear()
            _host._wp.update(_wp_before)
            _host._set_theme(_theme_before, save=False)
            win.destroy()

        dlg(tk.Button(btns, text=_host.t("set_save"), command=_save,
                      bg=COLORS["accent"], fg=COLORS["accent_fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9, "bold"), padx=14, pady=4),
            bg="accent", fg="accent_fg").pack(side=tk.RIGHT)
        dlg(tk.Button(btns, text=_host.t("set_cancel"), command=_cancel,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=14, pady=4),
            bg="btn_bg", fg="fg").pack(side=tk.RIGHT, padx=(0, 8))

        def _destroyed(e=None):
            if e is not None and e.widget is not win:
                return
            _host._cust_win = None
            _host._dialog_themed = []
            if not _cust_done[0]:
                # закрыли крестом/Esc — то же, что «Отмена»
                if _pal_before:
                    set_custom_palette(_pal_before)
                else:
                    clear_custom_palette()
                _host._wp.clear()
                _host._wp.update(_wp_before)
                try:
                    _host._set_theme(_theme_before, save=False)
                except Exception:
                    pass

        win.bind("<Destroy>", _destroyed)
        win.protocol("WM_DELETE_WINDOW", _cancel)
        win.bind("<Escape>", lambda _e: _cancel())

        _refresh_swatches()
        # начальный предпросмотр: показываем редактируемую тему живьём
        _preview()

        win.update_idletasks()
        try:
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = _host.root.winfo_x() + max(0, (_host.root.winfo_width() - w) // 2)
            y = _host.root.winfo_y() + max(0, (_host.root.winfo_height() - h) // 3)
            win.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _build_ui(self):
        lang_bar = self._reg(tk.Frame(self.root, bg=COLORS["bg"], padx=12, pady=4), bg="bg")
        lang_bar.pack(fill=tk.X)

        self.settings_btn = self._make_fa_btn(lang_bar, "", self._open_settings,
                                              icon="settings", isize=17, padx=8, pady=5)
        self.settings_btn.pack(side=tk.LEFT)
        self._add_tooltip(self.settings_btn, "tooltip_settings")

        # Быстрая смена темы — 🎨 открывает галерею карточек с предпросмотром (Ctrl+T — по кругу)
        self.theme_btn = self._make_fa_btn(lang_bar, "", self._open_theme_picker,
                                           icon="theme", isize=17, padx=8, pady=5)
        self.theme_btn.pack(side=tk.LEFT, padx=(6, 0))
        self._add_tooltip(self.theme_btn, "tooltip_theme")

        # Текст песни — 🎤 открывает панель с синхронизированными строками (Ctrl+L)
        self.lyrics_btn = self._make_fa_btn(lang_bar, "", self._toggle_lyrics,
                                            icon="lyrics", isize=17, padx=8, pady=5)
        self.lyrics_btn.pack(side=tk.LEFT, padx=(6, 0))
        self._add_tooltip(self.lyrics_btn, "tooltip_lyrics")

        # Режим интерфейса — 🖼 меню выбора (классический/компактный/мини-плеер, v1.3.31)
        self.layout_btn = self._make_fa_btn(lang_bar, "", self._open_layout_menu,
                                            icon="layout", isize=17, padx=8, pady=5)
        self.layout_btn.pack(side=tk.LEFT, padx=(6, 0))
        self._add_tooltip(self.layout_btn, "tooltip_layout")

        # v1.4.3: флаги — векторные PIL-иконки (последние юникод-эмодзи ушли:
        # без флаг-шрифтов кнопки были пустыми боксами). Активный язык
        # подсвечивается фоном кнопки, состояние читается в _update_lang_buttons.
        self.lang_ru_btn = self._make_fa_btn(lang_bar, "", lambda: self._set_lang("ru"),
                                             icon="flag_ru", isize=18, padx=9, pady=5)
        self.lang_ru_btn.pack(side=tk.RIGHT, padx=(4, 0))

        self.lang_en_btn = self._make_fa_btn(lang_bar, "", lambda: self._set_lang("en"),
                                             icon="flag_us", isize=18, padx=9, pady=5)
        self.lang_en_btn.pack(side=tk.RIGHT, padx=(0, 4))

        self._update_lang_buttons()

        self.notebook = ttk.Notebook(self.root, style="Custom.TNotebook")

        # ===== SEARCH TAB =====
        # Страницы вкладок — дети ROOT, а не notebook (v1.3.32): в видах
        # Spotify/Nuclear notebook не показывается, а активная страница кладётся
        # в контент-слот напрямую — заголовки вкладок скрыты целиком.
        # Страницы вкладок — ttk-фреймы со стилем "Bg.TFrame" (v1.4.13):
        # без обоев фон = цвет темы (перекрашивается через style в _setup_styles),
        # с обоями — стиль переключается на "Img.TFrame" (image-элемент).
        # В реестр _themed НЕ регистрируются (ttk-фрейм не принимает bg=):
        # их перекраска идёт через _setup_styles + _wallpaper_integrate.
        search_tab = ttk.Frame(self.root, style="Bg.TFrame")
        self.notebook.add(search_tab, **self._tab_add_kw("search"))

        top = self._reg(tk.Frame(search_tab, bg=COLORS["bg"], padx=12, pady=10), bg="bg")
        top.pack(fill=tk.X)

        # v1.4.11: «Авто» — первая строка комбобокса: один запрос по ВСЕМ
        # источникам сразу (параллельно, круглосменное слияние). Выбор
        # конкретного источника — как раньше, поиск только в нём.
        self.source_var = tk.StringVar(value="SoundCloud")
        self.source_combo = ttk.Combobox(top, textvariable=self.source_var,
                                         values=[self.t("src_auto_label")] + [name for name, _, _ in SOURCES],
                                         width=12, state="readonly", font=ui_font(10), style="Custom.TCombobox")
        self.source_combo.pack(side=tk.LEFT, padx=(0, 6))
        self.source_combo.bind("<<ComboboxSelected>>", self._on_source_change)

        self.limit_label = self._reg(tk.Label(top, text=self.t("limit"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                    font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.limit_label.pack(side=tk.LEFT, padx=(4, 2))
        self.limit_var = tk.StringVar(value="15")
        self.limit_entry = self._reg(tk.Entry(top, textvariable=self.limit_var, bg=COLORS["bg_tertiary"],
                                    fg=COLORS["fg"], insertbackground=COLORS["fg"], font=ui_font(10),
                                    relief=tk.FLAT, highlightthickness=1, highlightcolor=COLORS["accent"],
                                    highlightbackground=COLORS["border"], width=5, justify=tk.CENTER),
                                    bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border")
        self.limit_entry.pack(side=tk.LEFT, padx=(0, 8), ipady=3)
        self.limit_entry.bind("<Return>", lambda e: self.do_search())

        self.meta_label = self._reg(tk.Label(top, text=self.t("meta"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                   font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.meta_label.pack(side=tk.LEFT, padx=(8, 2))
        self.meta_source_var = tk.StringVar(value=self.t("meta_auto"))
        meta_values = [self.t("meta_auto"), "Deezer", "iTunes", "MusicBrainz", self.t("meta_off")]
        self.meta_combo = ttk.Combobox(top, textvariable=self.meta_source_var,
                                        values=meta_values, width=12,
                                        state="readonly", font=ui_font(9), style="Custom.TCombobox")
        self.meta_combo.pack(side=tk.LEFT, padx=(0, 8))
        self.meta_combo.bind("<<ComboboxSelected>>", self._on_meta_source_change)
        saved_meta = self.config.get("metadata", {}).get("source", "auto")
        meta_map = {"auto": self.t("meta_auto"), "deezer": "Deezer", "itunes": "iTunes",
                    "musicbrainz": "MusicBrainz", "off": self.t("meta_off")}
        self.meta_source_var.set(meta_map.get(saved_meta, self.t("meta_auto")))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search_change)
        self.search_entry = self._reg(tk.Entry(top, textvariable=self.search_var, bg=COLORS["bg_tertiary"],
                                     fg=COLORS["fg"], insertbackground=COLORS["fg"], font=ui_font(11),
                                     relief=tk.FLAT, highlightthickness=1, highlightcolor=COLORS["accent"],
                                     highlightbackground=COLORS["border"]),
                                     bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border")
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)
        self.search_entry.bind("<Return>", lambda e: self.do_search())
        self.search_entry.insert(0, self.t("search_placeholder"))
        self.search_entry.bind("<FocusIn>", lambda e: self._on_search_focus(True))
        self.search_entry.bind("<FocusOut>", lambda e: self._on_search_focus(False))

        self.search_btn = self._make_fa_btn(top, "", self.do_search, icon="search", isize=18, padx=8, pady=5)
        self.search_btn.pack(side=tk.LEFT, padx=(8, 0))

        # v1.4.6: кнопка скачивания в правом верхнем углу поисковой строки —
        # сохранить играющий/выбранный трек на диск + настройки скачивания
        self.dl_btn = self._make_fa_btn(top, "", self._open_download_menu, icon="download", isize=18, padx=8, pady=5)
        self.dl_btn.pack(side=tk.LEFT, padx=(8, 0))
        self._add_tooltip(self.dl_btn, "tooltip_download")

        list_frame = self._reg(tk.Frame(search_tab, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        cols = ("#", "artist", "title", "duration", "src", "fav")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings",
                                 style="Custom.Treeview", selectmode="browse")
        self.tree.heading("#", text=self.t("col_num"), anchor=tk.W)
        self.tree.heading("artist", text=self.t("col_artist"), anchor=tk.W)
        self.tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        self.tree.heading("duration", anchor=tk.CENTER)
        self.tree.heading("src", anchor=tk.CENTER)
        self.tree.heading("fav", anchor=tk.CENTER)
        self._vec_heading(self.tree, "duration", "clock")
        self._vec_heading(self.tree, "src", "radio")
        self._vec_heading(self.tree, "fav", "heart")
        self.tree.column("#", width=35, minwidth=35, anchor=tk.W)
        self.tree.column("artist", width=170, minwidth=120, anchor=tk.W)
        self.tree.column("title", width=350, minwidth=200, anchor=tk.W)
        self.tree.column("duration", width=55, minwidth=55, anchor=tk.CENTER)
        self.tree.column("src", width=45, minwidth=45, anchor=tk.CENTER)
        self.tree.column("fav", width=40, minwidth=40, anchor=tk.CENTER)
        # Зебра-строки и подсветка играющего трека — цвета тегов обновляются при смене темы
        self.tree.tag_configure("even", background=COLORS["zebra"])
        self.tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.tree.tag_configure("playing", foreground=COLORS["accent"])

        sb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview,
                           style="Custom.Vertical.TScrollbar")
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<Double-1>", self._on_search_tree_double_click)
        self.tree.bind("<Return>", self._on_track_double_click)
        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Button-3>", self._show_search_context)
        # Тултип строки: «Альбом • Год • Жанр» — то, что источник уже отдал при поиске
        self._bind_row_tooltips(self.tree, lambda: self.current_results)

        # ===== v1.4.19: режим «Обложки» — сетка карточек с обложками =====
        # Тумблер в панели поиска: «Список» (дерево) <-> «Обложки» (сетка),
        # выбор сохраняется в config.ui.search_view. Сетка — альтернативный
        # вид ТОЙ ЖЕ выдачи current_results: клик выбирает, двойной — играет,
        # ПКМ — то же меню, что у списка (синхронизация selection дерева).
        # Обложки грузятся в фоне из кэша обложек (_resolve_cover_path),
        # миниатюры 128px кэшируются по ключу трека (капа 240, low-end ОЗУ).
        self.search_list_frame = list_frame
        self.view_btn = self._make_fa_btn(top, "", self._toggle_search_view,
                                          icon="grid", isize=18, padx=8, pady=5)
        self.view_btn.pack(side=tk.LEFT, padx=(8, 0))
        self._add_tooltip(self.view_btn, "tooltip_view_grid")

        self.search_grid_frame = self._reg(tk.Frame(search_tab, bg=COLORS["bg_secondary"]),
                                           bg="bg_secondary")
        # не упакована: показывается тумблером (_apply_search_view)
        self._grid_canvas = tk.Canvas(self.search_grid_frame, bg=COLORS["bg_secondary"],
                                      highlightthickness=0, bd=0)
        gsb = ttk.Scrollbar(self.search_grid_frame, orient=tk.VERTICAL,
                            command=self._grid_canvas.yview, style="Custom.Vertical.TScrollbar")
        self._grid_canvas.configure(yscrollcommand=gsb.set)
        self._grid_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        gsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._grid_inner = tk.Frame(self._grid_canvas, bg=COLORS["bg_secondary"])
        self._grid_canvas.create_window((0, 0), window=self._grid_inner, anchor="nw", tags="inner")
        self._grid_inner.bind("<Configure>", lambda _e: self._grid_canvas.configure(
            scrollregion=self._grid_canvas.bbox("all")))
        self._grid_canvas.bind("<Configure>", lambda _e: self._grid_layout())
        self._grid_cards = {}
        self._grid_photos = {}
        self._grid_sel = None
        self._grid_gen = 0
        self._grid_empty = self._reg(tk.Label(self._grid_inner, text="",
                                              bg=COLORS["bg_secondary"],
                                              fg=COLORS["fg_secondary"],
                                              font=ui_font(10)),
                                     bg="bg_secondary", fg="fg_secondary")
        # пустое состояние списка: подсказка поверх пустого дерева
        self._list_empty = self._reg(tk.Label(list_frame, text="",
                                              bg=COLORS["bg_secondary"],
                                              fg=COLORS["fg_secondary"],
                                              font=ui_font(10)),
                                     bg="bg_secondary", fg="fg_secondary")
        self._grid_canvas.bind("<MouseWheel>", self._grid_wheel_handler, add="+")
        self._grid_canvas.bind("<Button-4>", self._grid_wheel_handler, add="+")
        self._grid_canvas.bind("<Button-5>", self._grid_wheel_handler, add="+")
        self._theme_ui_hooks.append(self._grid_retheme)
        self._search_view = (self.config.get("ui", {}) or {}).get("search_view")
        if self._search_view not in ("list", "grid"):
            self._search_view = "list"
        self._apply_search_view(save=False)
        self._update_search_empty()

        # ===== FAVORITES TAB =====
        fav_tab = ttk.Frame(self.root, style="Bg.TFrame")
        self.notebook.add(fav_tab, **self._tab_add_kw("fav"))

        fav_top = self._reg(tk.Frame(fav_tab, bg=COLORS["bg"], padx=12, pady=10), bg="bg")
        fav_top.pack(fill=tk.X)

        self.play_all_fav_btn = self._make_fa_btn(fav_top, "", self.play_all_favorites,
                                                  icon="fav_play_all", isize=20, padx=9, pady=6)
        self.play_all_fav_btn.pack(side=tk.LEFT, padx=(0, 6))
        self._add_tooltip(self.play_all_fav_btn, "tooltip_play_all")

        self.del_fav_btn = self._make_fa_btn(fav_top, "", self.remove_selected_favorite,
                                             icon="fav_del", isize=20, padx=9, pady=6)
        self.del_fav_btn.pack(side=tk.LEFT, padx=6)
        self._add_tooltip(self.del_fav_btn, "tooltip_del")

        self.clear_fav_btn = self._make_fa_btn(fav_top, "", self.clear_favorites,
                                               icon="fav_clear", isize=20, padx=9, pady=6)
        self.clear_fav_btn.pack(side=tk.LEFT, padx=6)
        self._add_tooltip(self.clear_fav_btn, "tooltip_clear")

        self.fav_count_label = self._reg(tk.Label(fav_top, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                        font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.fav_count_label.pack(side=tk.RIGHT)

        fav_list_frame = self._reg(tk.Frame(fav_tab, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        fav_list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        fav_cols = ("#", "artist", "title", "duration", "src")
        self.fav_tree = ttk.Treeview(fav_list_frame, columns=fav_cols, show="headings",
                                     style="Custom.Treeview", selectmode="browse")
        self.fav_tree.heading("#", text=self.t("col_num"), anchor=tk.W)
        self.fav_tree.heading("artist", text=self.t("col_artist"), anchor=tk.W)
        self.fav_tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        self.fav_tree.heading("duration", anchor=tk.CENTER)
        self.fav_tree.heading("src", anchor=tk.CENTER)
        self._vec_heading(self.fav_tree, "duration", "clock")
        self._vec_heading(self.fav_tree, "src", "radio")
        self.fav_tree.column("#", width=35, minwidth=35, anchor=tk.W)
        self.fav_tree.column("artist", width=200, minwidth=120, anchor=tk.W)
        self.fav_tree.column("title", width=400, minwidth=200, anchor=tk.W)
        self.fav_tree.column("duration", width=55, minwidth=55, anchor=tk.CENTER)
        self.fav_tree.column("src", width=50, minwidth=50, anchor=tk.CENTER)
        self.fav_tree.tag_configure("even", background=COLORS["zebra"])
        self.fav_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.fav_tree.tag_configure("playing", foreground=COLORS["accent"])

        fav_sb = ttk.Scrollbar(fav_list_frame, orient=tk.VERTICAL, command=self.fav_tree.yview,
                               style="Custom.Vertical.TScrollbar")
        self.fav_tree.configure(yscrollcommand=fav_sb.set)
        self.fav_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        fav_sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.fav_tree.bind("<Double-1>", self._on_fav_double_click)
        self.fav_tree.bind("<Return>", self._on_fav_double_click)
        self.fav_tree.bind("<Button-3>", self._show_fav_context)
        self._bind_row_tooltips(self.fav_tree, lambda: (self._fav_results or self.fav_mgr.get_all()))

        # ===== РЕКОМЕНДАЦИИ (v1.3.21): лента песен — персональное + тренды =====
        rec_tab = ttk.Frame(self.root, style="Bg.TFrame")
        self.notebook.add(rec_tab, **self._tab_add_kw("rec"))

        rec_top = self._reg(tk.Frame(rec_tab, bg=COLORS["bg"], padx=12, pady=10), bg="bg")
        rec_top.pack(fill=tk.X)

        self.rec_refresh_btn = self._make_fa_btn(rec_top, "",
                                                 self._refresh_feed_manual,
                                                 icon="rec_refresh", isize=20, padx=9, pady=6)
        self.rec_refresh_btn.pack(side=tk.LEFT, padx=(0, 10))
        self._add_tooltip(self.rec_refresh_btn, "tooltip_rec_refresh")

        self.rec_genre_label = self._reg(tk.Label(rec_top, text=self.t("rec_genre"),
                                                  bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                                  font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.rec_genre_label.pack(side=tk.LEFT, padx=(0, 4))
        self.rec_genre_var = tk.StringVar(value=self._genre_label(self.feed_genre))
        self.rec_genre_box = ttk.Combobox(rec_top, textvariable=self.rec_genre_var,
                                          values=self._genre_values(), state="readonly",
                                          width=15, font=ui_font(9),
                                          style="Custom.TCombobox")
        self.rec_genre_box.pack(side=tk.LEFT, padx=(0, 10))
        self.rec_genre_box.bind("<<ComboboxSelected>>", self._on_feed_filter_change)

        self.rec_time_label = self._reg(tk.Label(rec_top, text=self.t("rec_time"),
                                                 bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                                 font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.rec_time_label.pack(side=tk.LEFT, padx=(0, 4))
        self.rec_time_var = tk.StringVar(value=self._time_label(self.feed_time))
        self.rec_time_box = ttk.Combobox(rec_top, textvariable=self.rec_time_var,
                                         values=self._time_values(), state="readonly",
                                         width=10, font=ui_font(9),
                                         style="Custom.TCombobox")
        self.rec_time_box.pack(side=tk.LEFT, padx=(0, 10))
        self.rec_time_box.bind("<<ComboboxSelected>>", self._on_feed_filter_change)

        self.rec_count_label = self._reg(tk.Label(rec_top, text="", bg=COLORS["bg"],
                                                  fg=COLORS["fg_secondary"],
                                                  font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.rec_count_label.pack(side=tk.RIGHT)

        rec_list_frame = self._reg(tk.Frame(rec_tab, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        rec_list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        rec_cols = ("#", "artist", "title", "duration", "src", "reason")
        self.rec_tree = ttk.Treeview(rec_list_frame, columns=rec_cols, show="headings",
                                     style="Custom.Treeview", selectmode="browse")
        self.rec_tree.heading("#", text=self.t("col_num"), anchor=tk.W)
        self.rec_tree.heading("artist", text=self.t("col_artist"), anchor=tk.W)
        self.rec_tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        self.rec_tree.heading("duration", anchor=tk.CENTER)
        self.rec_tree.heading("src", anchor=tk.CENTER)
        self._vec_heading(self.rec_tree, "duration", "clock")
        self._vec_heading(self.rec_tree, "src", "radio")
        self.rec_tree.heading("reason", text=self.t("rec_col_reason"), anchor=tk.W)
        self.rec_tree.column("#", width=35, minwidth=35, anchor=tk.W)
        self.rec_tree.column("artist", width=170, minwidth=100, anchor=tk.W)
        self.rec_tree.column("title", width=300, minwidth=140, anchor=tk.W)
        self.rec_tree.column("duration", width=55, minwidth=55, anchor=tk.CENTER)
        self.rec_tree.column("src", width=50, minwidth=50, anchor=tk.CENTER)
        self.rec_tree.column("reason", width=230, minwidth=120, anchor=tk.W)
        self.rec_tree.tag_configure("even", background=COLORS["zebra"])
        self.rec_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.rec_tree.tag_configure("playing", foreground=COLORS["accent"])

        rec_sb = ttk.Scrollbar(rec_list_frame, orient=tk.VERTICAL, command=self.rec_tree.yview,
                               style="Custom.Vertical.TScrollbar")
        self.rec_tree.configure(yscrollcommand=rec_sb.set)
        self.rec_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        rec_sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.rec_tree.bind("<Double-1>", self._on_feed_double_click)
        self.rec_tree.bind("<Return>", self._on_feed_double_click)
        self.rec_tree.bind("<Button-3>", self._show_feed_context)
        self._bind_row_tooltips(self.rec_tree, lambda: self._feed_results)

        # Ленивая загрузка ленты: сеть ходит только при первом открытии вкладки
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        # ===== ПЛЕЙЛИСТЫ (v1.3.28): импорт из сервисов/файлов/текста =====
        pl_tab = ttk.Frame(self.root, style="Bg.TFrame")
        self.notebook.add(pl_tab, **self._tab_add_kw("pl"))

        pl_top = self._reg(tk.Frame(pl_tab, bg=COLORS["bg"], padx=12, pady=10), bg="bg")
        pl_top.pack(fill=tk.X)

        self.pl_import_btn = self._make_fa_btn(pl_top, "", self._open_pl_import_dialog,
                                               icon="pl_import", isize=20, padx=9, pady=6)
        self.pl_import_btn.pack(side=tk.LEFT, padx=(0, 6))
        self._add_tooltip(self.pl_import_btn, "tooltip_pl_import")

        self.pl_play_btn = self._make_fa_btn(pl_top, "", self.play_selected_playlist,
                                             icon="fav_play_all", isize=20, padx=9, pady=6)
        self.pl_play_btn.pack(side=tk.LEFT, padx=6)
        self._add_tooltip(self.pl_play_btn, "tooltip_pl_play")

        self.pl_match_btn = self._make_fa_btn(pl_top, "", self._pl_toggle_match,
                                              icon="pl_match", isize=20, padx=9, pady=6)
        self.pl_match_btn.pack(side=tk.LEFT, padx=6)
        self._add_tooltip(self.pl_match_btn, "tooltip_pl_match")

        self.pl_del_btn = self._make_fa_btn(pl_top, "", self._pl_delete_selected,
                                            icon="fav_del", isize=20, padx=9, pady=6)
        self.pl_del_btn.pack(side=tk.LEFT, padx=6)
        self._add_tooltip(self.pl_del_btn, "tooltip_pl_delete")

        self.pl_count_label = self._reg(tk.Label(pl_top, text="", bg=COLORS["bg"],
                                                 fg=COLORS["fg_secondary"],
                                                 font=ui_font(9)), bg="bg", fg="fg_secondary")
        self.pl_count_label.pack(side=tk.RIGHT)

        pl_body = self._reg(tk.Frame(pl_tab, bg=COLORS["bg"]), bg="bg")
        pl_body.pack(fill=tk.BOTH, expand=True)

        # --- слева: список плейлистов ---
        pl_left = self._reg(tk.Frame(pl_body, bg=COLORS["bg_secondary"], padx=2, pady=2),
                            bg="bg_secondary")
        pl_left.pack(side=tk.LEFT, fill=tk.Y, padx=(12, 6), pady=(0, 6))

        self.pl_tree = ttk.Treeview(pl_left, columns=("name", "count"), show="headings",
                                    style="Custom.Treeview", selectmode="browse", height=16)
        self.pl_tree.heading("name", text=self.t("pl_tab"), anchor=tk.W)
        self.pl_tree.heading("count", text="#", anchor=tk.CENTER)
        self.pl_tree.column("name", width=180, minwidth=140, anchor=tk.W)
        self.pl_tree.column("count", width=36, minwidth=36, anchor=tk.CENTER)
        self.pl_tree.tag_configure("even", background=COLORS["zebra"])
        self.pl_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.pl_tree.pack(side=tk.LEFT, fill=tk.Y, expand=True)
        pl_lsb = ttk.Scrollbar(pl_left, orient=tk.VERTICAL, command=self.pl_tree.yview,
                               style="Custom.Vertical.TScrollbar")
        self.pl_tree.configure(yscrollcommand=pl_lsb.set)
        pl_lsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.pl_tree.bind("<<TreeviewSelect>>", self._on_pl_list_select)
        self.pl_tree.bind("<Button-3>", self._show_pl_list_context)

        # --- справа: треки выбранного плейлиста ---
        pl_right = self._reg(tk.Frame(pl_body, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        pl_right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12), pady=(0, 6))

        pl_cols = ("#", "artist", "title", "duration", "status")
        self.pl_track_tree = ttk.Treeview(pl_right, columns=pl_cols, show="headings",
                                          style="Custom.Treeview", selectmode="browse")
        self.pl_track_tree.heading("#", text=self.t("col_num"), anchor=tk.W)
        self.pl_track_tree.heading("artist", text=self.t("col_artist"), anchor=tk.W)
        self.pl_track_tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        self.pl_track_tree.heading("duration", anchor=tk.CENTER)
        self._vec_heading(self.pl_track_tree, "duration", "clock")
        self.pl_track_tree.heading("status", text=self.t("col_src"), anchor=tk.CENTER)
        self.pl_track_tree.column("#", width=35, minwidth=35, anchor=tk.W)
        self.pl_track_tree.column("artist", width=190, minwidth=110, anchor=tk.W)
        self.pl_track_tree.column("title", width=330, minwidth=180, anchor=tk.W)
        self.pl_track_tree.column("duration", width=55, minwidth=55, anchor=tk.CENTER)
        self.pl_track_tree.column("status", width=90, minwidth=70, anchor=tk.CENTER)
        self.pl_track_tree.tag_configure("even", background=COLORS["zebra"])
        self.pl_track_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.pl_track_tree.tag_configure("playing", foreground=COLORS["accent"])
        self.pl_track_tree.tag_configure("missed", foreground=COLORS["fg_secondary"])
        self.pl_track_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        pl_tsb = ttk.Scrollbar(pl_right, orient=tk.VERTICAL, command=self.pl_track_tree.yview,
                               style="Custom.Vertical.TScrollbar")
        self.pl_track_tree.configure(yscrollcommand=pl_tsb.set)
        pl_tsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.pl_track_tree.bind("<Double-1>", self._on_pl_track_double_click)
        self.pl_track_tree.bind("<Return>", self._on_pl_track_double_click)
        self.pl_track_tree.bind("<Button-3>", self._show_pl_track_context)
        self._bind_row_tooltips(self.pl_track_tree, lambda: self._pl_entries)

        self.pl_tracks_count_label = self._reg(tk.Label(pl_tab, text="", bg=COLORS["bg"],
                                                        fg=COLORS["fg_secondary"],
                                                        font=ui_font(9)), bg="bg",
                                               fg="fg_secondary")
        self.pl_tracks_count_label.pack(fill=tk.X, padx=12, pady=(0, 6))

        # v1.3.32: ссылки на вкладки для навигации Spotify/Nuclear — сайдбар
        # выбирает вкладку программно, заголовки вкладок спрятаны.
        # В не-Default видах страницы СНИМАЮТСЯ с notebook (forget) и
        # показываются напрямую; активная вкладка живёт в _active_tab_key.
        self._tabs = {"search": search_tab, "fav": fav_tab, "rec": rec_tab, "pl": pl_tab}
        self._tab_order = ("search", "fav", "rec", "pl")
        self._active_tab_key = "search"
        self._tab_texts = {"search": self.t("search_tab"), "fav": self.t("fav_tab"),
                           "rec": self.t("rec_tab"), "pl": self.t("pl_tab")}

        # (refresh_playlists зовётся в конце _build_ui — вместе с refresh_favorites,
        # когда статус-бар уже создан)

        # ===== МЕТАДАННЫЕ: карточка трека (обложка + альбом/год/жанры/био) =====
        # self.* — нужен _apply_interface (v1.3.32): вид прячет части карточки
        self.meta_panel = self._reg(tk.Frame(self.root, bg=COLORS["bg_secondary"], padx=12, pady=10),
                                    bg="bg_secondary")
        meta_panel = self.meta_panel

        self.cover_label = self._reg(tk.Label(meta_panel, bg=COLORS["bg_tertiary"], relief=tk.FLAT),
                                     bg="bg_tertiary")
        self.cover_label.pack(side=tk.LEFT, padx=(0, 12))
        self._set_default_cover()

        self.info_frame = self._reg(tk.Frame(meta_panel, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        info = self.info_frame
        info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        head = self._reg(tk.Frame(info, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        head.pack(fill=tk.X)
        self.track_label = self._reg(tk.Label(head, text=self.t("nothing_playing"), bg=COLORS["bg_secondary"],
                                    fg=COLORS["fg"], font=ui_font(12, "bold"), anchor=tk.W),
                                    bg="bg_secondary", fg="fg")
        self.track_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.meta_src_label = tk.Label(head, text="", bg=COLORS["bg_tertiary"], fg=COLORS["fg_secondary"],
                                       font=ui_font(8, "bold"), padx=8, pady=2)
        self.meta_src_label.pack(side=tk.RIGHT)

        self.artist_label = self._reg(tk.Label(info, text=self.t("dash"), bg=COLORS["bg_secondary"],
                                     fg=COLORS["fg_secondary"], font=ui_font(10), anchor=tk.W),
                                     bg="bg_secondary", fg="fg_secondary")
        self.artist_label.pack(fill=tk.X)

        self.meta_album_label = self._reg(tk.Label(info, text="", bg=COLORS["bg_secondary"],
                                         fg=COLORS["fg_secondary"], font=ui_font(9), anchor=tk.W),
                                         bg="bg_secondary", fg="fg_secondary")
        self.meta_album_label.pack(fill=tk.X)

        self.meta_genre_label = self._reg(tk.Label(info, text="", bg=COLORS["bg_secondary"],
                                         fg=COLORS["accent_dz"], font=ui_font(9, "bold"), anchor=tk.W),
                                         bg="bg_secondary", fg="accent_dz")
        self.meta_genre_label.pack(fill=tk.X)

        self.meta_bio_label = self._reg(tk.Label(info, text="", bg=COLORS["bg_secondary"],
                                       fg=COLORS["fg_secondary"], font=ui_font(8),
                                       anchor=tk.W, wraplength=640, justify=tk.LEFT),
                                       bg="bg_secondary", fg="fg_secondary")
        self.meta_bio_label.pack(fill=tk.X)

        # v1.4.18: карточка трека — точка входа в музыку. Клик по артисту
        # открывает профиль, по альбому/жанру запускает поиск: раньше поля
        # были мёртвыми надписями («альбом толком не послушать»).
        self._meta_album_name = ""
        self._meta_genre_first = ""
        self._meta_link(self.artist_label, "artist", "fg_secondary")
        self._meta_link(self.meta_album_label, "album", "fg_secondary")
        self._meta_link(self.meta_genre_label, "genre", "accent_dz")

        # ===== PLAYER =====
        # Обложка и название теперь живут в карточке метаданных выше —
        # здесь только прогресс, кнопки, эквалайзер и громкость.
        self.ctrl = self._reg(tk.Frame(self.root, bg=COLORS["bg"], padx=12, pady=10), bg="bg")
        ctrl = self.ctrl

        right = self._reg(tk.Frame(ctrl, bg=COLORS["bg"]), bg="bg")
        right.pack(fill=tk.BOTH, expand=True)

        # Вертикальная центровка пульта (v1.3.33): в Spotify/Nuclear пульт
        # получает fill=BOTH, а высоту бару задаёт карточка — без распорок
        # содержимое липло к верхней кромке и мёртвое место внизу выглядело
        # сломанным. Распорки делят лишнюю высоту пополам над и под
        # содержимым; в Default у пульта естественная высота и они
        # схлопываются в ноль — прежний вид не меняется.
        self._spacer_top = self._reg(tk.Frame(right, bg=COLORS["bg"]), bg="bg")
        self._spacer_top.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        prog = self._reg(tk.Frame(right, bg=COLORS["bg"]), bg="bg")
        prog.pack(fill=tk.X)
        self.progress_label = self._reg(tk.Label(prog, text="0:00 / 0:00", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                       font=ui_font(8), width=12), bg="bg", fg="fg_secondary")
        self.progress_label.pack(side=tk.LEFT)
        self.progress_bar = ClickableProgressbar(prog, height=10, bg_color=COLORS["progress_bg"],
                                                  fill_color=COLORS["progress_fill"], command=self._on_progress_click,
                                                  marker_command=self._on_chapter_click,
                                                  cursor="hand2")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 0))
        # v1.4.0: текущая глава (кликабельные засечки на баре + подпись справа)
        self.chapter_label = self._reg(tk.Label(prog, text="", bg=COLORS["bg"], fg=COLORS["accent"],
                                      font=ui_font(8), anchor=tk.E), bg="bg", fg="accent")
        self.chapter_label.pack(side=tk.RIGHT, padx=(6, 0))
        self.progress_bar.bind("<Motion>", self._progress_hover)
        self.progress_bar.bind("<Leave>", self._tooltip_hide)

        btn_row = self._reg(tk.Frame(right, bg=COLORS["bg"]), bg="bg")
        btn_row.pack(fill=tk.X, pady=(8, 0))
        self.btn_row = btn_row  # цель для распорок транспортного ряда (_apply_interface)
        # Нижняя распорка вертикальной центровки — парная к _spacer_top.
        self._spacer_bot = self._reg(tk.Frame(right, bg=COLORS["bg"]), bg="bg")
        self._spacer_bot.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.prev_btn = self._make_fa_btn(btn_row, "", self.play_prev, icon="prev", isize=23, padx=8, pady=8)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 4))
        self.rewind_btn = self._make_fa_btn(btn_row, "", self.seek_back, icon="rewind", isize=23, padx=8, pady=8)
        self.rewind_btn.pack(side=tk.LEFT, padx=4)
        self.play_btn = self._make_fa_btn(btn_row, "", self.toggle_play, icon="play", isize=28, padx=12,
                                          pady=8, accent=True)
        self.play_btn.pack(side=tk.LEFT, padx=6)
        self.forward_btn = self._make_fa_btn(btn_row, "", self.seek_forward, icon="forward", isize=23, padx=8, pady=8)
        self.forward_btn.pack(side=tk.LEFT, padx=4)
        self.next_btn = self._make_fa_btn(btn_row, "", self.play_next, icon="next", isize=23, padx=8, pady=8)
        self.next_btn.pack(side=tk.LEFT, padx=4)
        # 🔁 повтор текущего трека (v1.3.23): переключатель, активное состояние
        # подсвечено акцентом темы, перекраска на лету через _theme_ui_hooks
        self.repeat_btn = self._make_fa_btn(btn_row, "", self._toggle_repeat, icon="repeat", isize=23, padx=8, pady=8)
        self.repeat_btn.pack(side=tk.LEFT, padx=4)
        self._add_tooltip(self.repeat_btn, "tooltip_repeat_off")
        self._theme_ui_hooks.append(self._apply_repeat_btn)
        self._apply_repeat_btn()
        # 🔀 перемешивание очереди (v1.3.29): подсветка активного состояния
        # — по образцу 🔁 (хук перекрашивает кнопку при смене темы)
        self.shuffle_btn = self._make_fa_btn(btn_row, "", self._toggle_shuffle, icon="shuffle", isize=23, padx=8, pady=8)
        self.shuffle_btn.pack(side=tk.LEFT, padx=4)
        self._add_tooltip(self.shuffle_btn, "tooltip_shuffle")
        self._theme_ui_hooks.append(self._apply_shuffle_btn)
        self._apply_shuffle_btn()
        self.stop_btn = self._make_fa_btn(btn_row, "", self.stop, icon="stop", isize=23, padx=8, pady=8)
        self.stop_btn.pack(side=tk.LEFT, padx=(4, 0))
        # ⏱ таймер сна (v1.3.29): кнопка открывает меню выбора; рядом живёт
        # подпись с обратным отсчётом — статус-бар постоянно перезаписывается
        # другими сообщениями, а эта метка всегда на виду и не спорит ни с кем.
        self.sleep_btn = self._make_fa_btn(btn_row, "", self._open_sleep_dialog, icon="sleep", isize=23, padx=8, pady=8)
        self.sleep_btn.pack(side=tk.LEFT, padx=(8, 0))
        self._add_tooltip(self.sleep_btn, "tooltip_sleep")
        self.sleep_label = self._reg(tk.Label(btn_row, text="", bg=COLORS["bg"], fg=COLORS["accent"],
                                    font=ui_font(9, "bold")), bg="bg", fg="accent")
        self.sleep_label.pack(side=tk.LEFT, padx=(4, 0))
        # v1.4.2: одна кнопка «Звук» — отдельное окно с эквалайзером и
        # скоростью/тоном (Nightcore / Slowed+Reverb). Inline-ползунки EQ
        # больше не толкаются в транспортный ряд — там было тесно и messy.
        self.sound_btn = self._make_fa_btn(btn_row, "", self._open_sound_dialog, icon="eq", isize=23, padx=8, pady=8)
        self.sound_btn.pack(side=tk.LEFT, padx=(8, 0))
        self.speed_btn = self.sound_btn  # совместимость со старыми скриптами/тестами
        self._add_tooltip(self.sound_btn, "tooltip_sound")
        self.speed_label = self._reg(tk.Label(btn_row, text="", bg=COLORS["bg"], fg=COLORS["accent_dz"],
                                    font=ui_font(9, "bold")), bg="bg", fg="accent_dz")
        self.speed_label.pack(side=tk.LEFT, padx=(4, 0))
        self._theme_ui_hooks.append(self._apply_sound_btn)

        vol = self._reg(tk.Frame(btn_row, bg=COLORS["bg"]), bg="bg")
        self._vol_frame = vol  # цель горизонтальной распорки ряда (_apply_interface)
        vol.pack(side=tk.RIGHT)
        self._vec_label(vol, "volume", isize=15, role="fg_secondary")
        self.volume_var = tk.DoubleVar(value=self.config.get("volume", 0.7))
        self.volume_scale = self._reg(tk.Scale(vol, from_=0, to=1, resolution=0.05, orient=tk.HORIZONTAL,
                                     variable=self.volume_var, bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                     highlightthickness=0, troughcolor=COLORS["bg_tertiary"],
                                     activebackground=COLORS["accent"], showvalue=False,
                                     length=110, sliderlength=16, width=16, command=self._on_volume_change,
                                     bd=0),
                                     bg="bg", fg="fg_secondary", troughcolor="bg_tertiary", activebackground="accent")
        self.volume_scale.pack(side=tk.LEFT, padx=(6, 0))

        # Горизонтальные распорки транспортного ряда (v1.3.33): в Spotify
        # упаковываются с expand до prev_btn и до громкости — ряд встаёт по
        # центру player-бара, как в веб-плеере. В Default/Nuclear не упакованы.
        self._btn_spacer_l = self._reg(tk.Frame(btn_row, bg=COLORS["bg"]), bg="bg")
        self._btn_spacer_r = self._reg(tk.Frame(btn_row, bg=COLORS["bg"]), bg="bg")

        # ===== ЗВУК (v1.4.2): EQ и скорость/тон вынесены в отдельное окно.
        # Виджеты EQ создаются один раз в невидимом фрейме (_build_sound_panel);
        # кнопка с иконкой ползунков в транспорте показывает/прячет окно.
        self._build_sound_panel()


        self.status_label = self._reg(tk.Label(self.root, text=self.t("ready"), bg=COLORS["bg_secondary"],
                                     fg=COLORS["fg_secondary"], font=ui_font(8),
                                     anchor=tk.W, padx=12, pady=4), bg="bg_secondary", fg="fg_secondary")

        # ===== ОБОЛОЧКИ ВИДОВ (v1.3.32) =====
        # Один набор живых виджетов, три раскладки вокруг них: порядок
        # упаковки каждой оболочки задаёт _apply_interface.
        self._shells = {}
        self._build_shell_default()
        self._build_shell_spotify()
        self._build_shell_nuclear()
        # Хук перекраски сайдбара/рейки/Очереди при смене темы
        self._theme_ui_hooks.append(self._apply_shell_theme)

        # Вид интерфейса из конфига: настоящая раскладка, а не только геометрия
        self._apply_interface(self.layout_key, save=False)

        self.search_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                      fg=COLORS["fg"], activebackground=COLORS["hover"],
                                      activeforeground=COLORS["fg"]),
                                      bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.search_context.add_command(label=self.t("context_add"), command=self._add_selected_to_fav)
        self.search_context.add_command(label=self.t("context_play"), command=self._play_selected_search)
        self.search_context.add_command(label=self.t("context_artist"), command=self._open_artist_from_search)
        self.search_context.add_command(label=self.t("info"), command=self._show_info_from_search)
        # v1.3.29: «Копировать: исполнитель — трек» — поделиться треком одним
        # пунктом (строка + ссылка в буфер обмена)
        self.search_context.add_command(label=self.t("context_copy"), command=self._copy_from_search)
        # v1.4.0: радио по треку и чистый экспорт на диск
        self.search_context.add_command(label=self.t("radio_by_track"), command=self._radio_from_ctx)
        self.search_context.add_command(label=self.t("export_save"), command=self._export_from_ctx)

        # Контекстное меню в Избранном (раньше его не было вообще)
        self.fav_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                   fg=COLORS["fg"], activebackground=COLORS["hover"],
                                   activeforeground=COLORS["fg"]),
                                   bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.fav_context.add_command(label=self.t("context_play"), command=self._on_fav_double_click)
        self.fav_context.add_command(label=self.t("context_remove"), command=self.remove_selected_favorite)
        self.fav_context.add_command(label=self.t("context_artist"), command=self._open_artist_from_fav)
        self.fav_context.add_command(label=self.t("info"), command=self._show_info_from_fav)
        self.fav_context.add_command(label=self.t("context_copy"), command=self._copy_from_fav)
        # v1.4.0: радио по треку и чистый экспорт на диск
        self.fav_context.add_command(label=self.t("radio_by_track"), command=self._radio_from_ctx)
        self.fav_context.add_command(label=self.t("export_save"), command=self._export_from_ctx)

        # Контекстное меню ленты рекомендаций (v1.3.21)
        self.feed_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                   fg=COLORS["fg"], activebackground=COLORS["hover"],
                                   activeforeground=COLORS["fg"]),
                                   bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.feed_context.add_command(label=self.t("context_play"), command=self._on_feed_double_click)
        self.feed_context.add_command(label=self.t("context_add"), command=self._add_feed_to_fav)
        self.feed_context.add_command(label=self.t("context_artist"), command=self._open_artist_from_feed)
        self.feed_context.add_command(label=self.t("info"), command=self._show_info_from_feed)
        self.feed_context.add_command(label=self.t("context_copy"), command=self._copy_from_feed)
        # v1.4.0: радио по треку и чистый экспорт на диск
        self.feed_context.add_command(label=self.t("radio_by_track"), command=self._radio_from_ctx)
        self.feed_context.add_command(label=self.t("export_save"), command=self._export_from_ctx)

        # Контекстное меню плейлистов (v1.3.28): трек в плейлисте
        self.pl_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                   fg=COLORS["fg"], activebackground=COLORS["hover"],
                                   activeforeground=COLORS["fg"]),
                                   bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.pl_context.add_command(label=self.t("pl_ctx_play"), command=self._on_pl_track_double_click)
        self.pl_context.add_command(label=self.t("pl_ctx_fav"), command=self._pl_add_track_to_fav)
        self.pl_context.add_command(label=self.t("pl_ctx_remove"), command=self._pl_remove_track)
        self.pl_context.add_command(label=self.t("pl_ctx_info"), command=self._show_info_from_playlist)
        self.pl_context.add_command(label=self.t("context_copy"), command=self._copy_from_playlist)
        # v1.4.0: радио по треку и чистый экспорт на диск
        self.pl_context.add_command(label=self.t("radio_by_track"), command=self._radio_from_ctx)
        self.pl_context.add_command(label=self.t("export_save"), command=self._export_from_ctx)

        # v1.4.0: контекстное меню Очереди Nuclear (ПКМ по панели очереди)
        self.queue_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                     fg=COLORS["fg"], activebackground=COLORS["hover"],
                                     activeforeground=COLORS["fg"]),
                                     bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.queue_context.add_command(label=self.t("context_play"), command=self._on_queue_double_click)
        self.queue_context.add_command(label=self.t("radio_by_track"), command=self._radio_from_ctx)
        self.queue_context.add_command(label=self.t("export_save"), command=self._export_from_ctx)

        # Контекстное меню списка плейлистов: экспорт в три формата
        self.pl_list_context = self._reg(tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                                        fg=COLORS["fg"], activebackground=COLORS["hover"],
                                        activeforeground=COLORS["fg"]),
                                        bg="bg_tertiary", fg="fg", activebackground="hover", activeforeground="fg")
        self.pl_list_context.add_command(label=self.t("pl_export_m3u"),
                                         command=lambda: self._pl_export_dialog("m3u"))
        self.pl_list_context.add_command(label=self.t("pl_export_txt"),
                                         command=lambda: self._pl_export_dialog("txt"))
        self.pl_list_context.add_command(label=self.t("pl_export_json"),
                                         command=lambda: self._pl_export_dialog("json"))

        self.refresh_favorites()
        self.refresh_playlists()

        # Панель текста песни: восстановим, если была открыта при прошлом закрытии
        if self._lyrics_open:
            self._show_lyrics_panel()

    def _make_fa_btn(self, parent, text, cmd, font=None, padx=8, pady=4, accent=False,
                     icon=None, isize=16):
        """Плоская кнопка с ховером. accent=True — кнопка в акцентном цвете темы
        (главная кнопка Play). Ховер и смена темы читают палитру на лету.
        v1.4.2: icon=<имя> — векторная PIL-иконка вместо юникод-глифа: единый
        стиль, перекраска под тему и полная независимость от шрифтов системы
        (тофу-«□» из скриншота v1.4.1 невозможен)."""
        f = font or self.fa_font
        rest = "accent" if accent else "btn_bg"
        hov = "accent_hover" if accent else "btn_hover"
        fg_role = "accent_fg" if accent else "fg"
        if icon:
            img = vector_photo(self.root, icon, isize, COLORS[fg_role])
            # Tk игнорирует padx/pady у кнопок-картинок: размеры задаём в пикселях
            btn = tk.Button(parent, image=img, text="", bg=COLORS[rest], fg=COLORS[fg_role],
                            activebackground=COLORS[hov], activeforeground=COLORS[fg_role],
                            relief=tk.FLAT, cursor="hand2", command=cmd,
                            width=isize + padx * 2, height=isize + pady * 2,
                            borderwidth=0, highlightthickness=0)
            btn._vec_img = img
            btn._vec_name, btn._vec_size, btn._fg_role = icon, isize, fg_role
            self._vec_btns.append(btn)
        else:
            btn = tk.Button(parent, text=text, bg=COLORS[rest], fg=COLORS[fg_role],
                            activebackground=COLORS[hov], activeforeground=COLORS[fg_role],
                            relief=tk.FLAT, font=f, cursor="hand2", padx=padx, pady=pady, command=cmd,
                            borderwidth=0, highlightthickness=0)
        btn._rest_role, btn._hover_role = rest, hov
        btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=COLORS[b._hover_role]))
        btn.bind("<Leave>", lambda e, b=btn: b.configure(bg=COLORS[b._rest_role]))
        self._reg(btn, bg=rest, fg=fg_role,
                  activebackground=hov, activeforeground=fg_role)
        return btn

    def _set_vec_color(self, btn, role):
        """Перекрасить векторную иконку кнопки в роль палитры (подсветка состояния:
        repeat/shuffle/sound — активная иконка акцентом, а не только фон)."""
        try:
            img = vector_photo(self.root, btn._vec_name, btn._vec_size, COLORS[role])
            btn._fg_role = role
            btn.configure(image=img)
            btn._vec_img = img
        except Exception:
            pass

    def _vec_label(self, parent, icon, isize=15, role="fg_secondary"):
        """Метка-иконка (не кнопка): та же векторная система и та же перекраска."""
        img = vector_photo(self.root, icon, isize, COLORS[role])
        lab = self._reg(tk.Label(parent, image=img, bg=COLORS["bg"]), bg="bg")
        lab._vec_img = img
        lab._vec_name, lab._vec_size, lab._fg_role = icon, isize, role
        self._vec_labels.append(lab)
        lab.pack(side=tk.LEFT)
        return lab

    def _refresh_vector_icons(self):
        """Хук темы: перегенерировать все векторные иконки в цветах новой палитры
        (кнопки, метки, вкладки) и обновить подсветку кнопки «Звук»."""
        for b in list(self._vec_btns):
            try:
                if not b.winfo_exists():
                    self._vec_btns.remove(b)
                    continue
            except tk.TclError:
                self._vec_btns.remove(b)
                continue
            img = vector_photo(self.root, b._vec_name, b._vec_size, COLORS[b._fg_role])
            b.configure(image=img)
            b._vec_img = img
        for lab in list(self._vec_labels):
            try:
                if not lab.winfo_exists():
                    self._vec_labels.remove(lab)
                    continue
            except tk.TclError:
                self._vec_labels.remove(lab)
                continue
            img = vector_photo(self.root, lab._vec_name, lab._vec_size, COLORS[lab._fg_role])
            lab.configure(image=img)
            lab._vec_img = img
        for key, frame in getattr(self, "_tabs", {}).items():
            if key in self._tab_imgs:
                try:
                    self.notebook.tab(frame, image=vector_photo(
                        self.root, self._tab_icons[key], 16, COLORS["fg"]))
                except (tk.TclError, KeyError):
                    pass
        self._apply_sound_btn()

    def _vec_heading(self, tree, col, icon):
        """Заголовок колонки таблицы векторной иконкой вместо юникод-глифа
        (⏱/📡/♥ — тофу на системах без нужных шрифтов)."""
        img = vector_photo(self.root, icon, 15, COLORS["fg_secondary"])
        tree.heading(col, image=img, text="")
        store = getattr(tree, "_vec_head_imgs", None)
        if store is None:
            store = {}
            tree._vec_head_imgs = store
        store[col] = img
        for i, (t, c, _ic) in enumerate(list(self._vec_headings)):
            if t is tree and c == col:
                self._vec_headings[i] = (tree, col, icon)
                break
        else:
            self._vec_headings.append((tree, col, icon))

    def _tab_add_kw(self, key):
        """kwargs для notebook.add: текст вкладки без ведущего эмодзи-глифа
        (глиф заменяет векторная иконка слева)."""
        txt = self.t(key + "_tab")
        txt = txt.split(" ", 1)[1] if " " in txt else txt
        img = vector_photo(self.root, self._tab_icons[key], 16, COLORS["fg"])
        self._tab_imgs[key] = img
        return {"text": txt, "image": img, "compound": "left"}

    def _set_play_icon(self, playing):
        """Подмена векторной иконки play/pause (v1.4.2: иконки вместо глифов)."""
        try:
            name = "pause" if playing else "play"
            img = vector_photo(self.root, name, 22, COLORS["accent_fg"])
            self.play_btn.configure(image=img)
            self.play_btn._vec_img = img
            self.play_btn._vec_name = name
        except Exception:
            pass

    def _add_tooltip(self, widget, key):
        """Тултип с ленивым текстом (ключ i18n): язык меняется без перепривязки."""
        widget._tooltip_key = key
        if getattr(widget, "_tooltip_bound", False):
            return
        widget._tooltip_bound = True
        widget.bind("<Enter>", self._tooltip_show)
        widget.bind("<Leave>", self._tooltip_hide)

    def _tooltip_show(self, event):
        widget = event.widget
        self._tooltip_hide()
        def _show():
            tw = tk.Toplevel(widget)
            tw.wm_overrideredirect(True)
            x = widget.winfo_rootx() + widget.winfo_width() // 2
            y = widget.winfo_rooty() + widget.winfo_height() + 5
            tw.wm_geometry(f"+{x}+{y}")
            tk.Label(tw, text=self.t(getattr(widget, "_tooltip_key", "")),
                     bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                     font=ui_font(9), padx=6, pady=3).pack()
            self._tooltip_win = tw
        self._tooltip_after = self.root.after(600, _show)

    def _tooltip_hide(self, event=None):
        if self._tooltip_after:
            try:
                self.root.after_cancel(self._tooltip_after)
            except Exception:
                pass
            self._tooltip_after = None
        if self._tooltip_win:
            try:
                self._tooltip_win.destroy()
            except Exception:
                pass
            self._tooltip_win = None

    def _show_tooltip_at(self, text, x, y):
        """Тултип с готовым текстом в точке экрана (строки списков)."""
        self._tooltip_hide()
        try:
            tw = tk.Toplevel(self.root)
            tw.wm_overrideredirect(True)
            tw.wm_geometry(f"+{x}+{y}")
            tk.Label(tw, text=text, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                     font=ui_font(8), padx=8, pady=4, justify=tk.LEFT).pack()
            self._tooltip_win = tw
        except Exception as e:
            log_error("Tooltip", e)

    def _track_meta_line(self, track):
        """Строка «Альбом • Год • Жанр» из данных, которые источник уже отдал."""
        parts = []
        if track.get("album"):
            parts.append(str(track["album"]))
        if track.get("year"):
            parts.append(str(track["year"]))
        if track.get("genre"):
            parts.append(str(track["genre"]))
        return "  •  ".join(parts)

    def _bind_row_tooltips(self, tree, results_getter):
        """Тултип строки списка с метаданными трека (без сетевых запросов)."""
        state = {"row": None, "after_id": None}

        def _cancel():
            if state["after_id"]:
                try:
                    self.root.after_cancel(state["after_id"])
                except Exception:
                    pass
                state["after_id"] = None

        def motion(event):
            row = tree.identify_row(event.y)
            if row == state["row"]:
                return
            _cancel()
            state["row"] = row
            self._tooltip_hide()
            if row:
                state["after_id"] = self.root.after(
                    500, lambda r=row: self._row_tooltip_show(tree, results_getter, r, state))

        def leave(event):
            _cancel()
            state["row"] = None
            self._tooltip_hide()

        tree.bind("<Motion>", motion)
        tree.bind("<Leave>", leave)

    def _row_tooltip_show(self, tree, results_getter, row, state):
        state["after_id"] = None
        try:
            tags = tree.item(row, "tags") or ()
            idx = int(tags[0])
            track = results_getter()[idx]
        except Exception:
            return
        text = self._track_meta_line(track)
        if not text:
            return
        self._show_tooltip_at(text, tree.winfo_pointerx() + 14, tree.winfo_pointery() + 16)

    def _update_lang_buttons(self):
        # v1.4.3: флаги — векторные кнопки; активный язык = акцентный фон
        # (рест-роль тоже меняем, иначе ховер вернёт прежний цвет).
        for btn, active in ((self.lang_ru_btn, self.lang == "ru"),
                            (self.lang_en_btn, self.lang == "en")):
            if active:
                role, rest, hov = "accent_fg", "accent", "accent_hover"
                btn.configure(bg=COLORS["accent"])
            else:
                role, rest, hov = "fg", "bg_tertiary", "hover"
                btn.configure(bg=COLORS["bg_tertiary"])
            btn._fg_role, btn._rest_role, btn._hover_role = role, rest, hov
            try:
                img = vector_photo(self.root, btn._vec_name, btn._vec_size, COLORS[role])
                btn.configure(image=img)
                btn._vec_img = img
            except Exception:
                pass

    def _set_lang(self, lang):
        if self.lang == lang:
            return
        self.lang = lang
        self.config["lang"] = lang
        save_config(self.config)
        self._update_lang_buttons()
        self._rebuild_ui_texts()
        log_info(f"Language changed: {lang}")

    def _rebuild_ui_texts(self):
        # v1.3.32: тексты вкладок — в _tab_texts; на notebook только если
        # страницы сейчас на нём (в Spotify/Nuclear они сняты)
        self._tab_texts.update({"search": self.t("search_tab"), "fav": self.t("fav_tab"),
                                "rec": self.t("rec_tab"), "pl": self.t("pl_tab")})
        if self.notebook.tabs():
            for i, key in enumerate(self._tab_order):
                # v1.4.2: текст вкладки без ведущего эмодзи-глифа (иконка векторная)
                self.notebook.tab(i, text=self._tab_texts[key].split(" ", 1)[-1])
        self.limit_label.configure(text=self.t("limit"))
        self.meta_label.configure(text=self.t("meta"))
        # Плейсхолдер обновляем, но НЕ стираем введённый пользователем запрос
        placeholder = self.t("search_placeholder")
        current = self.search_var.get()
        if not current.strip() or current == self._last_placeholder:
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, placeholder)
            self.search_entry.configure(fg=COLORS["fg_secondary"])
        self._last_placeholder = placeholder
        self.tree.heading("#", text=self.t("col_num"))
        self.tree.heading("artist", text=self.t("col_artist"))
        self.tree.heading("title", text=self.t("col_title"))
        # v1.4.2: колонки-глифы (⏱/📡/♥) — векторные иконки, язык не меняет их
        self._vec_heading(self.tree, "duration", "clock")
        self._vec_heading(self.tree, "src", "radio")
        self._vec_heading(self.tree, "fav", "heart")
        self.fav_tree.heading("#", text=self.t("col_num"))
        self.fav_tree.heading("artist", text=self.t("col_artist"))
        self.fav_tree.heading("title", text=self.t("col_title"))
        self._vec_heading(self.fav_tree, "duration", "clock")
        self._vec_heading(self.fav_tree, "src", "radio")
        self.fav_count_label.configure(text=self.t("fav_count", len(self.fav_mgr.get_all())))
        # Лента рекомендаций (v1.3.21): вкладка, фильтры, столбец «Почему» и строки
        self._tab_texts["rec"] = self.t("rec_tab")
        self.rec_genre_label.configure(text=self.t("rec_genre"))
        self.rec_time_label.configure(text=self.t("rec_time"))
        self.rec_genre_box.configure(values=self._genre_values())
        self.rec_genre_var.set(self._genre_label(self.feed_genre))
        self.rec_time_box.configure(values=self._time_values())
        self.rec_time_var.set(self._time_label(self.feed_time))
        self.rec_tree.heading("reason", text=self.t("rec_col_reason"))
        self._render_feed_rows()
        if self._feed_results:
            self.rec_count_label.configure(text=self.t("rec_count", len(self._feed_results)))
        elif self._feed_loaded:
            self.rec_count_label.configure(text=self.t("rec_empty"))
        self.feed_context.entryconfigure(0, label=self.t("context_play"))
        self.feed_context.entryconfigure(1, label=self.t("context_add"))
        self.feed_context.entryconfigure(2, label=self.t("context_artist"))
        self.feed_context.entryconfigure(3, label=self.t("info"))
        self.feed_context.entryconfigure(4, label=self.t("context_copy"))  # v1.3.29
        self.feed_context.entryconfigure(5, label=self.t("radio_by_track"))  # v1.4.0
        self.feed_context.entryconfigure(6, label=self.t("export_save"))     # v1.4.0
        # Тултипы обновлять не нужно — текст берётся из ключа в момент наведения
        self.search_context.entryconfigure(0, label=self.t("context_add"))
        self.search_context.entryconfigure(1, label=self.t("context_play"))
        self.search_context.entryconfigure(2, label=self.t("context_artist"))
        self.search_context.entryconfigure(3, label=self.t("info"))
        self.search_context.entryconfigure(4, label=self.t("context_copy"))  # v1.3.29
        self.search_context.entryconfigure(5, label=self.t("radio_by_track"))  # v1.4.0
        self.search_context.entryconfigure(6, label=self.t("export_save"))     # v1.4.0
        self.fav_context.entryconfigure(0, label=self.t("context_play"))
        self.fav_context.entryconfigure(1, label=self.t("context_remove"))
        self.fav_context.entryconfigure(2, label=self.t("context_artist"))
        self.fav_context.entryconfigure(3, label=self.t("info"))
        self.fav_context.entryconfigure(4, label=self.t("context_copy"))  # v1.3.29
        self.fav_context.entryconfigure(5, label=self.t("radio_by_track"))  # v1.4.0
        self.fav_context.entryconfigure(6, label=self.t("export_save"))     # v1.4.0
        # v1.3.32: подписи навигации сайдбара Spotify и заголовок Очереди
        for _nav_key, _nav_btn in getattr(self, "sp_nav", {}).items():
            _nav_btn.configure(text=self._nav_label(_nav_key))
        if getattr(self, "queue_head", None) is not None:
            self.queue_head.configure(text=self.t("queue_title"))
        # v1.3.29: меню трека плейлиста тоже пятипунктовое
        try:
            self.pl_context.entryconfigure(0, label=self.t("pl_ctx_play"))
            self.pl_context.entryconfigure(1, label=self.t("pl_ctx_fav"))
            self.pl_context.entryconfigure(2, label=self.t("pl_ctx_remove"))
            self.pl_context.entryconfigure(3, label=self.t("pl_ctx_info"))
            self.pl_context.entryconfigure(4, label=self.t("context_copy"))
            self.pl_context.entryconfigure(5, label=self.t("radio_by_track"))  # v1.4.0
            self.pl_context.entryconfigure(6, label=self.t("export_save"))     # v1.4.0
        except Exception:
            pass
        # v1.4.0: меню Очереди Nuclear
        try:
            self.queue_context.entryconfigure(0, label=self.t("context_play"))
            self.queue_context.entryconfigure(1, label=self.t("radio_by_track"))
            self.queue_context.entryconfigure(2, label=self.t("export_save"))
        except Exception:
            pass
        # Карточка метаданных: перерисовать на текущем языке (без перекачки обложки)
        if getattr(self, "_last_meta", None):
            self._apply_metadata(self._last_meta, with_cover=False)
        # Панель текста песни: подписи на текущем языке
        if self._lyrics_open and self.lyrics_panel is not None:
            try:
                self.lyrics_panel.refresh_texts()
            except tk.TclError:
                pass
        # Эквалайзер: подписи пресетов локализованы
        self.refresh_eq_combo()
        # v1.4.2: тексты постоянного окна «Звук» обновляем под текущий язык
        for w, key_i18n in getattr(self, "_sound_i18n", []):
            try:
                w.configure(text=self.t(key_i18n))
            except tk.TclError:
                pass
        if not self.player.is_playing and not self.player.is_paused:
            if self._resume_pending:
                # ⏵ карточка возобновления не должна затираться «Ничего не играет»
                last = self.config.get("playback", {}).get("last", {}).get("track", {})
                self.track_label.configure(text=self.t("resume_card", str(last.get("title", ""))[:70]))
            else:
                self.track_label.configure(text=self.t("nothing_playing"))
            self.artist_label.configure(text=self.t("dash"))
            self.status_label.configure(text=self.t("ready"))

    def _make_placeholder_photo(self, size):
        """Заглушка обложки в цвете темы (PhotoImage — только в главном потоке)."""
        try:
            hexc = COLORS["bg_tertiary"].lstrip("#")
            rgb = tuple(int(hexc[i:i + 2], 16) for i in (0, 2, 4))
            img = Image.new("RGB", (size, size), color=rgb)
            return ImageTk.PhotoImage(img)
        except Exception as e:
            log_error("Cover placeholder", e)
            return None

    def _set_default_cover(self):
        """Заглушка в цвете темы. Вызывается при старте, при остановке и при смене темы,
        пока не появилась настоящая обложка (_cover_is_real)."""
        photo = self._make_placeholder_photo(COVER_SIZE)
        if photo:
            self.cover_photo = photo
            self.cover_label.configure(image=self.cover_photo)

    def _set_source_badge(self, source, active=True):
        """Бейдж источника в карточке метаданных (цвет — фирменный цвет сервиса).
        Последнее состояние запоминается — смена темы перекрашивает бейдж."""
        self._badge_state = (source or "", active)
        if not source:
            self.meta_src_label.configure(text="", bg=COLORS["bg_secondary"])
            return
        name, bg, fg = src_badges().get(source, (source.upper(), COLORS["bg_tertiary"], COLORS["fg_secondary"]))
        if not active:
            bg, fg = COLORS["bg_tertiary"], COLORS["fg_secondary"]
        self.meta_src_label.configure(text=name, bg=bg, fg=fg)

    def _artist_line(self, track):
        """Строка «Исполнитель • Жанр» без пустых кусков."""
        parts = [track.get("artist", "")]
        if track.get("genre"):
            parts.append(str(track["genre"]))
        return "  •  ".join(p for p in parts if p) or self.t("dash")

    def _on_search_focus(self, focused):
        placeholder = self._last_placeholder
        if focused:
            if self.search_entry.get() == placeholder:
                self.search_entry.delete(0, tk.END)
                self.search_entry.configure(fg=COLORS["fg"])
        else:
            if not self.search_entry.get().strip():
                self.search_entry.insert(0, placeholder)
                self.search_entry.configure(fg=COLORS["fg_secondary"])

    def _on_search_change(self, *args):
        if self._search_after_id:
            self.root.after_cancel(self._search_after_id)
        q = self.search_var.get().strip()
        if len(q) >= 3 and q != self._last_placeholder:
            self._search_after_id = self.root.after(600, self.do_search)
        # v1.4.19: подсказка пустого поиска гаснет, как только начали печатать
        self._update_search_empty()

    def _on_source_change(self, event=None):
        """Рамка поля поиска подсвечивается ФИРМЕННЫМ цветом сервиса —
        он не зависит от темы (бренд есть бренд)."""
        src = self.source_var.get()
        color = BRAND_COLORS.get(src.lower(), COLORS["accent"])
        self.search_entry.configure(highlightcolor=color)
        log_info(f"Audio source: {src}")

    def _on_meta_source_change(self, event=None):
        name = self.meta_source_var.get()
        mapping = {self.t("meta_auto"): "auto", "Deezer": "deezer", "iTunes": "itunes",
                   "MusicBrainz": "musicbrainz", self.t("meta_off"): "off"}
        val = mapping.get(name, "auto")
        self._meta_source_key = val
        self.config.setdefault("metadata", {})["source"] = val
        save_config(self.config)
        log_info(f"Metadata source: {name}")

    def _get_limit(self):
        try:
            lim = int(self.limit_var.get().strip())
            return max(1, min(100, lim))
        except:
            return 15

    def _on_progress_click(self, ratio):
        pos, dur = self.player.get_progress()
        if dur > 0:
            new_pos = ratio * dur
            self.player.seek(new_pos)
            # Мгновенная синхронизация UI
            self.progress_bar.set_value(ratio)
            self.progress_label.configure(text=self._fmt_time(new_pos) + " / " + self._fmt_time(dur))
            self.status_label.configure(text=f"➤ {self._fmt_time(new_pos)}")
            self.root.after(1000, lambda: self._restore_status())

    def _fmt_time(self, sec):
        s = int(sec)
        return f"{s//60}:{s%60:02d}"

    # ============================================================
    # FAVORITES
    # ============================================================
    def refresh_favorites(self):
        for item in self.fav_tree.get_children():
            self.fav_tree.delete(item)
        tracks = self.fav_mgr.get_all()
        self._fav_results = tracks
        lbl_map = SOURCE_LABELS
        for i, t in enumerate(tracks, 1):
            lbl = lbl_map.get(t.get("source", ""), "?")
            # .get() вместо прямых индексаций: запись без какого-то поля
            # (старый JSON/ручная правка) не должна ронять всю вкладку
            artist = str(t.get("artist") or "Unknown")
            title = str(t.get("title") or "Unknown")
            dur = str(t.get("duration_str") or "0:00")
            self.fav_tree.insert("", tk.END, values=(i, artist, title, dur, lbl),
                                 tags=(str(i-1), "even" if (i-1) % 2 == 0 else "odd"))
        self.fav_count_label.configure(text=self.t("fav_count", len(tracks)))
        # Не затираем статус «Сейчас играет» / «Добавлено: ...» при воспроизведении
        if not (self.player.is_playing or self.player.is_paused):
            sc_ok = self.t("status_ok") if self.sc_api.client_id else self.t("status_no")
            self.status_label.configure(
                text=f"SC:{sc_ok} BC:OK YT:OK DZ:OK iT:OK AU:OK HT:OK CC:OK | Meta:ON | ♥:{len(tracks)} | ✨:{len(self._feed_results)} | Cache:{get_cache_size_mb()}MB"
            )
        self._highlight_playing()

    def _on_tree_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        col = self.tree.identify_column(event.x)
        # Tcl 9 может возвращать "6" вместо "#6"
        if col not in ("#6", "6"):
            return
        row = self.tree.identify_row(event.y)
        if not row:
            return
        self.tree.selection_set(row)
        idx = int(self.tree.item(row).get("tags", ["0"])[0])
        if idx < 0 or idx >= len(self.current_results):
            return
        track = self.current_results[idx]
        if self.fav_mgr.is_favorite(track):
            if self.fav_mgr.remove_by_track(track):
                self.tree.set(row, "fav", FA["fav_remove"])
                self.status_label.configure(text=self.t("fav_removed", track['title'][:30] + "..."))
                self.refresh_favorites()
        else:
            if self.fav_mgr.add(track):
                self.tree.set(row, "fav", FA["fav_add"])
                self.status_label.configure(text=self.t("fav_added", track['title'][:30] + "..."))
                self.refresh_favorites()
            else:
                self.status_label.configure(text=self.t("fav_already", track['title'][:30] + "..."))

    def _show_search_context(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
            idx = int(self.tree.item(row).get("tags", ["0"])[0])
            track = self.current_results[idx] if 0 <= idx < len(self.current_results) else None
            self._ctx_last_track = track
            if track and self.fav_mgr.is_favorite(track):
                self.search_context.entryconfigure(0, label=self.t("context_remove"))
            else:
                self.search_context.entryconfigure(0, label=self.t("context_add"))
            self.search_context.post(event.x_root, event.y_root)

    def _add_selected_to_fav(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
        if idx < 0 or idx >= len(self.current_results):
            return
        track = self.current_results[idx]
        if self.fav_mgr.is_favorite(track):
            if self.fav_mgr.remove_by_track(track):
                self.tree.set(sel[0], "fav", FA["fav_remove"])
                self.status_label.configure(text=self.t("fav_removed", track['title'][:30] + "..."))
                self.refresh_favorites()
        else:
            if self.fav_mgr.add(track):
                self.tree.set(sel[0], "fav", FA["fav_add"])
                self.status_label.configure(text=self.t("fav_added", track['title'][:30] + "..."))
                self.refresh_favorites()

    def _play_selected_search(self):
        self._on_track_double_click()

    def play_all_favorites(self):
        tracks = self.fav_mgr.get_all()
        if not tracks:
            self.status_label.configure(text=self.t("fav_empty"))
            return
        self.current_results = tracks
        self.playlist_context = "favorites"
        self._failed_keys.clear()
        self.play_track(0)

    def _on_fav_double_click(self, event=None):
        sel = self.fav_tree.selection()
        if not sel:
            return
        idx = int(self.fav_tree.item(sel[0]).get("tags", ["0"])[0])
        tracks = self._fav_results if self._fav_results else self.fav_mgr.get_all()
        self.current_results = tracks
        self.playlist_context = "favorites"
        self._failed_keys.clear()
        self.play_track(idx)

    def remove_selected_favorite(self):
        sel = self.fav_tree.selection()
        if not sel:
            return
        idx = int(self.fav_tree.item(sel[0]).get("tags", ["0"])[0])
        tracks = self._fav_results or self.fav_mgr.get_all()
        title = tracks[idx]["title"][:30] if 0 <= idx < len(tracks) else ""
        if self.fav_mgr.remove(idx):
            self.refresh_favorites()
            self._refresh_search_hearts()
            self.status_label.configure(text=self.t("fav_removed", title + "..." if title else ""))

    def _refresh_search_hearts(self):
        for item in self.tree.get_children():
            tags = self.tree.item(item, "tags")
            if tags:
                try:
                    idx = int(tags[0])
                    if 0 <= idx < len(self.current_results):
                        heart = FA["fav_add"] if self.fav_mgr.is_favorite(self.current_results[idx]) else FA["fav_remove"]
                        self.tree.set(item, "fav", heart)
                except:
                    pass

    def _track_key_of_item(self, obj):
        """Ключ для подсветки: в дереве плейлиста лежат ПУНКТЫ (artist/title/
        matched), а не треки — ключ берём из подобранного трека."""
        if isinstance(obj, dict) and obj.get("matched") and not obj.get("source"):
            return self._track_key(obj["matched"])
        if isinstance(obj, dict) and obj.get("local_path") and not obj.get("source"):
            return self._track_key({"source": "local", "id": "local:" + os.path.basename(obj["local_path"])})
        return self._track_key(obj)

    def _highlight_playing(self):
        """Подсвечивает играющий трек в деревьях поиска и избранного.
        Сохраняет зебру-тег строки (цвет фона чётных строк)."""
        playing_key = None
        if self.player.is_playing and 0 <= self.current_track_idx < len(self.current_results):
            playing_key = self._track_key(self.current_results[self.current_track_idx])
        extra = []
        st = getattr(self, "_artist_win", None)
        if st and st.get("window") is not None:
            try:
                if st["window"].winfo_exists():
                    extra.append((st["tree"], st.get("tracks") or []))
            except Exception:
                pass
        for tree, results in ((self.tree, self.current_results), (self.fav_tree, self._fav_results),
                              (self.rec_tree, self._feed_results),
                              (self.pl_track_tree, self._pl_entries)) + tuple(extra):
            try:
                tree.tag_configure("playing", foreground=COLORS["accent"])
                for item in tree.get_children():
                    tags = tree.item(item, "tags") or ()
                    if not tags:
                        continue
                    data_idx = tags[0]
                    try:
                        tr = results[int(data_idx)]
                        is_playing = playing_key is not None and self._track_key_of_item(tr) == playing_key
                    except Exception:
                        is_playing = False
                    zebra = "even" if int(data_idx) % 2 == 0 else "odd"
                    new_tags = (str(data_idx), zebra) + (("playing",) if is_playing else ())
                    if tuple(tags) != new_tags:
                        tree.item(item, tags=new_tags)
            except Exception:
                continue
        # v1.3.32: панель Очереди (Nuclear) перерисовывается вместе с подсветкой —
        # единая точка «список/позиция изменились»
        self._refresh_queue_panel()
        # v1.4.19: обводка играющего в сетке обложек
        try:
            self._grid_refresh_rings()
        except Exception:
            pass

    def clear_favorites(self):
        if not self.fav_mgr.get_all():
            return
        if messagebox.askyesno(self.t("confirm_title"), self.t("confirm_clear")):
            self.fav_mgr.clear()
            self.refresh_favorites()
            self._refresh_search_hearts()
            self.status_label.configure(text=self.t("fav_cleared"))

    # ============================================================
    # ПЛЕЙЛИСТЫ (v1.3.28): импорт из сервисов (YouTube/Spotify/Deezer),
    # файлов (M3U/PLS/XSPF/CSV/TXT/JSON) и вставленного текста; подбор
    # треков в источниках плеера идёт в фоне, matched-треки играются
    # как обычная очередь. Локальные mp3 из M3U/XSPF играются напрямую.
    # ============================================================
    def refresh_playlists(self):
        """Перестраивает левый список плейлистов + правую таблицу треков."""
        for item in self.pl_tree.get_children():
            self.pl_tree.delete(item)
        lists = self.pl_mgr.get_all()
        for i, p in enumerate(lists):
            self.pl_tree.insert("", tk.END, values=(p["name"], len(p["entries"])),
                                tags=(p["id"], "even" if i % 2 == 0 else "odd"))
            if p["id"] == self._pl_selected_id:
                self.pl_tree.selection_set(self.pl_tree.get_children()[-1])
        if self._pl_selected_id and not any(p["id"] == self._pl_selected_id for p in lists):
            self._pl_selected_id = None
        self.pl_count_label.configure(text=self.t("pl_count", len(lists)))
        self._refresh_pl_tracks()
        # Статус-бар: счётчик плейлистов рядом с ♥/✨, если не играет музыка
        # (status_label создаётся позже вкладки — на ранних вызовах пропускаем)
        sl = getattr(self, "status_label", None)
        if sl is not None and not (self.player.is_playing or self.player.is_paused):
            sc_ok = self.t("status_ok") if self.sc_api.client_id else self.t("status_no")
            sl.configure(
                text=f"SC:{sc_ok} BC:OK YT:OK DZ:OK iT:OK AU:OK HT:OK CC:OK | Meta:ON | "
                     f"♥:{len(self.fav_mgr.get_all())} | ♫:{len(lists)} | ✨:{len(self._feed_results)} | "
                     f"Cache:{get_cache_size_mb()}MB"
            )

    def _pl_selected_playlist(self):
        """Плейлист, выбранный в левом списке (копия), или None."""
        if not self._pl_selected_id:
            return None
        return self.pl_mgr.get(self._pl_selected_id)

    def _pl_status_text(self, entry):
        """Подпись в колонке «статус»: что с пунктом плейлиста."""
        if entry.get("stream"):
            return self.t("pl_stream")
        if entry.get("local_path"):
            return self.t("pl_status_local")
        m = entry.get("matched")
        if m and m.get("source"):
            return self.t("pl_status_found", SOURCE_LABELS.get(m.get("source"), m.get("source")))
        return self.t("pl_status_none")

    def _refresh_pl_tracks(self):
        for item in self.pl_track_tree.get_children():
            self.pl_track_tree.delete(item)
        pl = self._pl_selected_playlist()
        if not pl:
            self._pl_entries = []
            self.pl_tracks_count_label.configure(text=self.t("pl_empty"))
            return
        self._pl_entries = pl["entries"]
        matched_n = 0
        for i, e in enumerate(pl["entries"], 1):
            m = e.get("matched") or {}
            artist = str(e.get("artist") or (m.get("artist") if m else "") or "Unknown")
            title = str(e.get("title") or (m.get("title") if m else "") or "Unknown")
            dur = str(e.get("duration_str") or (m.get("duration_str") if m else "") or "0:00")
            if m:
                matched_n += 1
            tags = (str(i - 1), "even" if (i - 1) % 2 == 0 else "odd")
            if not m and not e.get("local_path") and not e.get("stream"):
                tags += ("missed",)
            self.pl_track_tree.insert("", tk.END, values=(i, artist, title, dur,
                                                          self._pl_status_text(e)), tags=tags)
        self.pl_tracks_count_label.configure(text=self.t("pl_tracks", len(pl["entries"]), matched_n))
        self._highlight_playing()

    def _on_pl_list_select(self, event=None):
        sel = self.pl_tree.selection()
        if not sel:
            return
        tags = self.pl_tree.item(sel[0]).get("tags") or []
        if tags:
            self._pl_selected_id = tags[0]
            self._refresh_pl_tracks()

    def _show_pl_list_context(self, event):
        row = self.pl_tree.identify_row(event.y)
        if row:
            self.pl_tree.selection_set(row)
            self._on_pl_list_select()
            self.pl_list_context.post(event.x_root, event.y_root)

    def _show_pl_track_context(self, event):
        row = self.pl_track_tree.identify_row(event.y)
        if row:
            self.pl_track_tree.selection_set(row)
            self._ctx_last_track = self._ctx_track_for(self.pl_track_tree, event)
            self.pl_context.post(event.x_root, event.y_root)

    # ---------- импорт ----------

    def _open_pl_import_dialog(self):
        win = tk.Toplevel(self.root)
        win.title(self.t("pl_dlg_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.resizable(False, False)
        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w
        win.bind("<Destroy>", lambda e: setattr(self, "_dialog_themed", []) if e.widget is win else None)

        file_var = tk.StringVar()
        url_var = tk.StringVar()

        dlg(tk.Label(win, text=self.t("pl_dlg_url_lbl"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(9), anchor="w"),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(14, 2))
        url_entry = dlg(tk.Entry(win, textvariable=url_var, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                          insertbackground=COLORS["fg"], font=ui_font(10), relief=tk.FLAT,
                          highlightthickness=1, highlightcolor=COLORS["accent"],
                          highlightbackground=COLORS["border"]),
                        bg="bg_tertiary", fg="fg", insertbackground="fg",
                        highlightbackground="border")
        url_entry.pack(fill="x", padx=16, ipady=4)

        dlg(tk.Label(win, text=self.t("pl_dlg_file_lbl"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(9), anchor="w"),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(10, 2))
        frow = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        frow.pack(fill="x", padx=16)
        file_lbl = dlg(tk.Label(frow, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                     font=ui_font(9), anchor="w"),
                     bg="bg", fg="fg")
        file_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        def pick_file():
            p = filedialog.askopenfilename(
                title=self.t("pl_dlg_file_btn"),
                filetypes=[("Playlists", "*.m3u *.m3u8 *.pls *.xspf *.csv *.txt *.json"),
                           ("All files", "*.*")])
            if p:
                file_var.set(p)
                file_lbl.configure(text=os.path.basename(p))
        self._make_fa_btn(frow, self.t("pl_dlg_file_btn"), pick_file,
                          font=ui_font(9)).pack(side=tk.RIGHT)

        dlg(tk.Label(win, text=self.t("pl_dlg_text_lbl"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(9), anchor="w"),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(10, 2))
        text_box = dlg(tk.Text(win, width=64, height=8, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                       insertbackground=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                       highlightthickness=1, highlightcolor=COLORS["accent"],
                       highlightbackground=COLORS["border"], wrap="word"),
                       bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border")
        text_box.pack(fill="x", padx=16)

        dlg(tk.Label(win, text=self.t("pl_dlg_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(8), anchor="w", justify=tk.LEFT, wraplength=560),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(8, 0))

        status_lbl = dlg(tk.Label(win, text="", bg=COLORS["bg"], fg=COLORS["accent"],
                       font=ui_font(9), anchor="w", wraplength=560),
                       bg="bg", fg="accent")
        status_lbl.pack(fill="x", padx=16, pady=(6, 0))

        brow = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        brow.pack(fill="x", padx=16, pady=(10, 14))

        def do_import():
            path = file_var.get().strip()
            url = url_var.get().strip()
            text = text_box.get("1.0", "end").strip()
            if not path and not url and not text:
                return
            import_btn.configure(state="disabled")
            status_lbl.configure(text=self.t("pl_importing"))
            self.status_label.configure(text=self.t("pl_importing"))

            def worker():
                name, entries, source = (None, [], None)
                try:
                    if path:
                        name, entries, source = pl_from_file(path)
                    elif url:
                        name, entries, source = pl_from_url(url, yt_playlist_fn=self.yt_api.get_playlist)
                    else:
                        name, entries, source = pl_from_text(text)
                except Exception as e:
                    log_error("Playlist import", e)
                    name, entries, source = None, [], None

                def done():
                    import_btn.configure(state="normal")
                    if not entries:
                        msg = self.t("pl_import_fail", (name or "")[:120] or self.t("pl_import_empty"))
                        status_lbl.configure(text=msg)
                        self.status_label.configure(text=msg)
                        return
                    pl_id = self.pl_mgr.create(name, entries, source=source or "manual",
                                               source_url=url if url else "")
                    if not pl_id:
                        status_lbl.configure(text=self.t("pl_import_fail", self.t("pl_import_empty")))
                        return
                    self._pl_selected_id = pl_id
                    self.refresh_playlists()
                    self._highlight_playing()
                    msg = self.t("pl_import_ok", str(name)[:60], len(entries))
                    status_lbl.configure(text=msg)
                    self.status_label.configure(text=msg)
                    win.after(1200, win.destroy)
                self._ui(done)
            threading.Thread(target=worker, daemon=True).start()

        import_btn = self._make_fa_btn(brow, self.t("pl_dlg_import"), do_import,
                                       font=ui_font(10), accent=True)
        import_btn.pack(side=tk.RIGHT)
        self._make_fa_btn(brow, self.t("pl_dlg_cancel"), win.destroy,
                          font=ui_font(10)).pack(side=tk.RIGHT, padx=(0, 8))

        # живая тема/локализация у диалога уже подключены через _dialog_themed
        win.update_idletasks()
        try:
            x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - win.winfo_height()) // 2
            win.geometry(f"+{max(0, x)}+{max(0, y)}")
        except Exception:
            pass
        url_entry.focus_set()

    # ---------- подбор треков (матчинг) ----------

    def _pl_toggle_match(self):
        if self._pl_matching:
            # Финальное сообщение покажет _pl_match_finished — «Подбор остановлен»
            self._pl_match_cancel = True
            return
        pl = self._pl_selected_playlist()
        if not pl:
            self.status_label.configure(text=self.t("pl_no_sel"))
            return
        self._pl_match_seq += 1
        seq = self._pl_match_seq
        self._pl_matching = True
        self._pl_match_cancel = False
        self.pl_match_btn.configure(text=self.t("pl_stop"))
        self.status_label.configure(text=self.t("pl_match_start"))
        threading.Thread(target=self._pl_match_worker, args=(pl["id"], seq), daemon=True).start()

    def _pl_match_worker(self, pl_id, seq):
        """Фоновый подбор: по одному пункту, ход прогресса — через _ui().
        Отмена (кнопка «Стоп»/импорт нового плейлиста) — между треками.
        Не найденные пункты запоминаются в failed — без этого ненайденный
        трек выбирался бы бесконечно (зацикливание воркера на одном пункте)."""
        total, done, found = 0, 0, 0
        failed = set()
        try:
            while True:
                if self._pl_match_cancel or seq != self._pl_match_seq:
                    break
                p = self.pl_mgr.get(pl_id)
                if not p:
                    break
                target = next((i for i, e in enumerate(p["entries"])
                               if not e.get("matched") and not e.get("local_path")
                               and not e.get("stream") and i not in failed), None)
                if target is None:
                    break
                e = p["entries"][target]
                total = len(p["entries"])
                matched = pl_match_entry(e, yt_api=self.yt_api, dz_api=self.dz_api,
                                         au_api=self.au_api, hh_api=self.hh_api)
                if self._pl_match_cancel or seq != self._pl_match_seq:
                    break
                if matched:
                    self.pl_mgr.set_matched(pl_id, target, matched)
                    found += 1
                else:
                    failed.add(target)
                done += 1
                cur = matched or e
                self._ui(lambda d=done, t=total, c=cur: (
                    self.status_label.configure(
                        text=self.t("pl_match_progress", d, t, str(c.get("title", ""))[:40])),
                    self._refresh_pl_tracks() if self._pl_selected_id == pl_id else None))
        finally:
            self._ui(lambda f=found, d=done: self._pl_match_finished(f, d, seq))

    def _pl_match_finished(self, found, done, seq):
        if seq != self._pl_match_seq:
            return
        stopped = self._pl_match_cancel
        self._pl_matching = False
        self._pl_match_cancel = False
        self.pl_match_btn.configure(text=self.t("pl_match"))
        self._refresh_pl_tracks()
        if stopped:
            self.status_label.configure(text=self.t("pl_match_stopped", found, done))
        else:
            self.status_label.configure(text=self.t("pl_match_done", found, done))
        self._highlight_playing()

    # ---------- воспроизведение ----------

    def _pl_playable_track(self, entry):
        """Пункт плейлиста -> трек, который умеет играть _play_track_worker:
        matched-трек / локальный файл / интернет-стрим. None = играть нельзя."""
        if entry.get("matched"):
            m = entry["matched"]
            if m.get("source") in SOURCE_KEYS and m.get("id"):
                return m
        if entry.get("local_path"):
            p = entry["local_path"]
            if os.path.exists(p):
                return {"id": "local:" + os.path.basename(p), "source": "local",
                        "url": p, "title": entry.get("title") or os.path.basename(p),
                        "artist": entry.get("artist") or "Unknown",
                        "duration": entry.get("duration", 0),
                        "duration_str": entry.get("duration_str") or "0:00",
                        "artwork_url": ""}
        if entry.get("stream") and entry.get("origin_url"):
            return {"id": "stream:" + entry["origin_url"][:80], "source": "stream",
                    "url": entry["origin_url"], "title": entry.get("title") or "Stream",
                    "artist": entry.get("artist") or "Unknown",
                    "duration": 0, "duration_str": "0:00", "artwork_url": ""}
        return None

    def play_selected_playlist(self):
        pl = self._pl_selected_playlist()
        if not pl:
            self.status_label.configure(text=self.t("pl_no_sel"))
            return
        tracks = [t for e in pl["entries"] if (t := self._pl_playable_track(e))]
        if not tracks:
            self.status_label.configure(text=self.t("pl_no_matched"))
            return
        unmatched = len(pl["entries"]) - len(tracks)
        self.current_results = tracks
        self.playlist_context = "search"
        self.current_track_idx = -1
        self._failed_keys.clear()
        self.play_track(0)
        self.status_label.configure(text=self.t("pl_play_ok", pl["name"][:40], len(tracks), unmatched))

    def _on_pl_track_double_click(self, event=None):
        sel = self.pl_track_tree.selection()
        if not sel:
            return
        tags = self.pl_track_tree.item(sel[0]).get("tags") or ["0"]
        idx = int(tags[0])
        pl = self._pl_selected_playlist()
        if not pl or not (0 <= idx < len(pl["entries"])):
            return
        entry = pl["entries"][idx]
        track = self._pl_playable_track(entry)
        if track:
            # Очередь = весь плейлист, старт с выбранного пункта
            tracks = [t for e in pl["entries"] if (t := self._pl_playable_track(e))]
            start = next((i for i, t in enumerate(tracks)
                          if self._track_key(t) == self._track_key(track)), 0)
            self.current_results = tracks
            self.playlist_context = "search"
            self._failed_keys.clear()
            self.play_track(start)
            return
        # Не подобран — подбираем этот трек прямо сейчас и играем.
        # Свой счётчик поколений: не трогаем _pl_match_seq, чтобы не отменить
        #/не подвесить фоновый пакетный подбор (кнопка «Стоп» остаётся честной).
        self.status_label.configure(text=self.t("pl_auto_match", entry.get("title", "")[:40]))
        self._pl_auto_seq += 1
        seq = self._pl_auto_seq

        def worker():
            matched = pl_match_entry(entry, yt_api=self.yt_api, dz_api=self.dz_api,
                                     au_api=self.au_api, hh_api=self.hh_api)
            def done():
                # v1.3.30-фикс: сравниваем со СВОИМ счётчиком. Раньше seq брался
                # из _pl_auto_seq, а проверялся против _pl_match_seq (пакетный
                # подбор) — на свежем запуске они не равны, done() всегда
                # выходил по return: найденный трек отбрасывался, двойной клик
                # по неподобранному пункту «подбирает» вечно и не играет.
                if seq != self._pl_auto_seq:
                    return
                if matched:
                    self.pl_mgr.set_matched(pl["id"], idx, matched)
                    self._refresh_pl_tracks()
                    fresh = self._pl_playable_track({"**": None, **entry, "matched": matched})
                    if fresh:
                        self.current_results = [fresh]
                        self.playlist_context = "search"
                        self._failed_keys.clear()
                        self.play_track(0)
                        return
                self.status_label.configure(
                    text=self.t("pl_auto_match_fail", entry.get("title", "")[:40]))
            self._ui(done)
        threading.Thread(target=worker, daemon=True).start()

    # ---------- действия с треком плейлиста ----------

    def _pl_add_track_to_fav(self):
        sel = self.pl_track_tree.selection()
        if not sel:
            return
        tags = self.pl_track_tree.item(sel[0]).get("tags") or ["0"]
        idx = int(tags[0])
        pl = self._pl_selected_playlist()
        if not pl or not (0 <= idx < len(pl["entries"])):
            return
        entry = pl["entries"][idx]
        track = self._pl_playable_track(entry)
        if not track or track.get("source") in ("local", "stream"):
            self.status_label.configure(text=self.t("pl_no_matched"))
            return
        if self.fav_mgr.add(track):
            self.status_label.configure(text=self.t("pl_added_fav", track.get("title", "")[:30] + "..."))
            self.refresh_favorites()
            self._refresh_search_hearts()

    def _pl_remove_track(self):
        sel = self.pl_track_tree.selection()
        if not sel:
            return
        tags = self.pl_track_tree.item(sel[0]).get("tags") or ["0"]
        idx = int(tags[0])
        pl = self._pl_selected_playlist()
        if not pl or not (0 <= idx < len(pl["entries"])):
            return
        title = pl["entries"][idx].get("title", "")
        if self.pl_mgr.remove_entry(pl["id"], idx):
            self._refresh_pl_tracks()
            for item in self.pl_tree.get_children():
                tg = self.pl_tree.item(item, "tags")
                if tg and tg[0] == pl["id"]:
                    vals = list(self.pl_tree.item(item, "values"))
                    vals[1] = len(pl["entries"])
                    self.pl_tree.item(item, values=vals)
            self.status_label.configure(text=self.t("pl_removed", title[:30] + "..."))

    def _show_info_from_playlist(self):
        """«О треке» для подобранного пункта плейлиста (как ПКМ в поиске)."""
        sel = self.pl_track_tree.selection()
        if not sel:
            return
        tags = self.pl_track_tree.item(sel[0]).get("tags") or ["0"]
        idx = int(tags[0])
        pl = self._pl_selected_playlist()
        if not pl or not (0 <= idx < len(pl["entries"])):
            return
        track = self._pl_playable_track(pl["entries"][idx])
        if track:
            self._show_track_info(track)

    # ---------- удаление и экспорт ----------

    def _pl_delete_selected(self):
        pl = self._pl_selected_playlist()
        if not pl:
            self.status_label.configure(text=self.t("pl_no_sel"))
            return
        if messagebox.askyesno(self.t("confirm_title"), self.t("pl_del_confirm", pl["name"][:40])):
            self.pl_mgr.delete(pl["id"])
            self._pl_selected_id = None
            self.refresh_playlists()

    def _pl_export_dialog(self, fmt="m3u"):
        pl = self._pl_selected_playlist()
        if not pl:
            self.status_label.configure(text=self.t("pl_no_sel"))
            return
        exts = {"m3u": [("M3U", "*.m3u"), ("All files", "*.*")],
                "txt": [("TXT", "*.txt"), ("All files", "*.*")],
                "json": [("JSON", "*.json"), ("All files", "*.*")]}
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", pl["name"])[:60] or "playlist"
        path = filedialog.asksaveasfilename(
            defaultextension=f".{fmt}", initialfile=safe, filetypes=exts[fmt])
        if not path:
            return
        try:
            self._pl_export_file(pl, fmt, path)
            self.status_label.configure(text=self.t("pl_export_ok", os.path.basename(path)))
        except Exception as e:
            log_error("Playlist export", e)
            self.status_label.configure(text=self.t("pl_export_fail", str(e)[:80]))

    def _pl_export_file(self, pl, fmt, path):
        """Плейлист -> файл. m3u: #EXTINF + playable url; txt: 'Artist - Title';
        json: полный экспорт LRed (переносится в другой плейлист/плеер)."""
        if fmt == "m3u":
            lines = ["#EXTM3U"]
            for e in pl["entries"]:
                meta = f"{e.get('artist', '')} - {e.get('title', '')}".strip(" -")
                dur_s = max(0, int(e.get("duration", 0) / 1000)) if e.get("duration") else -1
                lines.append(f"#EXTINF:{dur_s},{meta}")
                if e.get("local_path"):
                    lines.append(e["local_path"])
                elif e.get("stream") and e.get("origin_url"):
                    lines.append(e["origin_url"])
                elif e.get("matched"):
                    m = e["matched"]
                    url = m.get("url") or m.get("preview_url") or \
                        (f"https://www.youtube.com/watch?v={m['id']}" if m.get("source") == "youtube"
                         else f"https://open.spotify.com/track/{m.get('id')}" if m.get("source") == "spotify"
                         else "")
                    lines.append(url or f"# NOT FOUND: {meta}")
                else:
                    lines.append(f"# NOT FOUND: {meta}")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        elif fmt == "txt":
            lines = [f"{e.get('artist', '')} - {e.get('title', '')}".strip(" -")
                     for e in pl["entries"]]
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        else:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"name": pl["name"], "source": pl.get("source", ""),
                           "entries": pl["entries"]}, f, indent=1, ensure_ascii=False)


    # ============================================================
    # ЛЕНТА РЕКОМЕНДАЦИЙ (v1.3.21): персональное по избранному +
    # тренды Audius. Сборка — в фоне (GUI не замирает), дедуп и
    # TTL-кэш в recommendations.py (перевкладка не жгут сеть),
    # жанр/период переживают перезапуск (config.feed).
    # ============================================================
    def _genre_values(self):
        """Подписи жанров для комбобокса (ru-локализованные / en-как-значение)."""
        labels = tuple((lbl if self.lang == "ru" else val)
                       for val, lbl, *_rest in FEED_GENRES)
        return (self.t("rec_genre_all"),) + labels

    def _genre_label(self, value):
        if not value:
            return self.t("rec_genre_all")
        if self.lang == "ru":
            for val, lbl, *_rest in FEED_GENRES:
                if val == value:
                    return lbl
        return value

    def _genre_value(self, label):
        """Обратная мапка подписи комбобокса в значение жанра."""
        if label == self.t("rec_genre_all"):
            return ""
        for val, lbl, *_rest in FEED_GENRES:
            if (self.lang == "ru" and lbl == label) or val == label:
                return val
        return ""

    _TIME_KEYS = ("week", "month", "allTime")

    def _time_values(self):
        return tuple(self.t("rec_time_" + (k if k != "allTime" else "all")) for k in self._TIME_KEYS)

    def _time_label(self, value):
        return self.t("rec_time_" + (value if value in ("week", "month") else "all"))

    def _time_value(self, label):
        for k in self._TIME_KEYS:
            if label == self.t("rec_time_" + (k if k != "allTime" else "all")):
                return k
        return "week"

    def _reason_text(self, reason):
        """(ключ-причины, метка) -> локализованный текст столбца «Почему».
        Перевод в момент отрисовки — смена языка переписывает столбец."""
        try:
            key, label = reason
        except Exception:
            return ""
        if key == "similar":
            return self.t("rec_reason_similar", label) if label else self.t("rec_reason_trend")
        if key == "trend":
            return self.t("rec_reason_trend")
        if key == "chart":
            return self.t("rec_reason_chart")
        if key == "htcat":
            return self.t("rec_reason_htcat")
        if key == "genre":
            return self.t("rec_reason_genre", label) if label else self.t("rec_reason_trend")
        if key == "underground":
            return self.t("rec_reason_underground")
        return ""

    def _feed_seeds_and_exclude(self):
        """Семена ленты (v1.3.22): последние избранные + свежие прослушивания
        из истории — раньше семенами были только избранные, и лента «странно»
        отвечала, когда избранное старое или случайное. Исключения: всё
        избранное И вся история — лента не повторяет то, что уже есть в плеере."""
        favs = self.fav_mgr.get_all()
        hist = self.hist_mgr.get_recent(MAX_SEEDS)
        # Дедуп семян по (source, id): избранные важнее — они осознанный вкус
        seeds, seen = [], set()
        for t in favs[-2:] + hist:
            k = self._track_key(t)
            if k and k not in seen:
                seeds.append(t)
                seen.add(k)
            if len(seeds) >= MAX_SEEDS:
                break
        exclude = {self._track_key(t) for t in favs} | self.hist_mgr.keys()
        exclude.discard(())
        return seeds, exclude

    def _on_tab_changed(self, event=None):
        """Ленивая загрузка: лента собирается при первом открытии вкладки.
        Заодно держит _active_tab_key синхронным с выбором в Default —
        чтобы переход в Spotify/Nuclear показал ту же вкладку."""
        try:
            tab = self.notebook.index(self.notebook.select())
            if 0 <= tab < len(self._tab_order):
                self._active_tab_key = self._tab_order[tab]
        except Exception:
            return
        if tab == 2 and not self._feed_loaded and not self._feed_refreshing:
            self._refresh_feed(manual=False)

    def _refresh_feed_manual(self):
        self._refresh_feed(manual=True)

    def _on_feed_filter_change(self, event=None):
        """Смена жанра/периода = немедленная пересборка (как у кнопки ⟳)."""
        self._refresh_feed(manual=True)

    def _refresh_feed(self, manual=False):
        if self._feed_refreshing or not hasattr(self, "rec_tree"):
            return
        self._feed_refreshing = True
        self._feed_seq += 1
        seq = self._feed_seq
        genre = self._genre_value(self.rec_genre_var.get())
        time_range = self._time_value(self.rec_time_var.get())
        self.feed_genre, self.feed_time = genre, time_range
        self.rec_count_label.configure(text=self.t("rec_loading"))
        seeds, exclude = self._feed_seeds_and_exclude()
        feed = self.rec_feed  # worker не трогает Tk: только API и кэш

        def worker():
            try:
                if manual:
                    tracks = feed.refresh(genre=genre, time_range=time_range,
                                          limit=FEED_LIMIT, seeds=seeds, exclude=exclude)
                else:
                    tracks = feed.get_feed(genre=genre, time_range=time_range,
                                           limit=FEED_LIMIT, seeds=seeds, exclude=exclude)
            except Exception as e:
                log_error("Лента: сборка", e)
                tracks = []
            self._ui(lambda: self._feed_done(tracks, seq))

        threading.Thread(target=worker, daemon=True).start()
        if manual:
            # Выбор жанра/периода переживает перезапуск (config.feed)
            try:
                self.config.setdefault("feed", {})["genre"] = genre
                self.config["feed"]["time"] = time_range
                save_config(self.config)
            except Exception as e:
                log_error("Лента: сохранение фильтра", e)

    def _feed_done(self, tracks, seq):
        """Завершение фона: отрисовка строк. Устаревшие поколения отбрасываются."""
        if seq != self._feed_seq:
            return
        self._feed_refreshing = False
        self._feed_loaded = True
        self._feed_results = list(tracks)
        self._render_feed_rows()
        if self._feed_results:
            self.rec_count_label.configure(text=self.t("rec_count", len(self._feed_results)))
        elif getattr(self.rec_feed, "last_errors", None):
            # v1.3.25: пусто И сеть источников ленты падала — не «пусто вообще»
            self.rec_count_label.configure(text=self.t("rec_empty_net"))
        else:
            self.rec_count_label.configure(text=self.t("rec_empty"))
        # Статус-бар: счётчик ленты (как ♥ у избранного), если не играет музыка
        if not (self.player.is_playing or self.player.is_paused):
            sc_ok = self.t("status_ok") if self.sc_api.client_id else self.t("status_no")
            self.status_label.configure(
                text=f"SC:{sc_ok} BC:OK YT:OK DZ:OK iT:OK AU:OK HT:OK CC:OK | Meta:ON | ♥:{len(self.fav_mgr.get_all())} | ✨:{len(self._feed_results)} | Cache:{get_cache_size_mb()}MB"
            )
        self._highlight_playing()

    def _render_feed_rows(self):
        """Строки ленты из self._feed_results (переиспользуется при смене языка)."""
        try:
            for item in self.rec_tree.get_children():
                self.rec_tree.delete(item)
        except tk.TclError:
            return
        lbl_map = SOURCE_LABELS
        for i, tr in enumerate(self._feed_results, 1):
            lbl = lbl_map.get(tr.get("source", ""), "?")
            reason = self._reason_text(tr.get("reason"))
            self.rec_tree.insert("", tk.END,
                                 values=(i, tr.get("artist", ""), tr.get("title", ""),
                                         tr.get("duration_str", ""), lbl, reason),
                                 tags=(str(i - 1), "even" if (i - 1) % 2 == 0 else "odd"))

    def _on_feed_double_click(self, event=None):
        """Играем пункт ленты: она становится очередью (дальше продолжает
        по ленте, как очередь поиска)."""
        sel = self.rec_tree.selection() if hasattr(self, "rec_tree") else ()
        if not sel:
            return
        try:
            idx = int(self.rec_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if not (0 <= idx < len(self._feed_results)):
            return
        self.current_results = list(self._feed_results)
        self.playlist_context = "search"
        self._failed_keys.clear()
        self.play_track(idx)

    def _add_feed_to_fav(self):
        sel = self.rec_tree.selection()
        if not sel:
            return
        try:
            idx = int(self.rec_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if not (0 <= idx < len(self._feed_results)):
            return
        track = self._feed_results[idx]
        if self.fav_mgr.add(track):
            self.refresh_favorites()
            self._refresh_search_hearts()
            self.status_label.configure(text=self.t("fav_added", track["title"][:30] + "..."))
        else:
            self.status_label.configure(text=self.t("fav_already", track["title"][:30] + "..."))

    def _show_info_from_feed(self):
        sel = self.rec_tree.selection()
        if not sel:
            return
        try:
            idx = int(self.rec_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(self._feed_results):
            self._show_track_info(self._feed_results[idx])

    def _show_feed_context(self, event):
        row = self.rec_tree.identify_row(event.y)
        if row:
            self.rec_tree.selection_set(row)
            self._ctx_last_track = self._ctx_track_for(self.rec_tree, event)
            self.feed_context.post(event.x_root, event.y_root)

    _REPEAT_MODES = ("off", "one", "all", "radio")

    def _repeat_mode(self):
        """Текущий режим кнопки 🔁 (v1.4.11): off | one | all | radio.
        Выводится из флагов, а не хранится отдельно — галочки в ⚙ и кнопка
        не могут разойтись: что выключено здесь, перечитается там."""
        if self.repeat_one:
            return "one"
        if self.loop_enabled:
            return "all"
        if self.recommend_on_end:
            return "radio"
        return "off"

    def _toggle_repeat(self):
        """🔁 v1.4.11: цикл из 4 режимов — выкл → повтор трека (1) →
        список по кругу → радио (по концу очередь живёт на похожих треках)
        → выкл. Раньше кнопка умела только вкл/выкл повтора одного трека,
        а цикл и рекомендации были спрятаны в ⚙."""
        mode = self._repeat_mode()
        nxt = self._REPEAT_MODES[(self._REPEAT_MODES.index(mode) + 1) % len(self._REPEAT_MODES)]
        self.repeat_one = (nxt == "one")
        self.loop_enabled = (nxt == "all")
        self.recommend_on_end = (nxt == "radio")
        q = self.config.setdefault("queue", {})
        q["repeat_one"] = self.repeat_one
        q["loop"] = self.loop_enabled
        q["recommend_on_end"] = self.recommend_on_end
        save_config(self.config)
        self._apply_repeat_btn()
        self._ui_set_status(self.t("repeat_mode_" + nxt))
        log_info(f"[PLAY] repeat mode={nxt}")
        # v1.4.12 FIX «песня скипается после смены режима»: queued-файл SDL не
        # сбрасывается сам (даже play() его не трогает) — без пересборки по
        # концу трека сыграл бы СТАРЫЙ queued-файл, и «повтор трека» уводил
        # на следующий трек списка (а включённый список играл тот же)
        self._rebuild_gapless_queue()

    def _rebuild_gapless_queue(self):
        """v1.4.12: очередь gapless под новый режим повтора, без потери позиции.
        Пересборка нужна только когда queued-файл не совпадает с желаемым:
        для 🔁 повтор трека это текущий файл, для остальных — очередь под
        следующий трек ставит фоновый _gapless_prepare_next."""
        try:
            p = self.player
            if not p.is_playing or not self.gapless_enabled or p.speed_enabled():
                return
            pending_path = None
            if getattr(p, "_sdl_queue_pending", False) and p._queued_next:
                pending_path = p._queued_next[0]
            if self.repeat_one:
                desired = p.loaded_file
                if desired and os.path.exists(desired):
                    if pending_path and os.path.exists(pending_path) and pending_path == desired:
                        return  # очередь уже правильная — не дёргаем микшер
                    p.rebuild_queue_for_mode(desired, dict(p.current_track or {}))
                else:
                    # очередь с чужим/мертвым файлом — гасим без пересборки звука:
                    # чистая очередь невозможна без stop/load, а файл пропал —
                    # пусть луп идёт через play_track по факту конца
                    if pending_path:
                        p.rebuild_queue_for_mode(None)
            elif pending_path:
                # режим сменили с повтора на список/радио/выкл: queued-тот же-файл
                # больше не нужен — снимаем его и запускаем обычную подготовку
                p.rebuild_queue_for_mode(None)
            self._kick_gapless_prepare()
        except Exception as e:
            log_error("rebuild gapless queue", e)

    def _kick_gapless_prepare(self):
        """v1.4.12: фоновая подготовка следующего файла очереди вне смены трека
        (после смены режима повтора/цикла). Внутри _gapless_prepare_next сама
        видит занятую очередь и тихо выходит — гонок нет."""
        try:
            threading.Thread(target=self._gapless_prepare_next,
                             args=(dict(self.player.current_track or {}), self._play_seq),
                             daemon=True).start()
        except Exception as e:
            log_error("kick gapless prepare", e)

    def _apply_repeat_btn(self):
        """Подсветка и иконка кнопки 🔁 по режиму (v1.4.11): обычная петля —
        выкл, петля с «1» — повтор трека, петля — список по кругу, антенна —
        радио. Хук в _theme_ui_hooks перекрашивает её при смене темы на лету."""
        if not hasattr(self, "repeat_btn"):
            return
        mode = self._repeat_mode()
        icons = {"off": "repeat", "one": "repeat_one", "all": "repeat", "radio": "radio"}
        try:
            self.repeat_btn._vec_name = icons[mode]
            self.repeat_btn._tooltip_key = "tooltip_repeat_" + mode
        except Exception:
            pass
        if mode == "off":
            self.repeat_btn.configure(bg=COLORS["btn_bg"], fg=COLORS["fg"],
                                      activebackground=COLORS["btn_hover"],
                                      activeforeground=COLORS["fg"])
            self._set_vec_color(self.repeat_btn, "fg")
        else:
            self.repeat_btn.configure(bg=COLORS["accent"], fg=COLORS["accent_fg"],
                                      activebackground=COLORS["accent_hover"],
                                      activeforeground=COLORS["accent_fg"])
            self._set_vec_color(self.repeat_btn, "accent_fg")

    # ============================================================
    # 🔀 ПЕРЕМЕШИВАНИЕ ОЧЕРЕДИ (v1.3.29)
    # Кнопка в панели управления рядом с 🔁. Пока включено, переход к
    # следующему треку (⏭ и естественный конец трека) идёт в случайном
    # порядке, НО каждый трек очереди играется ровно один раз за проход —
    # только когда весь список сыгран, проход начинается заново (по кругу,
    # если включён цикл в ⚙). Состояние — config.queue.shuffle, переживает
    # перезапуск; новый поиск/плейлист = новый проход (список сменился).
    # ============================================================
    def _toggle_shuffle(self):
        self.shuffle_mode = not self.shuffle_mode
        self.config.setdefault("queue", {})["shuffle"] = self.shuffle_mode
        save_config(self.config)
        self._shuffle_played = set()
        self._shuffle_list = None
        self._apply_shuffle_btn()
        self._ui_set_status(self.t("shuffle_on") if self.shuffle_mode else self.t("shuffle_off"))
        log_info(f"[PLAY] shuffle={self.shuffle_mode}")

    def _apply_shuffle_btn(self):
        """Подсветка 🔀 активным акцентом — как у 🔁 (v1.3.23)."""
        if not hasattr(self, "shuffle_btn"):
            return
        if self.shuffle_mode:
            self.shuffle_btn.configure(bg=COLORS["accent"], fg=COLORS["accent_fg"],
                                       activebackground=COLORS["accent_hover"],
                                       activeforeground=COLORS["accent_fg"])
            self._set_vec_color(self.shuffle_btn, "accent_fg")
        else:
            self.shuffle_btn.configure(bg=COLORS["btn_bg"], fg=COLORS["fg"],
                                       activebackground=COLORS["btn_hover"],
                                       activeforeground=COLORS["fg"])
            self._set_vec_color(self.shuffle_btn, "fg")

    def _shuffle_next_index(self, wrap=False):
        """Индекс следующего трека в случайном порядке или None (весь список
        уже сыгран; при wrap=True список пройден заново — новый проход).
        Смена очереди (новый поиск/плейлист/избранное) сбрасывает проход:
        индексы пройденного относятся к другому списку."""
        if self.current_results is not self._shuffle_list:
            self._shuffle_list = self.current_results
            self._shuffle_played = set()
        if wrap:
            self._shuffle_played = set()
        self._shuffle_played.add(self.current_track_idx)
        return pick_shuffle(len(self.current_results), self.current_track_idx,
                            self._shuffle_played)

    # ============================================================
    # ⏱ ТАЙМЕР СНА (v1.3.29)
    # Кнопка в панели управления: 15/30/45/60/90 минут или выключить.
    # Обратный отсчёт живёт подписью рядом с кнопкой (статус-бар постоянно
    # перезаписывается другими сообщениями). По истечении — stop().
    # Таймер сознательно НЕ переживает перезапуск: после открытия плеера
    # «таймер на 60 минут» без спроса останавливать музыку — сюрприз.
    # ============================================================
    def _open_sleep_dialog(self):
        if getattr(self, "_sleep_win", None) is not None:
            try:
                self._sleep_win.lift()
                self._sleep_win.focus_set()
                return
            except tk.TclError:
                self._sleep_win = None
        win = tk.Toplevel(self.root)
        self._sleep_win = win
        win.title(self.t("sleep_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.resizable(False, False)
        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w

        def _destroyed(e=None):
            if e is not None and e.widget is not win:
                return
            self._dialog_themed = []
            if self._sleep_win is win:
                self._sleep_win = None

        win.bind("<Destroy>", _destroyed)
        win.bind("<Escape>", lambda _e: win.destroy())

        dlg(tk.Label(win, text=self.t("sleep_title"), bg=COLORS["bg"], fg=COLORS["fg"],
                     font=ui_font(12, "bold"), anchor="w"),
            bg="bg", fg="fg").pack(fill="x", padx=16, pady=(12, 2))
        dlg(tk.Label(win, text=self.t("sleep_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(9), anchor="w"),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(0, 8))

        btns = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        btns.pack(fill="x", padx=16)
        for mins in SLEEP_CHOICES:
            def _set(m=mins):
                self._set_sleep_timer(m)
                win.destroy()
            dlg(tk.Button(btns, text=self.t("sleep_min", mins), command=_set,
                          bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                          font=ui_font(10), padx=10, pady=4),
                bg="btn_bg", fg="fg").pack(side=tk.LEFT, padx=(0, 6))

        def _off():
            if self._cancel_sleep():
                self._ui_set_status(self.t("sleep_canceled"))
            win.destroy()

        dlg(tk.Button(win, text=self.t("sleep_off"), command=_off,
                      bg=COLORS["btn_bg"], fg=COLORS["fg_secondary"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=10, pady=3),
            bg="btn_bg", fg="fg_secondary").pack(anchor="w", padx=16, pady=(10, 0))

        win.update_idletasks()
        try:
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - win.winfo_reqwidth()) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - win.winfo_reqheight()) // 3)
            win.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _set_sleep_timer(self, minutes):
        """Включить/перепланировать таймер сна на минуты (SLEEP_CHOICES)."""
        self._cancel_sleep()
        self._sleep_deadline = time.monotonic() + int(minutes) * 60
        self._sleep_job = self.root.after(int(minutes) * 60 * 1000, self._sleep_fire)
        self._sleep_tick_loop()
        self._ui_set_status(self.t("sleep_set", minutes))
        log_info(f"[SLEEP] timer set: {minutes} min")

    def _cancel_sleep(self):
        """Выключить таймер сна. True — если он был включён."""
        was_on = self._sleep_deadline is not None or self._sleep_job is not None
        if self._sleep_job:
            try:
                self.root.after_cancel(self._sleep_job)
            except Exception:
                pass
            self._sleep_job = None
        if self._sleep_tick:
            try:
                self.root.after_cancel(self._sleep_tick)
            except Exception:
                pass
            self._sleep_tick = None
        self._sleep_deadline = None
        self._apply_sleep_label()
        return was_on

    def _sleep_tick_loop(self):
        """Тик раз в секунду: обновляем отсчёт у кнопки ⏱."""
        if self._sleep_deadline is None:
            return
        self._apply_sleep_label()
        self._sleep_tick = self.root.after(1000, self._sleep_tick_loop)

    def _sleep_fire(self):
        self._sleep_job = None
        # v1.3.30-фикс: осиротевший тик отменяем через after_cancel. Просто
        # обнулить _sleep_tick мало — уже запланированный after-колбэк сработает;
        # если в этом окне задать новый таймер, появлялась вторая параллельная
        # цепочка тиков (двойные обновления метки, отменялась лишь одна).
        if self._sleep_tick:
            try:
                self.root.after_cancel(self._sleep_tick)
            except Exception:
                pass
        self._sleep_tick = None
        self._sleep_deadline = None
        self._apply_sleep_label()
        if self.player.is_playing or self.player.is_paused:
            self.stop()
        self._ui_set_status(self.t("sleep_fired"))
        log_info("[SLEEP] timer fired — playback stopped")

    def _apply_sleep_label(self):
        if not hasattr(self, "sleep_label"):
            return
        if self._sleep_deadline is None:
            self.sleep_label.configure(text="")
        else:
            self.sleep_label.configure(
                text=f"{FA['sleep']} {fmt_countdown(self._sleep_deadline - time.monotonic())}")

    # ============================================================
    # 📋 КОПИРОВАНИЕ ТРЕКА (v1.3.29)
    # Один пункт «Копировать: исполнитель — трек» в каждом контекстном меню:
    # строка + ссылка уходят в буфер обмена — поделиться треком в мессенджере
    # теперь один клик, а не перепечатывание.
    # ============================================================
    def _copy_track_to_clipboard(self, track):
        text = track_share_text(track)
        if not text:
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
        except Exception as e:
            log_error("Clipboard", e)
            return
        self._ui_set_status(self.t("copied", text[:48] + ("…" if len(text) > 48 else "")))

    def _copy_from_search(self):
        sel = self.tree.selection()
        if not sel:
            return
        try:
            idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(self.current_results):
            self._copy_track_to_clipboard(self.current_results[idx])

    def _copy_from_fav(self):
        sel = self.fav_tree.selection()
        if not sel:
            return
        try:
            idx = int(self.fav_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        tracks = self._fav_results if self._fav_results else self.fav_mgr.get_all()
        if 0 <= idx < len(tracks):
            self._copy_track_to_clipboard(tracks[idx])

    def _copy_from_feed(self):
        sel = self.rec_tree.selection()
        if not sel:
            return
        try:
            idx = int(self.rec_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(self._feed_results):
            self._copy_track_to_clipboard(self._feed_results[idx])

    def _copy_from_playlist(self):
        sel = self.pl_track_tree.selection()
        if not sel:
            return
        pl = self._pl_selected_playlist()
        if not pl:
            return
        try:
            idx = int((self.pl_track_tree.item(sel[0]).get("tags") or ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(pl["entries"]):
            self._copy_track_to_clipboard(pl["entries"][idx])

    # ============================================================
    # ГОРЯЧИЕ КЛАВИШИ ОКНА (v1.3.29)
    # Поля ввода (Entry/Text/Combobox/Spinbox) и кнопки НЕ перехватываются:
    # в поиске Space обязан рисовать пробел, Delete — удалять символ,
    # а на кнопке Space = нажатие кнопки (двойной запуск команды иначе).
    # ============================================================
    def _hotkey_space(self, event=None):
        if is_text_input(self.root.focus_get()):
            return None
        self.toggle_play()
        return "break"

    def _hotkey_next_track(self, event=None):
        if is_text_input(self.root.focus_get()):
            return None
        self.play_next()
        return "break"

    def _hotkey_prev_track(self, event=None):
        if is_text_input(self.root.focus_get()):
            return None
        self.play_prev()
        return "break"

    def _hotkey_volume(self, delta):
        if is_text_input(self.root.focus_get()):
            return None
        try:
            v = min(1.0, max(0.0, float(self.volume_var.get()) + delta))
        except Exception:
            return "break"
        self.volume_var.set(v)
        self._on_volume_change(v)
        self._ui_set_status(self.t("volume_set", int(round(v * 100))))
        self.root.after(1500, lambda: self._restore_status())
        return "break"

    def _hotkey_delete(self, event=None):
        if is_text_input(self.root.focus_get()):
            return None
        try:
            tab = self.notebook.index(self.notebook.select())
        except Exception:
            return None
        if tab == 1:
            self.remove_selected_favorite()
            return "break"
        if tab == 3:
            self._pl_remove_track()
            return "break"
        return None

    def _hotkey_escape(self, event=None):
        # Esc закрывает панель текста песни; галерея тем/настройки/профили
        # артистов закрывают свои окна собственными биндингами Escape.
        if self._lyrics_open:
            self._hide_lyrics_panel()
            return "break"
        return None

    def _hotkey_tab(self, n):
        # v1.3.30-фикс: guard — Ctrl+1..4 не дёргают вкладки, пока пользователь
        # набирает текст в поиске/полях настроек
        if is_typing(self.root.focus_get()):
            return None
        try:
            if n - 1 < len(self._tab_order):
                key = self._tab_order[n - 1]
                if self.layout_key == "default":
                    self.notebook.select(self._tabs[key])
                else:
                    self._nav_to(key)  # v1.3.32: страницы меняются без notebook на экране
        except Exception:
            pass
        return "break"

    def _hotkey_refresh(self, event=None):
        # v1.3.30-фикс: guard от полей ввода (F5 в Entry не запускает поиск)
        if is_typing(self.root.focus_get()):
            return None
        try:
            tab = self.notebook.index(self.notebook.select())
        except Exception:
            return None
        if tab == 2:
            self._refresh_feed_manual()
        elif tab == 0:
            self.do_search()
        return "break"

    # ============================================================
    # ⏵ ВОЗОБНОВЛЕНИЕ ПОСЛЕ ПЕРЕЗАПУСКА (v1.3.29)
    # При выходе (и в памяти до сохранения ⚙) запоминается последний трек
    # целиком (как он записан в истории — со всеми полями источника) и
    # секунда позиции. При следующем запуске очередь = этот трек, карточка
    # показывает «Продолжить: …», ▶/Space стартует с сохранённой секунды.
    # Никто не включает звук сам — пользователь жмёт ▶, когда готов.
    # ============================================================
    def _preload_resume(self):
        if not self.resume_enabled:
            return
        try:
            last = self.config.get("playback", {}).get("last") or {}
        except Exception:
            last = {}
        track = last.get("track") if isinstance(last, dict) else None
        if not isinstance(track, dict) or not track.get("title"):
            return
        if track.get("source") not in SOURCE_KEYS:
            return
        # v1.4.15: вся очередь вместо одного трека (если включено и очередь живая)
        restored = False
        if getattr(self, "queue_restore_enabled", False):
            q = last.get("queue") or []
            if isinstance(q, list) and len(q) > 1:
                tracks = [t for t in q if isinstance(t, dict)
                          and t.get("source") in SOURCE_KEYS and t.get("title")]
                if len(tracks) > 1:
                    self.current_results = tracks
                    try:
                        idx = int(last.get("idx") or 0)
                    except (TypeError, ValueError):
                        idx = 0
                    # текущий — тот, что играл при выходе (поле last.track)
                    cur_key = self._pos_key(track)
                    match = next((i for i, t in enumerate(tracks)
                                  if self._pos_key(t) == cur_key), -1)
                    self.current_track_idx = (match if match >= 0 else
                                              (idx if 0 <= idx < len(tracks) else 0))
                    self.playlist_context = "search"
                    restored = True
        if not restored:
            self.current_results = [track]
            self.current_track_idx = 0
            self.playlist_context = "search"
        # Стримы (радио) живут «в моменте» — позиции у них нет, ищем с нуля
        # v1.3.30-фикс: конвертация под try — ручная правка config.json
        # (position: "abc") раньше валила __init__ и плеер не стартовал.
        try:
            pos = float(last.get("position") or 0)
        except (TypeError, ValueError):
            pos = 0.0
        self._resume_start_at = pos if (track.get("source") != "stream" and pos > 1) else None
        self._resume_pending = True
        if restored and hasattr(self, "queue_tree"):
            try:
                self._refresh_queue_panel()
            except Exception:
                pass
        self.track_label.configure(text=self.t("resume_card", track["title"][:70]))
        self.artist_label.configure(text=self._artist_line(track))
        log_info(f"[RESUME] preload: {track.get('artist', '')} — {track.get('title', '')[:40]} "
                 f"at {self._resume_start_at}s" if self._resume_start_at else "[RESUME] preload track")

    def _resume_hint_text(self):
        if self._resume_start_at:
            return self.t("resume_status", self._fmt_time(self._resume_start_at))
        return self.t("resume_status", "0:00")

    # ============================================================
    # v1.4.15: память позиций треков + обои из обложки трека
    # ============================================================
    def _pos_key(self, track):
        """Стабильный ключ трека для памяти позиций: url или source|artist|title."""
        if not isinstance(track, dict):
            return None
        k = str(track.get("url") or "").strip()
        if not k:
            k = "{}|{}|{}".format(track.get("source", ""), track.get("artist", ""),
                                  track.get("title", "")).strip("|")
        return k or None

    def _remember_position_save(self):
        """Уходящий трек запоминает позицию (клик на другой трек / выход).
        <30 сек или >95% длительности — запись стирается (не дослушал /
        дослушал). Стримы позиций не имеют. Потолок — 200 треков (LRU:
        словарь хранит порядок обращения, старейший вытесняется)."""
        if not getattr(self, "remember_positions", False):
            return
        try:
            track = self.player.current_track or {}
            if not isinstance(track, dict) or track.get("source") == "stream":
                return
            if not track.get("source") or not track.get("title"):
                return
            pos, dur = self.player.get_progress()
            pos = float(pos or 0)
            dur = float(dur or 0)
            key = self._pos_key(track)
            if not key:
                return
            if pos < 30 or (dur > 0 and pos / dur > 0.95):
                self.positions.pop(key, None)
                return
            self.positions.pop(key, None)      # перезапись в конец словаря (LRU)
            self.positions[key] = round(pos, 1)
            while len(self.positions) > 200:
                self.positions.pop(next(iter(self.positions)), None)
        except Exception as e:
            log_error("Position memory: save", e)

    def _remember_position_for(self, idx):
        """Сохранённая позиция трека idx (сек) или None.
        Возобновление последнего трека (⏵ карточка) важнее — оно уже несёт
        свою секунду; стримы пропускаются; «дослушанные» (>95%) не возврат."""
        if not getattr(self, "remember_positions", False):
            return None
        if getattr(self, "_resume_pending", False):
            return None
        try:
            if not (0 <= idx < len(self.current_results)):
                return None
            tr = self.current_results[idx]
            if not isinstance(tr, dict) or tr.get("source") == "stream":
                return None
            pos = float(self.positions.get(self._pos_key(tr)) or 0)
            if pos < 30:
                return None
            dur = float(tr.get("duration") or 0)
            if dur > 0 and pos / dur > 0.95:
                return None
            return round(pos, 1)
        except Exception:
            return None

    def _wallpaper_auto_apply(self, track):
        """Обложка трека -> обои (если включён тумблер «Фон из обложки»).
        Тяжёлое (чтение тегов / скачивание) — в worker-потоке; Tk трогаем
        только через _ui. Ничего не нашлось — обои не трогаем."""
        wp = getattr(self, "_wp", None)
        if not wp or not wp.get("auto") or not isinstance(track, dict):
            return
        if not track.get("title"):
            return
        threading.Thread(target=self._wallpaper_auto_worker,
                         args=(dict(track), self._play_seq), daemon=True).start()

    def _wallpaper_auto_worker(self, track, seq):
        try:
            src = None
            if track.get("source") == "local":
                src = WP.extract_cover(track.get("url") or "",
                                       str(APP_DIR / "backgrounds"))
            elif track.get("artwork_url"):
                src = self._resolve_cover_path(track)   # кэш обложек / скачивание
            if not src or seq != self._play_seq:
                return                                  # трек сменился — тихо уходим
            self._ui(lambda p=str(src): self._wallpaper_auto_set(p))
        except Exception as e:
            log_error("Wallpaper auto", e)

    def _wallpaper_auto_set(self, path):
        wp = getattr(self, "_wp", None)
        if not wp or not wp.get("auto") or not path or not os.path.exists(path):
            return
        if wp.get("auto_path") == path:
            return
        wp["auto_path"] = path
        self._wallpaper_integrate(retint=True)

    def _save_resume_snapshot(self):
        """Снапшот «что играет» для возобновления: вызывается при выходе.
        Данные пишутся в self.config — сам файл сохраняет save_config(),
        который on_close зовёт сразу после этого."""
        try:
            # v1.4.15: пишем точечно в playback — остальные ключи (gapless,
            # remember_positions, positions, restore_queue) больше не затираются
            _pb = self.config.setdefault("playback", {})
            if not self.resume_enabled:
                # Возобновление выключено — последний трек не запоминаем
                _pb.pop("last", None)
                return
            track = self.player.current_track or {}
            if not isinstance(track, dict) or not track.get("source") or not track.get("title"):
                return
            pos, _dur = self.player.get_progress()
            pos = round(float(pos or 0), 1)
            last = {"track": track, "position": pos}
            # v1.4.15: вся очередь (до 50 треков — config.json остаётся лёгким)
            if getattr(self, "queue_restore_enabled", False):
                # v1.4.17: фильтр -> срез 50 -> копирование. Раньше dict(t)
                # копировал ВСЕ треки списка (поиск может вернуть 500) ради
                # записи пятидесяти — лишние аллокации в тике автосейва.
                _qvalid = [t for t in (self.current_results or [])
                           if isinstance(t, dict)][:50]
                q = [dict(t) for t in _qvalid]
                if len(q) > 1:
                    try:
                        idx = int(self.current_track_idx or 0)
                    except (TypeError, ValueError):
                        idx = 0
                    last["queue"] = q
                    last["idx"] = idx if 0 <= idx < len(q) else 0
            _pb["resume"] = True
            _pb["last"] = last
            log_info(f"[RESUME] saved: {track.get('artist', '')} — {track.get('title', '')[:40]} "
                     f"at {pos}s (queue={len(last.get('queue') or [])})")
        except Exception as e:
            log_error("Resume snapshot", e)

    def _autosave_playback(self):
        """v1.4.16: сброс «что играет» на диск БЕЗ выхода из программы.
        Раньше снапшот очереди/позиции писался только в on_close — внезапный
        power off откатывал восстановление к прошлому «чистому» запуску.
        Теперь та же пара вызовов, что в on_close, выполняется прямо во
        время слушания; save_config атомарен (tmp + os.replace + .bak),
        обрыв посреди записи конфиг не портит."""
        self._remember_position_save()
        self._save_resume_snapshot()
        save_config(self.config)

    def _autosave_playback_tick(self):
        """Тик автосейва (вызывается из _schedule_ui_update раз в 250 мс,
        главный поток Tk — те же потоки, что у on_close, гонок нет).

        Пишет ТОЛЬКО при изменениях: пауза без прогресса диск не дёргает.
          - смена трека/очереди (_play_seq, длина списка, idx) — сразу;
          - локальный файл — каждые ~30 с прослушанной позиции
            (int(pos // 30); v1.4.17: было 10 — втрое меньше записей на
            low-end, замер: 0.68 мс CPU и ~41 KB диска на запись);
          - стримы/радио — позиционных записей нет вовсе (позиция стрима
            не восстанавливается, писать её бессмысленно): только смена
            трека/очереди;
          - потеря при обрыве питания ≤ 30 с позиции.
        Любое исключение гасится: тик не должен ронять UI-цикл."""
        try:
            track = self.player.current_track or {}
            if not isinstance(track, dict) or not track.get("title"):
                return
            try:
                pos, _ = self.player.get_progress()
                pos = float(pos or 0)
                if pos != pos:            # NaN-страховка
                    pos = 0.0
            except Exception:
                pos = 0.0
            # v1.4.17: у стрима бакет статичен — растущая позиция не создаёт
            # записей; локальный файл пишет раз в 30 с прослушанного
            pos_bucket = 0 if track.get("source") == "stream" else int(pos // 30)
            sig = (self._play_seq, len(self.current_results or ()),
                   self.current_track_idx, pos_bucket)
            if sig == self._autosave_sig:
                return
            self._autosave_sig = sig
            self._autosave_playback()
        except Exception as e:
            log_error("Autosave tick", e)

    def _on_track_end(self):
        """Трек закончился сам — работает нормальная очередь."""
        # v1.4.6 Last.fm: сколько реально прозвучало — решает правило скроббла
        played = float(getattr(self.player, "last_played_seconds", 0) or 0)
        prev = getattr(self, "_lfm_prev_track", None)
        started = getattr(self, "_lfm_track_started", 0.0)
        self._lfm_scrobble_async(prev, played, started)
        self._ui(self._advance_queue)

    def _advance_queue(self):
        # 🔁 Повтор трека (v1.3.23): трек играет по кругу, очередь не двигается.
        # v1.4.11: мгновенный путь — mixer перезапускает УЖЕ загруженный файл
        # (без кэш-проверок/EQ/ffprobe полного конвейера play_track): раньше
        # каждый круг шёл заново и между повторами стояла пауза с ощущением
        # «песня перекачивается».
        # v1.4.12: ветка больше не зависит от bounds current_track_idx —
        # после смены поиска старый индекс молча выводил луп на чужой трек.
        if self.repeat_one:
            cur = self.player.current_track or {}
            self._ui_set_status(self.t("repeat_again").format(
                str(cur.get("title", ""))[:40]))
            if self.player.replay_current():
                return
            self._repeat_replay_full()
            return
        # 🔀 Перемешивание (v1.3.29): следующий — случайный из ещё не сыгранных;
        # весь список пройден — по кругу в новом порядке (если цикл включён)
        shuffle_exhausted = False
        if self.shuffle_mode and len(self.current_results) > 1:
            idx = self._shuffle_next_index()
            if idx is None and self.loop_enabled:
                idx = self._shuffle_next_index(wrap=True)
                if idx is not None:
                    self._ui_set_status(self.t("loop_start"))
            if idx is not None:
                self.play_track(idx)
                return
            # список сыгран целиком, цикл выключен: линейный «следующий» вернул
            # бы уже сыгранный трек — уходим сразу в конец очереди
            # (рекомендации / стоп)
            shuffle_exhausted = True
        nxt_idx = self.current_track_idx + 1
        if not shuffle_exhausted and 0 <= nxt_idx < len(self.current_results):
            self.play_track(nxt_idx)
            return
        # Конец очереди: цикл / рекомендации (настройки в ⚙)
        if self.current_results and self.loop_enabled:
            self._ui_set_status(self.t("loop_start"))
            self.play_track(0)
            return
        if self.current_results and self.recommend_on_end:
            # Подбор рекомендации — сетевые запросы. В фоне, чтобы GUI не фризил.
            # v1.4.11: сид — не только последний трек, а срез очереди (текущий,
            # середина, первый): «радио любимого» звучит как любимое целиком,
            # а не как бесконечное эхо последней песни.
            self._ui_set_status(self.t("queue_searching"))
            bases = []
            if 0 <= self.current_track_idx < len(self.current_results):
                bases.append(self.current_results[self.current_track_idx])
            if len(self.current_results) > 1:
                mid = len(self.current_results) // 2
                for extra in (self.current_results[mid], self.current_results[0]):
                    if extra is not None and (not bases or self._track_key(extra) != self._track_key(bases[0])):
                        bases.append(extra)
            threading.Thread(target=self._recommend_worker_async, args=(bases,), daemon=True).start()
            return
        log_info("[PLAY] End of playlist")
        self.stop()

    def _repeat_replay_full(self):
        """v1.4.12: полный конвейер повтора, когда мгновенный replay_current не
        удался (файл вытеснен из кэша / микшер пуст). Играем РЕАЛЬНО играющий
        трек — по ключу в текущей очереди, а не по устаревшему индексу: после
        смены поиска старый current_track_idx указывал на чужую строку, и
        «повтор трека» запускал другой трек."""
        track = dict(self.player.current_track or {})
        if not track:
            if 0 <= self.current_track_idx < len(self.current_results):
                self.play_track(self.current_track_idx)
            return
        key = self._track_key(track)
        for i, t in enumerate(self.current_results or []):
            if self._track_key(t) == key:
                self.current_track_idx = i
                self.play_track(i)
                return
        # трека в очереди нет (поиск сменился) — добавим в конец и играем:
        # плеер и так его играет, строка лишь отражает факт
        self.current_results = list(self.current_results or []) + [track]
        self.play_track(len(self.current_results) - 1)

    def _recommend_worker_async(self, base_tracks):
        """Фоновый подбор рекомендации после конца очереди (без фриза GUI).
        base_tracks: список сидов (v1.4.11 — срез очереди) или один трек
        (старые вызовы). При успехе сам запускает воспроизведение;
        при неудаче — stop."""
        if isinstance(base_tracks, dict):
            base_tracks = [base_tracks]
        rec = None
        for base in base_tracks or []:
            if not base:
                continue
            try:
                cand = self._get_recommended(base)
                if cand and self._track_key(cand) not in self._failed_keys:
                    rec = cand
                    break
            except Exception as e:
                log_error("Recommend worker", e)
        if rec is None:
            self._ui(self.stop)
            return
        # v1.3.30-фикс: append и вычисление индекса выполняются в GUI-потоке
        # одним шагом. Раньше append шёл из воркера, а play_track(len(...) - 1)
        # читал список повторно — между двумя шагами главный поток мог подменить
        # current_results новым поиском, и индекс попадал в чужой список
        # (игрался не тот трек) либо вылетал по bounds-check.
        def _rec_apply():
            self.current_results.append(rec)
            self._ui_set_status(self.t("queue_end_rec", rec.get("title", "?")[:35]))
            self.play_track(len(self.current_results) - 1)
        self._ui(_rec_apply)

    # ============================================================
    # SEARCH
    # ============================================================
    # ============================================================
    # TTL-КЭШ РЕЗУЛЬТАТОВ ПОИСКА (v1.3.20)
    # Повторный поиск того же запроса — мгновенно, без похода в сеть:
    # экономит rate-лимиты HearThis и трафик; LRU-капа SEARCH_CACHE_MAX.
    # ============================================================
    @staticmethod
    def _search_cache_key(src, q, limit):
        return (src, q.strip().lower(), limit)

    def _search_cache_get(self, key):
        ent = self._search_cache.get(key)
        if not ent:
            return None
        ts, results = ent
        if time.time() - ts > SEARCH_TTL_SEC:
            self._search_cache.pop(key, None)  # протух
            return None
        # LRU-свежесть: перезаписываем в конец
        self._search_cache.pop(key, None)
        self._search_cache[key] = (ts, results)
        return results, int(time.time() - ts)

    def _search_cache_put(self, key, results):
        self._search_cache[key] = (time.time(), results)
        # Капа: выкидываем самые старые записи
        while len(self._search_cache) > SEARCH_CACHE_MAX:
            oldest = next(iter(self._search_cache))
            self._search_cache.pop(oldest, None)

    def _search_api_map(self):
        """Имя источника из комбобокса -> API-объект (v1.4.11).
        Строится из реестра SOURCES — единого места правды. Раньше здесь
        лежал ручной словарь с ключом «YouTube», а в комбобоксе после
        v1.4.8 источник называется «YouTube Music»: поиск по нему молча
        возвращал пусто (api_map.get -> None)."""
        by_key = {
            "soundcloud": self.sc_api, "bandcamp": self.bc_api,
            "youtube": self.yt_api, "deezer": self.dz_api,
            "itunes": self.it_api, "audius": self.au_api,
            "hearthis": self.hh_api, "ccmixter": self.ccm_api,
        }
        m = {disp: by_key[key] for disp, key, _ in SOURCES if key in by_key}
        m["YouTube"] = self.yt_api   # старые сохранённые значения комбобокса
        return m

    def _search_auto(self, q, limit, seq, seq_p):
        """v1.4.11: один запрос — ВСЕ источники параллельно, слияние
        по кругу (round-robin): по строке от каждого, снова по кругу.
        Дедуп тот же, что и в _show_results. Пустой ответ одного
        источника не мешает остальным."""
        from concurrent.futures import ThreadPoolExecutor
        api_map = self._search_api_map()
        pairs = [(disp, api_map[disp]) for disp, _, _ in SOURCES if api_map.get(disp)]

        def one(_disp, api):
            try:
                return api.search(q, limit=limit) or []
            except Exception as e:
                log_error(f"Auto search {_disp}", e)
                return []

        with ThreadPoolExecutor(max_workers=len(pairs)) as ex:
            results = list(ex.map(lambda p: one(*p), pairs))
        if seq != self._search_seq or seq_p != self._play_seq:
            return None
        merged, seen, songs = [], set(), set()
        queues = [list(r) for r in results]
        ok_sources = sum(1 for q_ in queues if q_)
        # круглосменное слияние: за один проход — по одной строке от каждого
        # источника в порядке реестра SOURCES; дубликаты внутри прохода
        # пропускаются без потери очереди источника
        while queues and len(merged) < limit:
            survivors, took_any = [], False
            for q in queues:
                while q and len(merged) < limit:
                    t = q.pop(0)
                    if not isinstance(t, dict):
                        continue
                    k = (t.get("source"), str(t.get("id"))) if t.get("id") else None
                    sk = self._song_key(t) if hasattr(self, "_song_key") else None
                    if (k and k in seen) or (sk and sk in songs):
                        continue
                    if k:
                        seen.add(k)
                    if sk:
                        songs.add(sk)
                    merged.append(t)
                    took_any = True
                    break          # по одному от источника за круг
                if q:
                    survivors.append(q)
            queues = survivors
            if not took_any:
                break              # всё, что осталось, — дубликаты
        return merged, ok_sources

    def do_search(self):
        # v1.4.1: прямой вызов (Enter / кнопка / F5) глушит висящий дебаунс
        # печати. Иначе через 600 мс рядом со «взрослым» поиском стартует
        # второй по ТОМУ же запросу: оба потока по очереди встраивали
        # результаты в список — каждая песня появлялась дважды.
        if self._search_after_id:
            try:
                self.root.after_cancel(self._search_after_id)
            except Exception:
                pass
            self._search_after_id = None
        # Новое поколение поиска: любой ещё летящий поток предыдущего поиска
        # становится устаревшим и не встроит свой ответ в список. Инкремент ДО
        # кэш-пути — даже мгновенный кэш-ответ отменяет старый поток.
        self._search_seq += 1
        q = self.search_var.get().strip()
        placeholder = self.t("search_placeholder")
        if not q or q == placeholder:
            return
        src = self.source_var.get()
        limit = self._get_limit()
        for item in self.tree.get_children():
            self.tree.delete(item)

        # 1) Свежий TTL-кэш — мгновенно, без сети
        cached = self._search_cache_get(self._search_cache_key(src, q, limit))
        if cached:
            results, age = cached
            self._show_results(results, src)
            self.status_label.configure(
                text=self.t("search_cached", src, len(results), age))
            log_info(f"Search cache hit: {src} '{q[:40]}' ({age}s old)")
            return

        auto = (src == self.t("src_auto_label"))
        if auto:
            self.status_label.configure(text=self.t("searching_auto", q, limit))
        else:
            self.status_label.configure(text=self.t("searching", src, q, limit))
        self.root.update()

        # 2) Сеть: имя источника -> API. Реестр SOURCES — одна таблица
        #    для комбобокса, бейджей и поиска (v1.4.11: api_map строится
        #    из реестра — ручной словарь рассинхронизировался с комбобоксом
        #    и молча ломал поиск по «YouTube Music»)
        api_map = self._search_api_map()

        def thread():
            try:
                if auto:
                    # v1.4.11: все источники параллельно, слияние по кругу
                    packed = self._search_auto(q, limit, seq, seq_p)
                    if packed is None:
                        return
                    res, ok_sources = packed
                else:
                    api = api_map.get(src)
                    res = api.search(q, limit=limit) if api else []
                    ok_sources = 0
                # v1.4.1: устаревший поиск НЕ встраивает ответ. Пока качался
                # этот, пользователь уже запустил новый (Enter, смена запроса
                # или источника) — старый ответ проигрывает новому, а не
                # дописывается ниже него дублирующим блоком.
                if seq != self._search_seq or seq_p != self._play_seq:
                    return
                # Пустая выдача НЕ кэшируется: транзиентный сбой источника
                # не должен держать источник «пустым» все 5 минут TTL
                if res:
                    self._search_cache_put(self._search_cache_key(src, q, limit), res)
                def _show():
                    self._show_results(res, src)
                    if auto and res:
                        self._ui_set_status(self.t("auto_search_note", len(res), ok_sources))
                self._ui(_show)
            except Exception as e:
                log_error(f"Search {src} error", e)
                self._ui(lambda s=src: self.status_label.configure(text=self.t("error_search", s)))
        seq = self._search_seq
        seq_p = self._play_seq
        threading.Thread(target=thread, daemon=True).start()

    def _show_results(self, results, src):
        # v1.4.1: дедуп выдачи. Источники возвращают один и тот же трек
        # дважды (SoundCloud/YouTube регулярно так делают на запросах-
        # именах артистов). Ключ — (source, id); у записи без id —
        # нормализованные «исполнитель + название». Первое вхождение
        # выигрывает, порядок сохраняется: нумерация строк и теги остаются
        # согласованными с current_results (двойной клик -> play_track).
        seen = set()
        uniq = []
        for t in results or []:
            if not isinstance(t, dict):
                continue
            if t.get("id"):
                k = (t.get("source"), str(t.get("id")))
            else:
                k = (t.get("source"),
                     str(t.get("artist", "")).strip().lower(),
                     str(t.get("title", "")).strip().lower())
            if k in seen:
                continue
            seen.add(k)
            uniq.append(t)
        results = uniq
        self.current_results = results
        self.current_track_idx = -1  # новая выдача — старая позиция очереди недействительна
        # v1.3.30-фикс: любой новый поиск = новый проход shuffle. TTL-кэш
        # возвращает ТОТ ЖЕ объект списка — сравнение по ссылке/id() его бы
        # не заметило, и уже «сыгранные» индексы пропускались бы мимо.
        self._shuffle_list = None
        self._shuffle_played = set()
        lbl_map = SOURCE_LABELS
        for i, t in enumerate(results, 1):
            lbl = lbl_map.get(t.get("source", ""), "?")
            # v1.4.6: строки-превью (Deezer/iTunes) помечаются в колонке длительности,
            # чтобы «3:45» у 30-секундного фрагмента не выглядел обманом
            dur = t.get("duration_str", "0:00")
            if t.get("source") in ("deezer", "itunes"):
                dur = self.t("dur_preview", dur)
            heart = FA["fav_add"] if self.fav_mgr.is_favorite(t) else FA["fav_remove"]
            self.tree.insert("", tk.END, values=(i, t["artist"], t["title"], dur, lbl, heart),
                             tags=(str(i-1), "even" if (i-1) % 2 == 0 else "odd"))
        if results:
            self.status_label.configure(
                text=self.t("results", src, len(results), len(self.fav_mgr.get_all()), get_cache_size_mb())
            )
        else:
            self.status_label.configure(text=self.t("no_results", src))
        self._highlight_playing()
        # v1.4.19: вид «Обложки» перестраивается под новую выдачу;
        # подсказка пустого поиска гаснет, когда появились строки
        if self._search_view == "grid":
            self._rebuild_grid()
        else:
            self._update_search_empty()
        log_info(f"Results: {len(results)} from {src}")

    def _on_track_double_click(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
        self.playlist_context = "search"
        self._failed_keys.clear()
        self.play_track(idx)

    # ============================================================
    # v1.4.19: ПОИСК ВИДОМ «ОБЛОЖКИ» — сетка карточек + пустое состояние
    # ============================================================
    def _toggle_search_view(self):
        self._search_view = "grid" if self._search_view == "list" else "list"
        self._apply_search_view(save=True)

    def _apply_search_view(self, save=False):
        """Показывает выбранный вид выдачи: список (дерево) или сетку
        обложек. Иконка тумблера показывает вид, в который ПЕРЕЙДЁТ клик."""
        grid = self._search_view == "grid"
        try:
            if grid:
                self.search_list_frame.pack_forget()
                self.search_grid_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))
                self._rebuild_grid()
            else:
                self.search_grid_frame.pack_forget()
                self.search_list_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))
        except tk.TclError:
            pass
        icon = "list" if grid else "grid"
        img = vector_photo(self.root, icon, 18, COLORS["fg"])
        if img is not None:
            try:
                self.view_btn.configure(image=img)
                self.view_btn._vec_img = img
                self.view_btn._vec_name = icon
            except tk.TclError:
                pass
        if save:
            self.config.setdefault("ui", {})["search_view"] = self._search_view
            save_config(self.config)
        self._update_search_empty()

    def _grid_wheel_handler(self, event):
        delta = getattr(event, "delta", 0) or 0
        if getattr(event, "num", None) == 4 or delta > 0:
            self._grid_canvas.yview_scroll(-2, "units")
        elif getattr(event, "num", None) == 5 or delta < 0:
            self._grid_canvas.yview_scroll(2, "units")
        return "break"

    def _rebuild_grid(self):
        """Перестраивает сетку карточек из current_results (вид «Обложки»).
        Поколение _grid_gen инвалидирует устаревшие загрузки обложек."""
        self._grid_gen += 1
        gen = self._grid_gen
        self._grid_sel = None
        for w in list(self._grid_inner.winfo_children()):
            if w is not self._grid_empty:
                try:
                    w.destroy()
                except tk.TclError:
                    pass
        self._grid_cards = {}
        results = self.current_results or []
        for i, t in enumerate(results):
            self._grid_make_card(i, t)
        self._grid_layout()
        self._grid_load_covers(gen)
        self._update_search_empty()

    def _grid_make_card(self, idx, track):
        # высота карточки определяется содержимым (обложка + подписи):
        # pack_propagate(False) без height схлопывал карточку в полоску
        card = tk.Frame(self._grid_inner, bg=COLORS["bg"],
                        highlightthickness=2, highlightbackground=COLORS["border"],
                        highlightcolor=COLORS["border"], cursor="hand2")
        cover = tk.Label(card, bg=COLORS["bg_tertiary"], text="♪",
                         fg=COLORS["fg_secondary"], font=ui_font(22),
                         width=128, height=128)
        cover.pack(padx=8, pady=(8, 4))
        tl = tk.Label(card, text=str(track.get("title") or "")[:80], bg=COLORS["bg"],
                      fg=COLORS["fg"], font=ui_font(8, "bold"),
                      wraplength=140, justify=tk.LEFT, anchor="w")
        tl.pack(fill=tk.X, padx=8)
        al = tk.Label(card, text=str(track.get("artist") or "")[:40], bg=COLORS["bg"],
                      fg=COLORS["fg_secondary"], font=ui_font(8), anchor="w")
        al.pack(fill=tk.X, padx=8, pady=(0, 6))
        card.bind("<Button-1>", self._grid_click(idx))
        card.bind("<Double-1>", lambda _e, i=idx: self._grid_play(i))
        card.bind("<Button-3>", self._grid_context(idx))
        card.bind("<Enter>", lambda _e, i=idx: self._grid_hover(i, True))
        card.bind("<Leave>", lambda _e, i=idx: self._grid_hover(i, False))
        # колесо на карточке и её детях тоже крутит холст
        for w in (card, cover, tl, al):
            w.bind("<MouseWheel>", self._grid_wheel_handler, add="+")
            w.bind("<Button-4>", self._grid_wheel_handler, add="+")
            w.bind("<Button-5>", self._grid_wheel_handler, add="+")
        card._cover = cover
        card._title_lbl = tl
        card._artist_lbl = al
        self._grid_cards[idx] = card

    def _grid_layout(self):
        """Раскладка карточек по колонкам: сколько влезает по ширине холста."""
        try:
            cw = self._grid_canvas.winfo_width()
        except tk.TclError:
            return
        cols = max(3, min(8, cw // 164))
        for i, card in self._grid_cards.items():
            r, c = divmod(i, cols)
            card.grid(row=r, column=c, padx=6, pady=6)
        try:
            self._grid_canvas.configure(scrollregion=self._grid_canvas.bbox("all"))
        except tk.TclError:
            pass

    def _grid_ring(self, idx):
        """Обводка карточки: играющий трек — акцент, выбранная — светлый
        нейтраль, остальные — border (как у карточек тем в мастере)."""
        card = self._grid_cards.get(idx)
        results = self.current_results or []
        if card is None or not (0 <= idx < len(results)):
            return
        playing_key = None
        if self.player.is_playing and 0 <= self.current_track_idx < len(results):
            playing_key = self._track_key(results[self.current_track_idx])
        if playing_key is not None and \
                self._track_key_of_item(results[idx]) == playing_key:
            ring = COLORS["accent"]
        elif idx == self._grid_sel:
            ring = COLORS["fg_secondary"]
        else:
            ring = COLORS["border"]
        try:
            card.configure(highlightbackground=ring, highlightcolor=ring)
        except tk.TclError:
            pass

    def _grid_refresh_rings(self):
        if self._search_view == "grid":
            for idx in list(self._grid_cards):
                self._grid_ring(idx)

    def _grid_click(self, idx):
        def handler(_e):
            old = self._grid_sel
            self._grid_sel = idx
            if old is not None and old != idx:
                self._grid_ring(old)
            self._grid_ring(idx)
            # синхронизация с деревом: ПКМ-действия читают selection дерева
            items = self.tree.get_children()
            if 0 <= idx < len(items):
                try:
                    self.tree.selection_set(items[idx])
                except tk.TclError:
                    pass
            return "break"
        return handler

    def _grid_hover(self, idx, on):
        if idx == self._grid_sel:
            return
        card = self._grid_cards.get(idx)
        if card is None:
            return
        ring = COLORS["fg_secondary"] if on else COLORS["border"]
        try:
            card.configure(highlightbackground=ring, highlightcolor=ring)
        except tk.TclError:
            pass

    def _grid_play(self, idx):
        if not (0 <= idx < len(self.current_results or [])):
            return
        self.playlist_context = "search"
        self._failed_keys.clear()
        self.play_track(idx)

    def _grid_context(self, idx):
        """ПКМ по карточке: то же меню, что у списка (действия читают
        selection дерева — карточка его синхронизирует кликом)."""
        def handler(e):
            self._grid_click(idx)(None)
            if 0 <= idx < len(self.current_results or []):
                track = self.current_results[idx]
                self._ctx_last_track = track
                if self.fav_mgr.is_favorite(track):
                    self.search_context.entryconfigure(0, label=self.t("context_remove"))
                else:
                    self.search_context.entryconfigure(0, label=self.t("context_add"))
                try:
                    self.search_context.tk_popup(e.x_root, e.y_root)
                finally:
                    self.search_context.grab_release()
            return "break"
        return handler

    def _grid_load_covers(self, gen):
        """Фоновая загрузка обложек сетки: до 3 воркеров; PIL-миниатюры
        готовятся в воркере, tk.PhotoImage создаётся ТОЛЬКО в главном
        потоке (Tk-изображения нельзя создавать из других потоков).
        Кэш миниатюр по ключу трека; устаревшая сетка игнорируется по gen."""
        results = self.current_results or []
        todo = [i for i, t in enumerate(results) if t.get("artwork_url")]
        if not todo:
            return
        pending = list(todo)

        def worker():
            while pending:
                try:
                    i = pending.pop(0)
                except IndexError:
                    return
                if gen != self._grid_gen:
                    return
                tr = results[i]
                key = self._track_key(tr)
                photo = self._grid_photos.get(key)
                if photo is not None:
                    self._ui(lambda i=i, p=photo: self._grid_set_cover(i, p, gen))
                    continue
                path = self._resolve_cover_path(tr)
                if not path:
                    continue
                try:
                    img = Image.open(path).convert("RGB")
                    img.thumbnail((128, 128), Image.LANCZOS)
                except Exception as e:
                    log_error("Grid cover", e)
                    continue
                self._ui(lambda i=i, im=img, k=key: self._grid_store_photo(i, im, k, gen))

        for _ in range(min(3, len(todo))):
            threading.Thread(target=worker, daemon=True).start()

    def _grid_store_photo(self, idx, img, key, gen):
        """Главный поток: PhotoImage из PIL-миниатюры + кэш (капа 240)."""
        if gen != self._grid_gen:
            return
        try:
            photo = ImageTk.PhotoImage(img, master=self.root)
        except Exception as e:
            log_error("Grid photo", e)
            return
        self._grid_photos[key] = photo
        if len(self._grid_photos) > 240:
            for k in list(self._grid_photos)[:60]:
                self._grid_photos.pop(k, None)
        self._grid_set_cover(idx, photo, gen)

    def _grid_set_cover(self, idx, photo, gen):
        if gen != self._grid_gen:
            return
        card = self._grid_cards.get(idx)
        if card is None:
            return
        try:
            card._cover.configure(image=photo, text="")
            card._cover._photo_ref = photo   # держим ссылку (GC Tk-изображений)
        except tk.TclError:
            pass

    def _grid_retheme(self):
        """Перекраска сетки при смене темы (хук _theme_ui_hooks)."""
        try:
            self._grid_canvas.configure(bg=COLORS["bg_secondary"])
            self._grid_inner.configure(bg=COLORS["bg_secondary"])
            self._grid_empty.configure(bg=COLORS["bg_secondary"],
                                       fg=COLORS["fg_secondary"])
            self._list_empty.configure(bg=COLORS["bg_secondary"],
                                       fg=COLORS["fg_secondary"])
        except tk.TclError:
            pass
        for idx, card in list(self._grid_cards.items()):
            try:
                card.configure(bg=COLORS["bg"])
                card._cover.configure(bg=COLORS["bg_tertiary"],
                                      fg=COLORS["fg_secondary"])
                card._title_lbl.configure(bg=COLORS["bg"], fg=COLORS["fg"])
                card._artist_lbl.configure(bg=COLORS["bg"],
                                           fg=COLORS["fg_secondary"])
            except (tk.TclError, AttributeError):
                continue
            self._grid_ring(idx)

    def _update_search_empty(self):
        """Подсказка пустого поиска: «Введите запрос…», пока нет ни выдачи,
        ни текста запроса. Работает и для списка (оверлей поверх дерева),
        и для сетки (строка в холсте)."""
        # во время построения UI трейс search_var срабатывает раньше
        # создания дерева — просто ждём готовности виджетов
        if not (hasattr(self, "tree") and hasattr(self, "_list_empty")):
            return
        try:
            has_rows = bool(self.tree.get_children())
            q = (self.search_var.get() or "").strip()
            idle = (not has_rows) and q in ("", self._last_placeholder)
            if self._search_view == "grid":
                self._list_empty.place_forget()
                if idle:
                    self._grid_empty.configure(text=self.t("search_empty_hint"))
                    self._grid_empty.grid(row=0, column=0, columnspan=6,
                                          padx=20, pady=60)
                else:
                    self._grid_empty.grid_forget()
            else:
                self._grid_empty.grid_forget()
                if idle:
                    self._list_empty.configure(text=self.t("search_empty_hint"))
                    self._list_empty.place(relx=0.5, rely=0.4, anchor=tk.CENTER)
                else:
                    self._list_empty.place_forget()
        except tk.TclError:
            pass

    # ============================================================
    # PLAYBACK — В ОТДЕЛЬНОМ ПОТОКЕ
    # ============================================================
    def play_track(self, idx, depth=0, start_at=None):
        """Запускает воспроизведение в отдельном потоке, чтобы GUI не зависал.
        depth — глубина цепочки fallback (защита от бесконечного переключения).
        start_at — начальная позиция в секундах (⏵ возобновление, v1.3.29):
        применяется один раз к конкретному запуску, fallback-замена играет с нуля.
        Каждое новое воспроизведение инвалидирует предыдущий воркер (_play_seq):
        клик по другому треку во время загрузки отрабатывает мгновенно."""
        self._play_seq += 1
        seq = self._play_seq
        self._pos_resume_hint = None
        if start_at is None:
            # v1.4.15: уходящий трек запоминает позицию (память позиций);
            # если у нового трека есть сохранённая позиция — продолжаем с неё
            self._remember_position_save()
            _st = self._remember_position_for(idx)
            if _st:
                start_at = _st
                self._pos_resume_hint = (seq, _st)
            # Любой другой запуск — сохранённая позиция возобновления больше
            # не ждёт (пользователь ушёл играть другое)
            self._resume_start_at = None
            self._resume_pending = False
        # 🔀: трек становится сыгранным в текущем проходе (клик/⏭/fallback)
        if self.shuffle_mode and 0 <= idx < len(self.current_results):
            if self.current_results is not self._shuffle_list:
                self._shuffle_list = self.current_results
                self._shuffle_played = set()
            self._shuffle_played.add(idx)
        threading.Thread(target=self._play_track_worker, args=(idx, depth, seq, start_at), daemon=True).start()
        # v1.3.32: очередь Nuclear обновляется сразу при старте трека
        self._refresh_queue_panel()

    def _play_track_worker(self, idx, depth=0, seq=None, start_at=None):
        if seq is None:
            seq = self._play_seq
        if idx < 0 or idx >= len(self.current_results):
            return

        track = self.current_results[idx]
        source = track.get("source", "unknown")

        self._ui(lambda: self.meta_genre_label.configure(text=""))
        self._ui(lambda: self.meta_album_label.configure(text=""))
        self._ui(lambda: self.meta_bio_label.configure(text=""))
        self._last_meta = {}
        self._meta_album_name = ""
        self._meta_genre_first = ""
        self._ui(lambda s=source: self._set_source_badge(s, active=False))
        self._ui(lambda: self._set_play_icon(False))
        self._ui(lambda: self.progress_bar.set_value(0))
        self._ui(lambda: self.progress_label.configure(text="0:00 / 0:00"))
        self._ui_set_status(f"[{source.upper()}] Loading...")

        if source not in SOURCE_KEYS:
            self._ui_show_error("Error", self.t("error_source", source))
            return

        # Пока рисовали UI, пользователь выбрал другой трек — тихо выходим
        if seq != self._play_seq:
            return

        self.current_track_idx = idx

        file_path = None
        success = False
        try:
            if source == "local":
                # v1.3.28: локальные mp3 из импортированных M3U/XSPF/PLS —
                # играются напрямую с диска, без сети и подбора
                file_path = track.get("url") or ""
                if not file_path or not os.path.exists(file_path):
                    self._request_fallback(track, depth, self.t("error_playback", "local"))
                    return
                success = self.player.play_file(file_path, track)

            elif source == "stream":
                # v1.3.28: интернет-стримы (радио) из M3U/PLS — прямой URL
                stream_url = track.get("url") or ""
                if not stream_url:
                    self._request_fallback(track, depth, self.t("error_link", "stream"))
                    return
                res = self.player.play_url(stream_url, track,
                                           progress_callback=self._download_progress_safe,
                                           cancel_check=lambda s=seq: s != self._play_seq)
                if res == CANCELLED:
                    return
                success = bool(res)

            elif source == "youtube":
                # v1.4.11 (аудит): id из импортированного плейлиста санитайзится
                tid = safe_id(track.get("id"), "no_id")
                file_path = os.path.join(self.player.cache_dir, f"youtube_{tid}")
                cached_file = None
                for ext in ["mp3", "webm", "m4a", "ogg", "opus"]:
                    candidate = f"{file_path}.{ext}"
                    if os.path.exists(candidate) and os.path.getsize(candidate) >= 100 * 1024:
                        cached_file = candidate
                        break
                chapters_box = {}  # v1.4.0: главы из той же выгрузки (без нового запроса)
                if cached_file:
                    log_info(f"[YT] Cache: {cached_file}")
                    file_path = cached_file
                else:
                    self._ui_set_status("[YT] Downloading via yt-dlp...")
                    result = self.yt_api.download_track(
                        track["url"], file_path,
                        progress_callback=self._download_progress_safe,
                        cancel_check=lambda s=seq: s != self._play_seq,
                        allow_explicit=self.yt18_enabled,
                        cookies=self.yt_cookies,
                        chapters_out=chapters_box,
                    )
                    if seq != self._play_seq:
                        return
                    if result == CANCELLED:
                        return
                    if result == "AGE_RESTRICTED":
                        # 18+ запрещён в настройках: помечаем трек и идём дальше по очереди
                        self._mark_age_restricted(track)
                        self._ui_set_status(self.t("age_restricted"))
                        self._request_fallback(track, depth, self.t("age_restricted"))
                        return
                    if result == "AGE_FAILED":
                        # 18+ разрешён, но клиенты-обходчики не помогли
                        self._mark_age_restricted(track)
                        self._ui_set_status(self.t("yt18_fail"))
                        self._request_fallback(track, depth, self.t("yt18_fail"))
                        return
                    if not result:
                        # v1.4.8: бот-стена всеми клиентами — честная подсказка
                        if getattr(self.yt_api, "last_fail_kind", "") == "bot_wall":
                            self._request_fallback(track, depth, self.t("yt_bot_wall"))
                        elif getattr(self.yt_api, "last_fail_kind", "") == "outdated":
                            # v1.4.10: yt-dlp устарел — самоисцеление уже
                            # пробовалось и не помогло (сеть?), честно скажем
                            self._request_fallback(track, depth, self.t("yt_outdated"))
                        else:
                            self._request_fallback(track, depth, self.t("error_download", "YT"))
                        return
                    file_path = result
                success = self.player.play_file(file_path, track)

            elif source in ("deezer", "itunes", "audius", "hearthis"):
                if source == "deezer":
                    stream_url = self.dz_api.get_stream_url(track["id"])
                elif source == "itunes":
                    stream_url = self.it_api.get_stream_url(track["id"])
                elif source == "hearthis":
                    # у HearThis поиск уже отдаёт stream_url — берём его,
                    # карточка /tracks/{id} нужна только для игры из избранного
                    stream_url = track.get("stream_url") or self.hh_api.get_stream_url(track["id"])
                else:
                    stream_url = self.au_api.get_stream_url(track["id"])
                if seq != self._play_seq:
                    return
                if not stream_url:
                    self._request_fallback(track, depth, self.t("error_link", source.upper()))
                    return
                res = self.player.play_url(stream_url, track,
                                           progress_callback=self._download_progress_safe,
                                           cancel_check=lambda s=seq: s != self._play_seq)
                if res == CANCELLED:
                    return
                success = bool(res)

            else:
                if source == "soundcloud":
                    stream_url = self.sc_api.get_stream_url(track["id"])
                elif source == "ccmixter":
                    # ccMixter: поиск уже кладёт прямой mp3-url в track["url"];
                    # из избранного/recommendations добираем по id через ids=
                    stream_url = track.get("url") or self.ccm_api.get_stream_url(track["id"])
                else:
                    res_bc = self.bc_api.get_stream_url(track.get("url", ""))
                    if isinstance(res_bc, tuple):
                        stream_url, bc_duration = res_bc
                    else:
                        stream_url, bc_duration = res_bc, None
                    # elastic-поиск не даёт длительности — добираем со страницы трека
                    if stream_url and bc_duration and not track.get("duration"):
                        track["duration"] = int(bc_duration * 1000)
                        track["duration_str"] = self._fmt_time(bc_duration)
                        self._refresh_track_row(track)
                if seq != self._play_seq:
                    return
                if not stream_url:
                    self._request_fallback(track, depth, self.t("error_link", source.upper()))
                    return
                res = self.player.play_url(stream_url, track,
                                           progress_callback=self._download_progress_safe,
                                           cancel_check=lambda s=seq: s != self._play_seq)
                if res == CANCELLED:
                    return
                success = bool(res)

            if seq != self._play_seq:
                return

            if not success:
                self._request_fallback(track, depth, self.t("error_playback", source.upper()))
                return

            # Успех — обновляем UI
            self._failed_keys.clear()  # цепочка fallback завершена успешно
            # ⏵ возобновление (v1.3.29): трек прошлого запуска стартует с
            # сохранённой секунды. Стриму позиция не нужна (он «в моменте»),
            # fallback-замена играет с нуля (start_at приходит только на
            # исходный запуск). Короткие сдвиги (<1 c) не стоят перемотки.
            if start_at and start_at > 1 and source != "stream":
                try:
                    self.player.seek(float(start_at))
                    log_info(f"[RESUME] seek to {float(start_at):.1f}s")
                except Exception as e:
                    log_error("Resume seek", e)
            # Тяжёлый пайплайн (yt-dlp/ffmpeg/PIL обложек/Tk-виджеты карточки)
            # оставляет циклы мусора — разовый gc не даёт ему копиться между
            # треками (низкофоново: раз в трек, ~10 мс в worker-потоке)
            try:
                gc.collect()
            except Exception:
                pass
            src_label = source[:2].upper()
            self._ui(lambda: self._set_play_icon(True))
            self._ui(lambda: self.track_label.configure(text=track["title"][:70]))
            self._ui(lambda: self.artist_label.configure(text=self._artist_line(track)))
            self._ui(lambda s=source: self._set_source_badge(s, active=True))
            # v1.4.6: у превью (Deezer/iTunes) в статусе честное предупреждение
            preview_mark = self.t("preview_status", "") if source in ("deezer", "itunes") else ""
            # v1.4.15: честная подсказка «Продолжаю с 37:12» в статусе
            _hint = getattr(self, "_pos_resume_hint", None)
            _hint_txt = ""
            if _hint and _hint[0] == seq and start_at:
                _hint_txt = " | " + self.t("pos_resume", self._fmt_time(start_at))
            self._ui_set_status(f"[{src_label}] ▶ {track['artist']} — {track['title'][:30]}..."
                                f"{preview_mark}{_hint_txt} | Cache: {get_cache_size_mb()} MB")
            self._ui(self._highlight_playing)
            self._ui(lambda: self.root.title(f"▶ {track['artist']} — {track['title'][:40]}"))
            if source in ("deezer", "itunes"):
                # предупреждение раз в сессию (диалог), каждый раз — суффикс в статусе выше
                self._ui(self._preview_warn_dialog)

            # История прослушиваний (v1.3.22): записываем реально начавший играть
            # трек — семена ленты и исключение «уже услышанного». Потокобезопасно.
            try:
                self.hist_mgr.add(track)
                # v1.3.23 hotfix: было self._rec_feed (опечатка) — AttributeError
                # на каждом треке: история писалась, но кэш ленты не сбрасывался
                # и персонализация протухала до TTL
                if self.rec_feed is not None:
                    self.rec_feed.clear_cache()   # новая история = новая персонализация
            except Exception as e:
                log_error("История: запись", e)

            # v1.4.6 Last.fm: now playing + запоминаем начало для скроббла при конце
            self._lfm_prev_track = dict(track)
            self._lfm_track_started = time.time()
            self._lastfm_now_playing(track)

            # v1.4.15: обои из обложки трека (если включено в «Своей теме»)
            self._wallpaper_auto_apply(track)

            # v1.4.6 gapless: пока играет текущий, в фоне готовим следующий
            # (скачиваем в кэш и ставим в mixer.music.queue())
            threading.Thread(target=self._gapless_prepare_next,
                             args=(dict(track), seq), daemon=True).start()

            # ccMixter: API не отдаёт длительность — плеер добрал её ffmpeg-пробом.
            # Заполняем трек и строку списка (как у Bandcamp-elastic).
            if source == "ccmixter" and self.player.duration > 0 and not track.get("duration"):
                track["duration"] = int(self.player.duration)
                track["duration_str"] = self._fmt_time(self.player.duration)
                self._refresh_track_row(track)

            # Обложка
            def cover_thread():
                try:
                    cp = None
                    if source == "soundcloud":
                        cp = self.sc_api.download_cover(track.get("artwork_url", ""))
                    elif source == "bandcamp":
                        cp = self.bc_api.download_cover(track.get("artwork_url", ""))
                    elif source == "deezer":
                        cp = self.dz_api.download_cover(track.get("artwork_url", ""))
                    elif source == "itunes":
                        cp = self.it_api.download_cover(track.get("artwork_url", ""))
                    elif source == "audius":
                        cp = self.au_api.download_cover(track.get("artwork_url", ""))
                    elif source == "hearthis":
                        cp = self.hh_api.download_cover(track.get("artwork_url", ""))
                    # ccMixter: API не отдаёт обложки — заглушка плеера (см. ccmixter_api.py)
                    if cp and os.path.exists(cp):
                        img = Image.open(cp)
                        # draft(): JPEG декодируется сразу в уменьшенном масштабе —
                        # пик ОЗУ на обложку падает в разы (1000×1000 RGB ≈ 12 МБ
                        # полного декода против ~1-2 МБ после draft). Для PNG/WEBP —
                        # тихий no-op.
                        try:
                            img.draft("RGB", (COVER_SIZE * 2, COVER_SIZE * 2))
                        except Exception:
                            pass
                        img = img.resize((COVER_SIZE, COVER_SIZE), Image.LANCZOS)
                        # PhotoImage создаём в главном потоке — Tk не потокобезопасен
                        self._ui(lambda i=img: self._set_cover_from_img(i))
                    else:
                        self._ui(self._set_default_cover)
                except Exception as e:
                    log_error("Cover source", e)
                    self._ui(self._set_default_cover)
            threading.Thread(target=cover_thread, daemon=True).start()

            # Метаданные
            def meta_thread():
                try:
                    # Читаем зеркало (обычный атрибут), а не Tk-переменную — потокобезопасно
                    meta_key = getattr(self, "_meta_source_key", "auto")
                    meta = self.meta_fetcher.fetch(
                        track["artist"], track["title"],
                        track.get("album"), source=meta_key
                    )
                    # Данные, которые источник уже отдал при поиске — тоже метаданные:
                    # даже если сеть мета-источников молчит, карточка покажет альбом/жанр/год
                    self._merge_track_meta(meta, track)
                    self._ui(lambda m=meta: self._apply_metadata(m))
                except Exception as e:
                    log_error("Metadata thread", e)
            threading.Thread(target=meta_thread, daemon=True).start()

            log_info(f"[{source.upper()}] ▶ {track['artist']} - {track['title']}")

            # Текст песни: если панель открыта — грузим в фоне (лениво, low-end)
            self._lyrics_on_track_start(track)
            # v1.4.0: главы трека (метки на прогресс-баре). Для YouTube главы
            # приходят из выгрузки (chapters_box) или лёгким фетч-запросом.
            self._chapters_on_track_start(
                track,
                api_chapters=chapters_box.get("chapters") if source == "youtube" else None,
                description=chapters_box.get("description") if source == "youtube" else None)

        except Exception as e:
            log_error(f"[{source.upper()}] Error", e)
            self._ui_set_status(f"[{source.upper()}] Error: {str(e)[:40]}")

    # ============================================================
    # v1.4.6: ПРЕВЬЮ 30С · GAPLESS · СКАЧИВАНИЕ · LAST.FM
    # ============================================================
    def _preview_warn_dialog(self):
        """Раз-в-сессию диалог про 30-секундные превью Deezer/iTunes.
        Вызывается только в GUI-потоке (через _ui)."""
        if getattr(self, "_preview_warned", False):
            return
        self._preview_warned = True
        try:
            messagebox.showinfo(self.t("preview_title"), self.t("preview_dialog"),
                                parent=self.root)
        except Exception as e:
            log_error("preview dialog", e)

    # ---------- GAPLESS (v1.4.6) ----------
    def _gapless_next_index(self):
        """Индекс следующего трека для предзагрузки gapless. Линейная очередь
        и цикл. В перемешивании — None (порядок заранее неизвестен);
        конец очереди с рекомендациями — тоже None (рекомендация подбирается
        только по факту конца).
        v1.4.11: повтор трека — ТЕКУЩИЙ индекс: в очередь ставится тот же
        (уже обработанный EQ) файл, и повтор одного трека становится
        бесшовным, без паузы между кругами."""
        if self.shuffle_mode:
            return None
        if not self.current_results:
            return None
        if self.repeat_one:
            if 0 <= self.current_track_idx < len(self.current_results):
                return self.current_track_idx
            return None
        nxt = self.current_track_idx + 1
        if 0 <= nxt < len(self.current_results):
            return nxt
        if self.loop_enabled:
            return 0
        return None

    def _gapless_prepare_next(self, track, seq):
        """Фон (worker): скачать следующий трек очереди в кэш и поставить в
        mixer.music.queue(). Всё отменяемо: смена трека/поиска/выключение
        опции — cancel_check, а любые гонки с ручным кликом гасит _gen."""
        try:
            if not self.gapless_enabled:
                return
            idx = self._gapless_next_index()
            if idx is None:
                return
            results = self.current_results
            if not (0 <= idx < len(results)):
                return
            nxt = results[idx]
            if idx == self.current_track_idx:
                # v1.4.11: бесшовный повтор трека — тот же файл, что уже в
                # микшере (вместе с обработкой EQ); сеть не трогаем вовсе
                path = self.player.loaded_file
                if not path or not os.path.exists(path):
                    return
                # v1.4.12 FIX «скип в карточке»: метаданные — РЕАЛЬНО играющий
                # трек, а не results[idx]. После смены поиска results[idx] —
                # уже чужая строка, и повтор показывал бы её карточкой/историей
                nxt = self.player.current_track or nxt
            else:
                if self._track_key(nxt) in self._failed_keys:
                    return
                path = self._pf_download_track(
                    nxt,
                    cancel_check=lambda: seq != self._play_seq or not self.gapless_enabled)
                if not path or not os.path.exists(path):
                    return
            if seq != self._play_seq:
                return
            if self.player.speed_enabled():
                return  # за время скачивания включили Speed/Pitch — обычный переход
            # v1.4.11: EQ — на предзагруженный файл. Раньше в очередь ставился
            # сырой файл: первый трек играл с эквалайзером, а бесшовный
            # следующий — без него (EQ применялся только при полном переходе).
            # Обработка идёт в этом же фоновом потоке — ffmpeg не трогает GUI;
            # кэш сигнатур _eq* делает повторные проходы мгновенными.
            if idx != self.current_track_idx and self.player.eq_enabled:
                try:
                    eq_path = self.player.apply_eq(path)
                    if eq_path and os.path.exists(eq_path):
                        path = eq_path
                except Exception as e:
                    log_error("gapless prepare EQ", e)
            if seq != self._play_seq or not self.gapless_enabled:
                return
            # queue() зовём в GUI-потоке: микшер трогать из двух потоков не нужно
            self._ui(lambda p=path, t=dict(nxt): self.player.queue_next(p, t))
        except Exception as e:
            log_error("gapless prepare", e)

    def _on_track_switched(self):
        """(поток прогресса) mixer перешёл на файл из queue() — синхронизируем
        очередь и UI. В Tk идём только через _ui."""
        self._ui(self._on_track_switched_ui)

    def _on_track_switched_ui(self):
        """GUI-часть бесшовного перехода: индекс, карточка, статус, история,
        текст/главы, Last.fm и подготовка следующего."""
        try:
            track = dict(self.player.current_track or {})
            if not track:
                return
            # индекс в ТЕКУЩЕЙ выдаче: список мог смениться с момента queue()
            key = self._track_key(track)
            idx = None
            for i, t in enumerate(self.current_results or []):
                if self._track_key(t) == key:
                    idx = i
                    break
            if idx is not None:
                self.current_track_idx = idx
            self._failed_keys.clear()
            source = str(track.get("source", ""))
            src_label = source[:2].upper()
            self._set_play_icon(True)
            self.track_label.configure(text=str(track.get("title", ""))[:70])
            self.artist_label.configure(text=self._artist_line(track))
            self._set_source_badge(source, active=True)
            self._ui_set_status(f"[{src_label}] ▶ {track.get('artist', '')} — "
                                f"{str(track.get('title', ''))[:30]}... "
                                f"{self.t('gapless_switched')} | Cache: {get_cache_size_mb()} MB")
            self.root.title(f"▶ {track.get('artist', '')} — {str(track.get('title', ''))[:40]}")
            self._highlight_playing()
            try:
                self.hist_mgr.add(track)
                if self.rec_feed is not None:
                    self.rec_feed.clear_cache()
            except Exception as e:
                log_error("История: запись (gapless)", e)
            # Last.fm: предыдущий услышан, новый — now playing
            played = float(getattr(self.player, "last_played_seconds", 0) or 0)
            prev = self._lfm_prev_track
            started = self._lfm_track_started
            self._lfm_prev_track = dict(track)
            self._lfm_track_started = time.time()
            self._lfm_scrobble_async(prev, played, started)
            self._lastfm_now_playing(track)
            # текст песни и главы нового трека
            self._lyrics_on_track_start(track)
            self._chapters_on_track_start(track)
            # цепочка продолжается: готовим следующий за новым текущим
            threading.Thread(target=self._gapless_prepare_next,
                             args=(dict(track), self._play_seq), daemon=True).start()
        except Exception as e:
            log_error("gapless switched UI", e)

    # ---------- КНОПКА СКАЧИВАНИЯ (v1.4.6) ----------
    def _dl_current_track(self):
        """Играющий трек; если ничего не играет — выбранный в списке строка."""
        if 0 <= self.current_track_idx < len(self.current_results or []):
            t = self.current_results[self.current_track_idx]
            if isinstance(t, dict) and self.player.is_playing:
                return t
        sel = self.tree.selection()
        if sel:
            try:
                idx = int(self.tree.item(sel[0]).get("tags", ["-1"])[0])
                if 0 <= idx < len(self.current_results or []):
                    return self.current_results[idx]
            except Exception:
                pass
        if 0 <= self.current_track_idx < len(self.current_results or []):
            return self.current_results[self.current_track_idx]
        return None

    def _dl_toggle_auto_source(self):
        """Галка «Авто-источник» прямо в меню скачивания: мгновенно применяется
        и пишется в конфиг (не дожидаясь «Сохранить» в ⚙)."""
        self.auto_source = not self.auto_source
        self.config.setdefault("queue", {})["auto_source"] = self.auto_source
        save_config(self.config)
        self._ui_set_status(self.t("auto_source_on" if self.auto_source else "auto_source_off"))

    def _dl_open_cache(self):
        """Открыть папку аудио-кэша штатными средствами ОС."""
        path = self.player.cache_dir
        try:
            if os.name == "nt":
                os.startfile(path)  # noqa: S606 — штатное открытие проводником
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            log_error("open cache dir", e)
            self._ui_set_status(f"{path}")

    def _open_download_menu(self):
        """Меню кнопки скачивания (правый верхний угол): сохранить трек,
        авто-источник, папка кэша. Тема — как у контекстных меню."""
        menu = tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                       fg=COLORS["fg"], activebackground=COLORS["btn_hover"],
                       activeforeground=COLORS["fg"], relief=tk.FLAT)
        track = self._dl_current_track()
        if track is not None:
            name = f"{track.get('artist', '')} — {track.get('title', '')}"[:56]
            menu.add_command(label=f"♪ {name}", state="disabled",
                             background=COLORS["bg_tertiary"], foreground=COLORS["fg_secondary"])
        menu.add_command(label=self.t("dl_download"),
                         command=lambda: self._dl_download_current(track))
        menu.add_separator()
        menu.add_checkbutton(label=self.t("dl_auto_source"),
                             onvalue=True, offvalue=False,
                             variable=tk.BooleanVar(value=self.auto_source),
                             command=self._dl_toggle_auto_source)
        menu.add_command(label=self.t("dl_open_cache"), command=self._dl_open_cache)
        menu.add_separator()
        menu.add_command(label=self.t("dl_cache_size", get_cache_size_mb()),
                         state="disabled",
                         background=COLORS["bg_tertiary"], foreground=COLORS["fg_secondary"])
        try:
            menu.tk_popup(self.dl_btn.winfo_rootx(),
                          self.dl_btn.winfo_rooty() + self.dl_btn.winfo_height() + 2)
        finally:
            menu.grab_release()

    def _dl_download_current(self, track):
        """«Скачать на диск» из меню: играет трек — экспортируем его; иначе
        честный статус вместо тихого ничего."""
        if track is None:
            self._ui_set_status(self.t("dl_no_track"))
            return
        self._export_track_dialog(dict(track))

    # ---------- LAST.FM (v1.4.6) ----------
    def _lastfm_client(self, session=None):
        """Клиент API или None, если авторские ключи не заданы."""
        if not (self._lfm_api_key and self._lfm_api_secret):
            return None
        from lastfm import LastFMClient
        return LastFMClient(self._lfm_api_key, self._lfm_api_secret,
                            session if session is not None else self._lfm_session)

    def _lastfm_now_playing(self, track):
        """(worker) «Сейчас играет» в Last.fm — тихо, ошибки только в лог."""
        if not self._lfm_enabled:
            return
        def worker():
            client = self._lastfm_client()
            if client is None or not client.authorized:
                return
            try:
                client.update_now_playing(track.get("artist", ""),
                                          track.get("title", ""),
                                          album=track.get("album", ""),
                                          duration_s=(track.get("duration") or 0) / 1000.0)
            except Exception as e:
                log_error("lastfm now playing", e)
        threading.Thread(target=worker, daemon=True).start()

    def _lfm_scrobble_async(self, track, played_s, started_at):
        """Скроббл прослушанного трека по правилу Last.fm (>= 30с и половина
        трека или 4 минуты). Фон; ошибки — в лог, не в лицо."""
        if not self._lfm_enabled or not isinstance(track, dict):
            return
        duration_ms = track.get("duration") or 0
        try:
            from lastfm import should_scrobble
            if not should_scrobble(played_s, duration_ms / 1000.0):
                log_info(f"[LASTFM] не скробблится: played={played_s:.0f}s "
                         f"of {duration_ms / 1000.0:.0f}s")
                return
        except Exception as e:
            log_error("lastfm rule", e)
            return
        def worker():
            client = self._lastfm_client()
            if client is None or not client.authorized:
                return
            try:
                client.scrobble(track.get("artist", ""), track.get("title", ""),
                                started_at=started_at or None,
                                album=track.get("album", ""),
                                duration_s=duration_ms / 1000.0)
                log_info(f"[LASTFM] скроббл: {track.get('artist', '')} — "
                         f"{track.get('title', '')} ({played_s:.0f}s)")
            except Exception as e:
                log_error("lastfm scrobble", e)
        threading.Thread(target=worker, daemon=True).start()

    def _lfm_status_text(self):
        """Строка статуса подключения для секции Last.fm в ⚙."""
        if not (self._lfm_api_key and self._lfm_api_secret):
            return self.t("lfm_status_nokeys")
        if self._lfm_session:
            return self.t("lfm_status_on", self._lfm_username or "?")
        return self.t("lfm_status_off")

    def _lfm_persist(self):
        """Записывает lastfm-секцию конфига (сессия/галочка/отключение)."""
        self.config["lastfm"] = {
            "enabled": self._lfm_enabled,
            "api_key": self._lfm_api_key,
            "api_secret": self._lfm_api_secret,
            "session_key": self._lfm_session,
            "username": self._lfm_username,
        }
        save_config(self.config)

    def _lfm_set_enabled(self, on):
        """Галка «Скробблинг включён» в ⚙: значение из чекбокса. Без сессии
        скробблинг не работает — состояние остаётся выключенным."""
        self._lfm_enabled = bool(on) and bool(self._lfm_session)
        self._lfm_persist()

    # ============================================================
    # FALLBACK — авто-переход при ошибке воспроизведения
    # Нормальная очередь:
    #   1. Следующий трек очереди (пропуская битые в этой цепочке)
    #   2. Конец списка — по кругу с начала (цикл, настройка в ⚙)
    #   3. Рекомендация (SoundCloud related -> поиск по артисту -> Audius)
    # ============================================================
    def _request_fallback(self, track, depth, reason):
        """Вызывается из воркера при ошибке. Подбирает замену и запускает её."""
        log_info(f"[FALLBACK] depth={depth} reason={reason}")
        # 0) v1.4.5: опция «Авто-источник» — прежде чем пропускать трек,
        #    попробовать ту же песню на другом источнике. Работает даже при
        #    выключенном fallback (это отдельная галочка в ⚙), с той же
        #    защитой по глубине, чтобы не зациклить цепочку.
        if self.auto_source and depth < self.fallback_limit \
                and self._auto_source_swap(track, depth, reason):
            return
        self._failed_keys.add(self._track_key(track))
        # Капа от долгих сессий: список нужен только внутри одной цепочки
        # fallback — копить его бесконечно значит дарить ОЗУ
        if len(self._failed_keys) > 1000:
            self._failed_keys.clear()

        if not self.fallback_enabled:
            self._ui_set_status(reason[:90])
            self._ui_show_error("Error", self.t("error_play"))
            return

        if depth >= self.fallback_limit:
            self._ui_set_status(self.t("fallback_limit") + f" | {reason[:40]}")
            self._ui_show_error("Error", self.t("error_play"))
            return

        # 1) Следующий трек в текущем списке (пропускаем уже сломанные)
        nxt_idx = self.current_track_idx + 1
        while 0 <= nxt_idx < len(self.current_results) and \
                self._track_key(self.current_results[nxt_idx]) in self._failed_keys:
            nxt_idx += 1
        if 0 <= nxt_idx < len(self.current_results):
            nxt = self.current_results[nxt_idx]
            self._ui_set_status(self.t("fallback_next", nxt.get("title", "?")[:35]))
            self._schedule_fallback(nxt_idx, depth)
            return

        # 2) Очередь кончилась — цикл с начала (если включён)
        if self.loop_enabled and len(self.current_results) > 1:
            i = 0
            while i < len(self.current_results) and \
                    self._track_key(self.current_results[i]) in self._failed_keys:
                i += 1
            if i < len(self.current_results):
                nxt = self.current_results[i]
                self._ui_set_status(self.t("fallback_wrap", nxt.get("title", "?")[:35]))
                self._schedule_fallback(i, depth)
                return

        # 3) Рекомендация
        if self.recommend_on_end:
            rec = self._get_recommended(track)
            if rec:
                # v1.3.30-фикс: append + индекс — в GUI-потоке одним шагом,
                # как в _recommend_worker_async (см. комментарий там)
                def _rec_apply(rec=rec, depth=depth):
                    self.current_results.append(rec)
                    self._ui_set_status(self.t("fallback_rec", rec.get("title", "?")[:35]))
                    self._schedule_fallback(len(self.current_results) - 1, depth)
                self._ui(_rec_apply)
                return

        # Нечего предложить — показываем реальную ошибку
        self._ui_set_status(reason[:90])
        self._ui_show_error("Error", self.t("error_play"))

    def _schedule_fallback(self, idx, depth):
        """Безопасный запуск следующей попытки из GUI-потока."""
        self._ui(lambda i=idx, d=depth + 1: self.play_track(i, d))

    def _already_in_results(self, track):
        tid, src = track.get("id"), track.get("source")
        for t in self.current_results:
            if t.get("id") == tid and t.get("source") == src:
                return True
        return False

    def _track_key(self, track):
        """Уникальный ключ трека (источник + id) для очереди и fallback."""
        try:
            return (track.get("source"), str(track.get("id")))
        except Exception:
            return None

    # ============================================================
    # АВТО-ИСТОЧНИК (v1.4.5): «если у первоначального нет — взять с другого».
    # Опция в ⚙ (config.queue.auto_source, вкл. по умолчанию). Когда трек не
    # скачался со своего источника, плеер ищет ТУ ЖЕ песню (артист+название,
    # длительность в допуске) на других источниках и качает оттуда. Порядок
    # цепочки — по скорости поиска, YouTube последним (медленный yt-dlp).
    # ============================================================
    _AS_SOURCE_ORDER = ("soundcloud", "audius", "hearthis", "youtube")

    @staticmethod
    def _norm_song_text(s):
        """Нормализация строки песни: нижний регистр, без пунктуации/скобок,
        без хвостов «feat. …», «(official video)», «[…]». Для сличения песен
        между источниками, где названия оформляются по-разному."""
        s = str(s or "").lower()
        s = re.sub(r"\((feat|ft|with|prod|official|lyrics?|audio|video|hd|4k|remaster\w*|visualizer)\b[^)]*\)", " ", s)
        s = re.sub(r"\[(feat|ft|with|prod|official|lyrics?|audio|video|hd|4k|remaster\w*)\b[^\]]*\]", " ", s)
        s = re.sub(r"\b(feat|ft)\.?\s+.*$", " ", s)
        # YouTube: автогенерированные каналы артиста зовутся «Имя - Topic»
        s = re.sub(r"[-–—]\s*topic\b", " ", s)
        s = re.sub(r"[^\w\s]", " ", s, flags=re.UNICODE)
        return re.sub(r"\s+", " ", s).strip()

    def _song_key(self, track):
        """Ключ песни в обход источников — нормализованные артист+название.
        None у безымянных (стримы, локальные файлы без тегов)."""
        try:
            a = self._norm_song_text(track.get("artist"))
            t = self._norm_song_text(track.get("title"))
            return f"{a}|{t}" if (a or t) else None
        except Exception:
            return None

    def _song_score(self, cand, artist_n, title_n, dur_ms):
        """Оценка кандидата «та же песня?» (None | 0..1). Название — через
        Jaccard (лишние слова тоже ошибка: «совсем другая песня» не должна
        проходить на одной совпавшей длительности), артист — через inter/min
        (двойные артисты и «- Topic» не должны валить совпадение)."""
        cand_artist = self._norm_song_text(cand.get("artist"))
        cand_title = self._norm_song_text(cand.get("title"))
        wt, wct = set(title_n.split()), set(cand_title.split())
        if not wt or not wct:
            return None
        t_ratio = len(wt & wct) / len(wt | wct)
        wa = set(artist_n.split()) if artist_n else set()
        wca = set(cand_artist.split())
        a_ratio = (len(wa & wca) / min(len(wa), len(wca))) if wa else 1.0
        text = 0.65 * t_ratio + 0.35 * a_ratio
        cdur = cand.get("duration") or 0
        if dur_ms > 0 and cdur > 0:
            # допуск: ±15 с или ±12%, что больше — длинные миксы не отсеивать
            tol = max(15000, int(dur_ms * 0.12))
            if abs(cdur - dur_ms) > tol:
                return None  # чужой трек с похожим названием (урок NetEase guard)
            dur_part = 1.0 - min(1.0, abs(cdur - dur_ms) / max(tol, 1))
            return text * (0.55 + 0.45 * dur_part)
        return text if text >= 0.65 else None  # без длительности — строже к тексту

    def _as_search_source(self, source, query):
        """Поиск на одном источнике для авто-источника. [] — пусто/ошибка.
        Ошибка одного источника не валит цепочку."""
        api = {"soundcloud": self.sc_api, "audius": self.au_api,
               "hearthis": self.hh_api, "youtube": self.yt_api}.get(source)
        if api is None:
            return []
        try:
            return api.search(query, limit=8) or []
        except Exception as e:
            log_error(f"Auto-source search {source}", e)
            return []

    def _find_on_other_sources(self, track, exclude=()):
        """Та же песня на другом источнике: перебор цепочки по порядку,
        лучший кандидат по _song_score. None — нигде не нашлось.
        (Единая точка для воспроизведения и экспорта.)"""
        artist = (track.get("artist") or "").strip()
        title = (track.get("title") or "").strip()
        if not (artist or title):
            return None
        artist_n = self._norm_song_text(artist)
        title_n = self._norm_song_text(title)
        dur_ms = 0
        try:
            dur_ms = int(track.get("duration") or 0)
        except (TypeError, ValueError):
            dur_ms = 0
        query = f"{artist} {title}".strip()
        exclude = {s for s in exclude if s}
        best, best_score = None, 0.0
        for source in self._AS_SOURCE_ORDER:
            if source in exclude or source == track.get("source"):
                continue
            for cand in self._as_search_source(source, query):
                if not isinstance(cand, dict) or not cand.get("id"):
                    continue
                key = self._track_key(cand)
                if key in self._failed_keys:
                    continue
                score = self._song_score(cand, artist_n, title_n, dur_ms)
                if score is not None and score > best_score:
                    best, best_score = cand, score
        return best if best_score >= 0.45 else None

    def _auto_source_swap(self, track, depth, reason):
        """Опция «Авто-источник»: найти ту же песню на другом источнике и
        запустить её. True — замена запущена. Вызывается из воркера."""
        song = self._song_key(track)
        if not song:
            return False
        # Капа от долгих сессий: ключи песен копить бесконечно = дарить ОЗУ
        if len(self._as_tried) > 200:
            self._as_tried.clear()
        tried = self._as_tried.setdefault(song, set())
        tried.add(track.get("source"))
        alt = self._find_on_other_sources(track, exclude=tried)
        if not alt:
            log_info(f"[AUTO-SOURCE] {song[:60]} — совпадений нет")
            self._ui_set_status(self.t("auto_source_none"))
            return False
        tried.add(alt.get("source"))
        log_info(f"[AUTO-SOURCE] {track.get('source')} -> {alt.get('source')} "
                 f"({song[:60]})")
        self._ui_set_status(self.t("auto_source_swap",
                                   str(track.get("source") or "?").upper(),
                                   str(alt.get("source") or "?").upper()))

        def _swap_apply(alt=alt, depth=depth):
            # В GUI-потоке: append + запуск — как у fallback-рекомендации
            if alt not in self.current_results:
                self.current_results.append(alt)
            self.play_track(self.current_results.index(alt), depth + 1)
        self._ui(_swap_apply)
        return True

    def _refresh_track_row(self, track):
        """Обновляет строку трека в списке (например, когда Bandcamp-поиск
        не дал длительность и мы её добрали со страницы трека)."""
        if not track or not track.get("duration_str"):
            return
        key = self._track_key(track)

        def _upd(tree, results):
            try:
                for item in tree.get_children():
                    tags = tree.item(item, "tags") or ()
                    if not tags:
                        continue
                    try:
                        idx = int(tags[0])
                    except Exception:
                        continue
                    if 0 <= idx < len(results) and self._track_key(results[idx]) == key:
                        vals = list(tree.item(item, "values"))
                        if len(vals) >= 4:
                            vals[3] = track["duration_str"]
                            tree.item(item, values=vals)
            except Exception as e:
                log_error("Refresh track row", e)

        self._ui(lambda: (_upd(self.tree, self.current_results),
                          _upd(self.fav_tree, self._fav_results)))

    def _get_recommended(self, track):
        """Подбирает рекомендованный трек. Без API-ключей, легковесно."""
        artist = (track.get("artist") or "").strip()
        title = (track.get("title") or "").strip()

        # 1) SoundCloud related для трека SoundCloud
        if track.get("source") == "soundcloud" and track.get("id") and self.sc_api.client_id:
            try:
                for t in self.sc_api.get_related(track["id"], limit=3):
                    if not self._already_in_results(t) and self._track_key(t) not in self._failed_keys:
                        return t
            except Exception as e:
                log_error("Fallback SC related", e)

        # 2) SoundCloud-поиск по артисту (быстрый, один запрос)
        if self.sc_api.client_id and artist:
            try:
                for t in self.sc_api.search(artist, limit=5):
                    if not self._already_in_results(t) and self._track_key(t) not in self._failed_keys:
                        return t
            except Exception as e:
                log_error("Fallback SC search", e)

        # 3) Audius (децентрализованный, без ключа)
        try:
            q = f"{artist} {title}".strip()
            if q:
                for t in self.au_api.search(q, limit=5):
                    if not self._already_in_results(t) and self._track_key(t) not in self._failed_keys:
                        return t
        except Exception as e:
            log_error("Fallback Audius", e)

        # 4) HearThis (v1.3.20) — ремиксы той же темы; лимит API отдаёт
        #    понятную ошибку, которая тихо ловится except'ом выше по цепочке
        try:
            q = f"{artist} {title}".strip()
            if q:
                for t in self.hh_api.search(q, limit=5):
                    if not self._already_in_results(t) and self._track_key(t) not in self._failed_keys:
                        return t
        except Exception as e:
            log_error("Fallback HearThis", e)

        return None

    def _set_cover_photo(self, photo):
        self.cover_photo = photo
        self.cover_label.configure(image=self.cover_photo)

    def _set_cover_from_img(self, img):
        """Создаёт PhotoImage и применяет обложку (только в главном потоке).
        PIL-изображение закрываем: PhotoImage копирует пиксели в C-стор,
        питоновский буфер больше не нужен — держать его значит дарить ОЗУ."""
        try:
            self.cover_photo = ImageTk.PhotoImage(img)
            self.cover_label.configure(image=self.cover_photo)
            self._cover_is_real = True  # реальная обложка — смена темы её не трогает
        except Exception as e:
            log_error("Cover apply", e)
        finally:
            try:
                img.close()
            except Exception:
                pass

    def _download_progress_safe(self, downloaded, total=0):
        """Thread-safe callback для прогресса скачивания (audio_player и yt-dlp)."""
        try:
            mb = downloaded / (1024 * 1024)
            if 0 <= self.current_track_idx < len(self.current_results):
                src = self.current_results[self.current_track_idx].get("source", "?").upper()
            else:
                src = "?"
            if total and total > 0:
                self._ui_set_status(self.t("downloading_of", src, mb, total / (1024 * 1024)))
            else:
                self._ui_set_status(self.t("downloading", src, mb))
        except Exception:
            pass

    def _mark_age_restricted(self, track):
        """Помечает трек значком 🔞 в списке поиска и в избранном (если он там есть)."""
        key = self._track_key(track)

        def _mark(tree, results):
            try:
                for item in tree.get_children():
                    tags = tree.item(item, "tags") or ()
                    if not tags:
                        continue
                    try:
                        idx = int(tags[0])
                    except Exception:
                        continue
                    if 0 <= idx < len(results) and self._track_key(results[idx]) == key:
                        title = str(tree.set(item, "title"))
                        if not title.startswith("🔞"):
                            tree.set(item, "title", "🔞 " + title)
            except Exception as e:
                log_error("Mark age-restricted", e)

        self._ui(lambda: (_mark(self.tree, self.current_results),
                          _mark(self.fav_tree, self._fav_results)))

    def _merge_track_meta(self, meta, track):
        """Дополняет метаданные полями, которые источник отдал вместе с треком."""
        if not isinstance(meta, dict):
            return
        if not meta.get("album") and track.get("album"):
            meta["album"] = track["album"]
        if not meta.get("year") and track.get("year"):
            meta["year"] = track["year"]
        if not meta.get("tags") and track.get("genre"):
            meta["tags"] = [track["genre"]]

    # ============================================================
    # v1.4.18: кликабельные поля карточки трека
    # ============================================================
    def _meta_link(self, lbl, kind, base_role):
        """Поле карточки становится ссылкой. kind: 'artist' — профиль
        артиста текущего трека; 'album'/'genre' — поиск по тексту поля.
        Наведение красит в акцент, уход возвращает базовый цвет роли."""
        def _paint(role):
            try:
                lbl.configure(fg=COLORS[role])
            except tk.TclError:
                pass

        def _click(_e):
            try:
                if kind == "artist":
                    tr = getattr(self.player, "current_track", None)
                    if isinstance(tr, dict):
                        self._open_artist_profile(tr)
                elif kind == "album":
                    self._search_text(getattr(self, "_meta_album_name", ""))
                else:
                    self._search_text(getattr(self, "_meta_genre_first", ""))
            except Exception as e:
                log_error("Meta link click", e)
            return "break"

        lbl.configure(cursor="hand2")
        lbl.bind("<Enter>", lambda _e: _paint("accent"))
        lbl.bind("<Leave>", lambda _e: _paint(base_role))
        lbl.bind("<Button-1>", _click)

    def _search_text(self, query):
        """Поиск по произвольному тексту (клик по альбому/жанру карточки):
        запрос — в поле поиска, открыта вкладка «Поиск», поиск запущен.
        Работает в любом виде интерфейса (default — notebook, остальные —
        сайдбар-навигация _nav_to)."""
        q = str(query or "").strip()
        if not q:
            return
        self.search_var.set(q)
        try:
            if self.layout_key == "default":
                self.notebook.select(self._tabs["search"])
            else:
                self._nav_to("search")
        except Exception as e:
            log_error("Meta link: открытие вкладки поиска", e)
        self.do_search()

    def _apply_metadata(self, meta, with_cover=True):
        try:
            self._last_meta = meta or {}
            # v1.4.18: имена для кликов по карточке (поиск альбома/жанра)
            self._meta_album_name = str(meta.get("album") or "").strip()
            _tags = meta.get("tags") or []
            self._meta_genre_first = str(_tags[0]).strip() if _tags else ""
            self.meta_album_label.configure(cursor="hand2" if self._meta_album_name else "")
            self.meta_genre_label.configure(cursor="hand2" if self._meta_genre_first else "")
            if meta.get("tags"):
                self.meta_genre_label.configure(text=self.t("genre", ", ".join(meta["tags"])))
            else:
                self.meta_genre_label.configure(text="")

            album = meta.get("album", "")
            year = meta.get("year", "")
            parts = []
            if album:
                parts.append(self.t("album", album))
            if year:
                parts.append(self.t("year", year))
            if meta.get("source_used"):
                parts.append(f"[{'+'.join(meta['source_used'])}]")
            self.meta_album_label.configure(text="  •  ".join(parts))

            bio = meta.get("bio", "")
            if bio:
                if len(bio) > 320:
                    bio = bio[:317] + "..."
                self.meta_bio_label.configure(text=bio)
            else:
                self.meta_bio_label.configure(text="")

            img_url = meta.get("album_image") or meta.get("artist_image")
            if with_cover and img_url:
                def load_img():
                    try:
                        from io import BytesIO
                        req = urllib.request.Request(img_url, headers={
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                        })
                        with urllib.request.urlopen(req, timeout=10) as resp:
                            data = resp.read()
                            img = Image.open(BytesIO(data))
                            img = img.resize((COVER_SIZE, COVER_SIZE), Image.LANCZOS)
                            # PhotoImage/виджеты — только в главном потоке
                            self._ui(lambda i=img: self._set_cover_from_img(i))
                    except Exception as e:
                        log_error("Meta cover fallback", e)
                threading.Thread(target=load_img, daemon=True).start()
        except Exception as e:
            log_error("Apply metadata", e)

    # ============================================================
    # ОКНО «О ТРЕКЕ» — полные метаданные любого трека (по запросу)
    # ПКМ по треку в поиске или в избранном -> «О треке»
    # ============================================================
    def _track_duration_str(self, track):
        s = track.get("duration_str")
        if s:
            return str(s)
        try:
            d = float(track.get("duration") or 0)
        except Exception:
            d = 0
        if d <= 0:
            return self.t("dash")
        return self._fmt_time(d / 1000.0 if d >= 10000 else d)

    def _show_track_info(self, track):
        """Окно «О треке»: альбом, год, жанр, длительность, обложка, биография."""
        if not track:
            return
        win = tk.Toplevel(self.root)
        win.title(self.t("info_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.resizable(False, False)

        top = tk.Frame(win, bg=COLORS["bg"])
        top.pack(fill=tk.X, padx=16, pady=(14, 6))

        cover_lbl = tk.Label(top, bg=COLORS["bg_tertiary"])
        cover_lbl.pack(side=tk.LEFT, padx=(0, 14))
        photo = self._make_placeholder_photo(INFO_COVER_SIZE)
        if photo:
            win._info_photo = photo  # держим ссылку, иначе Tk удалит картинку
            cover_lbl.configure(image=photo)

        txts = tk.Frame(top, bg=COLORS["bg"])
        txts.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tk.Label(txts, text=track.get("title", ""), bg=COLORS["bg"], fg=COLORS["fg"],
                 font=ui_font(13, "bold"), anchor=tk.W, wraplength=430,
                 justify=tk.LEFT).pack(fill=tk.X)
        tk.Label(txts, text=track.get("artist", ""), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(10), anchor=tk.W, wraplength=430,
                 justify=tk.LEFT).pack(fill=tk.X)
        badge_name = src_badges().get(track.get("source", ""),
                                      (track.get("source", "").upper() or "?",))[0]
        tk.Label(txts, text=badge_name, bg=COLORS["bg_tertiary"], fg=COLORS["fg_secondary"],
                 font=ui_font(8, "bold"), padx=8, pady=2).pack(anchor=tk.W, pady=(6, 0))

        fields = tk.Frame(win, bg=COLORS["bg"])
        fields.pack(fill=tk.X, padx=16, pady=(2, 4))
        lbl_album = tk.Label(fields, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                             font=ui_font(9), anchor=tk.W)
        lbl_album.pack(fill=tk.X)
        lbl_year = tk.Label(fields, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                            font=ui_font(9), anchor=tk.W)
        lbl_year.pack(fill=tk.X)
        lbl_genre = tk.Label(fields, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                             font=ui_font(9), anchor=tk.W)
        lbl_genre.pack(fill=tk.X)
        lbl_duration = tk.Label(fields, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                                font=ui_font(9), anchor=tk.W)
        lbl_duration.pack(fill=tk.X)

        tk.Label(win, text=self.t("info_about"), bg=COLORS["bg"], fg=COLORS["accent"],
                 font=ui_font(10, "bold"), anchor=tk.W).pack(fill=tk.X, padx=16, pady=(8, 2))
        bio_frame = tk.Frame(win, bg=COLORS["bg"])
        bio_frame.pack(fill=tk.X, padx=16)
        bio_text = tk.Text(bio_frame, height=7, wrap=tk.WORD, bg=COLORS["bg_secondary"],
                           fg=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                           highlightthickness=1, highlightbackground=COLORS["border"],
                           insertbackground=COLORS["fg"])
        bio_sb = ttk.Scrollbar(bio_frame, orient=tk.VERTICAL, command=bio_text.yview,
                               style="Custom.Vertical.TScrollbar")
        bio_text.configure(yscrollcommand=bio_sb.set)
        bio_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        bio_sb.pack(side=tk.RIGHT, fill=tk.Y)
        bio_text.insert("1.0", self.t("info_loading"))
        bio_text.configure(state=tk.DISABLED)

        info_status = tk.Label(win, text=self.t("info_loading"), bg=COLORS["bg"],
                               fg=COLORS["fg_secondary"], font=ui_font(8), anchor=tk.W)
        info_status.pack(fill=tk.X, padx=16, pady=(4, 0))

        btns = tk.Frame(win, bg=COLORS["bg"])
        btns.pack(fill=tk.X, padx=16, pady=12)
        tk.Button(btns, text=self.t("context_play"), command=lambda: self._play_track_ref(track),
                  bg=COLORS["accent"], fg="#ffffff", relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9, "bold"), padx=14, pady=4).pack(side=tk.RIGHT)
        tk.Button(btns, text=self.t("info_close"), command=win.destroy,
                  bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9), padx=14, pady=4).pack(side=tk.RIGHT, padx=(0, 8))

        # Центрируем окно над главным
        win.update_idletasks()
        try:
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - w) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - h) // 3)
            win.geometry(f"+{x}+{y}")
        except Exception:
            pass

        # --- Фоновая загрузка метаданных (UI не блокируем) ---
        def worker():
            meta = {}
            try:
                meta_key = getattr(self, "_meta_source_key", "auto")
                meta = self.meta_fetcher.fetch(
                    track.get("artist", ""), track.get("title", ""),
                    track.get("album"), source=meta_key
                ) or {}
                self._merge_track_meta(meta, track)
            except Exception as e:
                log_error("Track info fetch", e)

            # Обложка: artwork трека -> альбомная из мета -> портрет артиста
            img_url = track.get("artwork_url") or meta.get("album_image") or meta.get("artist_image")
            pil_img = None
            if img_url:
                try:
                    from io import BytesIO
                    req = urllib.request.Request(img_url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                    })
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        data = resp.read()
                    pil_img = Image.open(BytesIO(data))
                    # draft() до resize: пик ОЗУ на JPEG-обложку ниже в разы
                    try:
                        pil_img.draft("RGB", (INFO_COVER_SIZE * 2, INFO_COVER_SIZE * 2))
                    except Exception:
                        pass
                    pil_img = pil_img.convert("RGB")
                    pil_img = pil_img.resize((INFO_COVER_SIZE, INFO_COVER_SIZE), Image.LANCZOS)
                    data = None  # сырые байты ответа больше не нужны
                except Exception as e:
                    log_error("Track info cover", e)

            def apply():
                try:
                    if not win.winfo_exists():
                        return  # окно уже закрыли, пока шли запросы
                except Exception:
                    return
                genre_txt = (", ".join(meta.get("tags") or []) or track.get("genre")
                             or self.t("info_no_meta"))
                album_txt = meta.get("album") or track.get("album") or self.t("info_no_meta")
                year_txt = meta.get("year") or track.get("year") or self.t("info_no_meta")
                lbl_album.configure(text=self.t("album", album_txt))
                lbl_year.configure(text=self.t("year", year_txt))
                lbl_genre.configure(text=self.t("genre", genre_txt))
                lbl_duration.configure(text=self.t("info_duration", self._track_duration_str(track)))
                info_status.configure(text="")
                bio = (meta.get("bio") or "").strip()
                try:
                    bio_text.configure(state=tk.NORMAL)
                    bio_text.delete("1.0", tk.END)
                    bio_text.insert("1.0", bio or self.t("info_no_meta"))
                    bio_text.configure(state=tk.DISABLED)
                except Exception:
                    pass
                if pil_img is not None:
                    try:
                        photo2 = ImageTk.PhotoImage(pil_img)  # PhotoImage — только в главном потоке
                        win._info_photo = photo2
                        cover_lbl.configure(image=photo2)
                    except Exception as e:
                        log_error("Track info photo", e)

            self._ui(apply)

        threading.Thread(target=worker, daemon=True).start()
        return win

    def _show_info_from_search(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
        if 0 <= idx < len(self.current_results):
            self._show_track_info(self.current_results[idx])

    def _show_info_from_fav(self):
        sel = self.fav_tree.selection()
        if not sel:
            return
        idx = int(self.fav_tree.item(sel[0]).get("tags", ["0"])[0])
        tracks = self._fav_results or self.fav_mgr.get_all()
        if 0 <= idx < len(tracks):
            self._show_track_info(tracks[idx])

    # ============================================================
    # ПРОФИЛЬ АРТИСТА (v1.3.22): треки автора в отдельном окне
    # ============================================================
    def _open_artist_from_search(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
        if 0 <= idx < len(self.current_results):
            self._open_artist_profile(self.current_results[idx])

    def _open_artist_from_fav(self):
        sel = self.fav_tree.selection()
        if not sel:
            return
        idx = int(self.fav_tree.item(sel[0]).get("tags", ["0"])[0])
        tracks = self._fav_results or self.fav_mgr.get_all()
        if 0 <= idx < len(tracks):
            self._open_artist_profile(tracks[idx])

    def _open_artist_from_feed(self):
        sel = self.rec_tree.selection()
        if not sel:
            return
        try:
            idx = int(self.rec_tree.item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(self._feed_results):
            self._open_artist_profile(self._feed_results[idx])

    def _on_search_tree_double_click(self, event):
        """Двойной клик в поиске: по колонке «Артист» — профиль артиста,
        по остальным — обычное воспроизведение (очередь выдачи)."""
        try:
            col = self.tree.identify_column(event.x)
        except Exception:
            col = ""
        if col == "#2":   # 2-я колонка = artist (см. cols при создании дерева)
            self._open_artist_from_search()
        else:
            self._on_track_double_click()

    def _open_artist_profile(self, track):
        """Окно «Артист»: треки автора загрузкой в фоне, двойной клик = играть
        (весь список становится очередью). Тема/язык живут через хуки."""
        if not isinstance(track, dict):
            return
        src_key = track.get("source", "")
        src_label = SOURCE_DISPLAY.get(src_key, src_key or "?")
        if not self.artist_profiles.is_supported(track):
            self._ui_set_status(self.t("artist_unsupported", src_label))
            return
        if not track.get("artist_id") and not (track.get("artist") or "").strip():
            self._ui_set_status(self.t("artist_no_id"))
            return
        artist = (track.get("artist") or "").strip() or src_label

        win = tk.Toplevel(self.root)
        win.title(self.t("artist_win_title", artist[:40]))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.geometry("640x470")
        win.minsize(480, 320)

        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w
        _artist_hooks = []

        def _artist_destroyed(e=None):
            if e is not None and e.widget is not win:
                return
            self._dialog_themed = []
            if getattr(self, "_artist_win", {}).get("window") is win:
                self._artist_win = None
            for h in _artist_hooks:
                if h in self._theme_ui_hooks:
                    self._theme_ui_hooks.remove(h)

        win.bind("<Destroy>", _artist_destroyed)

        # Заголовок: артист + бейдж источника
        head = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        head.pack(fill=tk.X, padx=14, pady=(12, 4))
        dlg(tk.Label(head, text=artist, bg=COLORS["bg"], fg=COLORS["fg"],
                     font=ui_font(13, "bold"), anchor="w"),
            bg="bg", fg="fg").pack(side=tk.LEFT, padx=(0, 8))
        badge = src_badges().get(src_key, (src_label.upper(),))
        dlg(tk.Label(head, text=badge[0], bg=COLORS["bg_tertiary"], fg=COLORS["fg_secondary"],
                     font=ui_font(8, "bold"), padx=8, pady=2),
            bg="bg_tertiary", fg="fg_secondary").pack(side=tk.LEFT)
        dlg(tk.Label(head, text=self.t("artist_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(8), anchor="e"),
            bg="bg", fg="fg_secondary").pack(side=tk.RIGHT)

        count_lbl = dlg(tk.Label(win, text=self.t("artist_loading"), bg=COLORS["bg"],
                                 fg=COLORS["accent"], font=ui_font(9), anchor="w"),
                        bg="bg", fg="accent")
        count_lbl.pack(fill=tk.X, padx=14)

        # v1.4.18: панель управления профиля — «Играть всё», «В перемешку»
        # и фильтр по названию. Профиль раньше был «толком не послушать»:
        # единственный путь — двойной клик по строке; теперь весь список
        # запускается одной кнопкой, а искать по 50 трекам можно фильтром.
        ctrl_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        ctrl_row.pack(fill="x", padx=14, pady=(4, 0))

        def _play_profile(shuffle=False):
            st = getattr(self, "_artist_win", None)
            if not st or not st.get("tracks"):
                return
            tracks = list(st["tracks"])
            if shuffle:
                random.shuffle(tracks)
            self.current_results = tracks
            self.playlist_context = "search"
            self._failed_keys.clear()
            self.play_track(0)
            self._highlight_playing()

        dlg(tk.Button(ctrl_row, text=self.t("artist_play_all"), cursor="hand2",
                      relief=tk.FLAT, bg=COLORS["accent"], fg=COLORS["accent_fg"],
                      activebackground=COLORS["accent_hover"],
                      font=ui_font(9, "bold"), padx=10, pady=3,
                      command=lambda: _play_profile(False)),
            bg="accent", fg="accent_fg").pack(side=tk.LEFT, padx=(0, 6))
        dlg(tk.Button(ctrl_row, text=self.t("artist_shuffle"), cursor="hand2",
                      relief=tk.FLAT, bg=COLORS["btn_bg"], fg=COLORS["fg"],
                      activebackground=COLORS["btn_hover"],
                      font=ui_font(9), padx=10, pady=3,
                      command=lambda: _play_profile(True)),
            bg="btn_bg", fg="fg").pack(side=tk.LEFT)

        filter_var = tk.StringVar()
        dlg(tk.Label(ctrl_row, text=self.t("artist_filter"), bg=COLORS["bg"],
                     fg=COLORS["fg_secondary"], font=ui_font(9)),
            bg="bg", fg="fg_secondary").pack(side=tk.RIGHT, padx=(6, 4))
        filter_entry = dlg(tk.Entry(ctrl_row, textvariable=filter_var, width=24,
                                    relief=tk.FLAT, bg=COLORS["bg_tertiary"],
                                    fg=COLORS["fg"], insertbackground=COLORS["fg"],
                                    font=ui_font(9)),
                           bg="bg_tertiary", fg="fg", insertbackground="fg")
        filter_entry.pack(side=tk.RIGHT)
        filter_var.trace_add("write", lambda *_a: _refill())

        # Список треков
        list_frame = dlg(tk.Frame(win, bg=COLORS["bg_secondary"]), bg="bg_secondary")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 0))
        a_cols = ("#", "title", "duration")
        a_tree = ttk.Treeview(list_frame, columns=a_cols, show="headings",
                              style="Custom.Treeview", selectmode="browse")
        a_tree.heading("#", text=self.t("col_num"), anchor=tk.W)
        a_tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        a_tree.heading("duration", anchor=tk.CENTER)
        self._vec_heading(a_tree, "duration", "clock")
        a_tree.column("#", width=36, minwidth=36, anchor=tk.W)
        a_tree.column("title", width=460, minwidth=200, anchor=tk.W)
        a_tree.column("duration", width=64, minwidth=64, anchor=tk.CENTER)
        a_tree.tag_configure("even", background=COLORS["zebra"])
        a_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        a_tree.tag_configure("playing", foreground=COLORS["accent"])
        a_sb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=a_tree.yview,
                             style="Custom.Vertical.TScrollbar")
        a_tree.configure(yscrollcommand=a_sb.set)
        a_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        a_sb.pack(side=tk.RIGHT, fill=tk.Y)

        # Меню окна: играть / в избранное / о треке
        a_menu = tk.Menu(win, tearoff=0, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                         activebackground=COLORS["hover"], activeforeground=COLORS["fg"])
        a_menu.add_command(label=self.t("context_play"), command=lambda: self._artist_win_play())
        a_menu.add_command(label=self.t("context_add"), command=lambda: self._artist_win_fav())
        a_menu.add_command(label=self.t("info"), command=lambda: self._artist_win_info())

        # Состояние окна: треки, поколение (защита от устаревших ответов)
        self._artist_win = {"window": win, "tree": a_tree, "tracks": [], "seq": 0}

        def _show_menu(event):
            row = a_tree.identify_row(event.y)
            if row:
                a_tree.selection_set(row)
            if a_tree.selection():
                try:
                    a_menu.tk_popup(event.x_root, event.y_root)
                finally:
                    a_menu.grab_release()

        a_tree.bind("<Double-1>", lambda e: self._artist_win_play())
        a_tree.bind("<Return>", lambda e: self._artist_win_play())
        a_tree.bind("<Button-3>", _show_menu)

        def _fill(tracks):
            """Заполнить список (главный поток) с учётом фильтра по названию.
            Тег строки — ИСХОДНЫЙ индекс в st["tracks"] (фильтр прячет строки,
            но не перенумеровывает треки — воспроизведение адресуется по нему)."""
            try:
                a_tree.delete(*a_tree.get_children())
            except tk.TclError:
                return
            q = (filter_var.get() or "").strip().lower()
            shown = 0
            for i, t in enumerate(tracks):
                title = str(t.get("title", "Unknown"))
                if q and q not in title.lower():
                    continue
                a_tree.insert("", tk.END, values=(
                    i + 1, title, t.get("duration_str", "0:00")),
                    tags=(str(i), "even" if shown % 2 == 0 else "odd"))
                shown += 1
            base = len(tracks)
            txt = self.t("artist_tracks_count", base)
            if q and shown != base:
                txt += f" ({shown})"
            try:
                count_lbl.configure(text=txt)
            except tk.TclError:
                pass

        def _refill():
            st = getattr(self, "_artist_win", None)
            if st and st.get("window") is win:
                _fill(st.get("tracks") or [])

        # --- Фоновая загрузка (UI не блокируем, как в ленте) ---
        self._artist_win["seq"] += 1
        seq = self._artist_win["seq"]

        def loader():
            tracks, reason = self.artist_profiles.get_tracks(track, limit=50)
            self._ui(lambda: self._artist_win_loaded(seq, tracks, reason, _fill))

        threading.Thread(target=loader, daemon=True).start()

        # Центрируем окно над главным
        win.update_idletasks()
        try:
            w, h = win.winfo_reqwidth(), win.winfo_reqheight()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - w) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - h) // 3)
            win.geometry(f"+{x}+{y}")
        except Exception:
            pass
        return win

    def _artist_win_loaded(self, seq, tracks, reason, fill_fn):
        """Результат загрузки профиля в главном потоке: пишем треки, обновляем
        статус. Поколение seq отбрасывает ответ, если окно уже пересоздали.
        (Не поддерживается / нет id отсекаются ДО создания окна, поэтому здесь
        любые reason — это сетевой сбой.)"""
        st = getattr(self, "_artist_win", None)
        if not st or seq != st.get("seq"):
            return
        if reason is not None:
            st["tracks"] = []
            fill_fn([])
            self._ui_set_status(self.t("artist_no_id" if reason == REASON_NO_ID
                                       else "artist_error"))
            return
        st["tracks"] = list(tracks)
        fill_fn(tracks)
        if tracks and tracks[0].get("profile_fallback"):
            # v1.3.25: источник трека недоступен — профиль собран по имени
            self._ui_set_status(self.t("artist_fallback"))
        elif not tracks:
            self._ui_set_status(self.t("artist_empty"))

    def _artist_win_play(self):
        """Двойной клик в окне профиля: трек становится очередью артиста."""
        st = getattr(self, "_artist_win", None)
        if not st or not st.get("tracks"):
            return
        sel = st["tree"].selection()
        if not sel:
            return
        try:
            idx = int(st["tree"].item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if not (0 <= idx < len(st["tracks"])):
            return
        self.current_results = list(st["tracks"])
        self.playlist_context = "search"
        self._failed_keys.clear()
        self.play_track(idx)
        self._highlight_playing()

    def _artist_win_fav(self):
        """ПКМ в окне профиля: добавить/убрать трек в избранном."""
        st = getattr(self, "_artist_win", None)
        if not st or not st.get("tracks"):
            return
        sel = st["tree"].selection()
        if not sel:
            return
        try:
            idx = int(st["tree"].item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if not (0 <= idx < len(st["tracks"])):
            return
        track = st["tracks"][idx]
        if self.fav_mgr.is_favorite(track):
            if self.fav_mgr.remove_by_track(track):
                self.status_label.configure(text=self.t("fav_removed", track["title"][:30] + "..."))
        else:
            if self.fav_mgr.add(track):
                self.status_label.configure(text=self.t("fav_added", track["title"][:30] + "..."))
        self.refresh_favorites()

    def _artist_win_info(self):
        """ПКМ в окне профиля: «О треке» для выбранного пункта."""
        st = getattr(self, "_artist_win", None)
        if not st or not st.get("tracks"):
            return
        sel = st["tree"].selection()
        if not sel:
            return
        try:
            idx = int(st["tree"].item(sel[0]).get("tags", ["0"])[0])
        except Exception:
            return
        if 0 <= idx < len(st["tracks"]):
            self._show_track_info(st["tracks"][idx])

    def _show_fav_context(self, event):
        row = self.fav_tree.identify_row(event.y)
        if row:
            self.fav_tree.selection_set(row)
            self._ctx_last_track = self._ctx_track_for(self.fav_tree, event)
            self.fav_context.post(event.x_root, event.y_root)

    def _play_track_ref(self, track):
        """Запуск трека из окна «О треке»: ищем его в очереди/избранном,
        нет — добавляем в конец текущей очереди."""
        if not track:
            return
        key = self._track_key(track)
        for i, t in enumerate(self.current_results):
            if self._track_key(t) == key:
                self.playlist_context = "search"
                self._failed_keys.clear()
                self.play_track(i)
                return
        favs = self._fav_results or self.fav_mgr.get_all()
        for i, t in enumerate(favs):
            if self._track_key(t) == key:
                self.current_results = favs
                self.playlist_context = "favorites"
                self._failed_keys.clear()
                self.play_track(i)
                return
        self.current_results = list(self.current_results) + [track]
        self.playlist_context = "search"
        self._failed_keys.clear()
        self.play_track(len(self.current_results) - 1)

    def toggle_play(self):
        if not self.player.is_playing and not self.player.is_paused:
            # Возобновить очередь, если она была (стоп -> play)
            if self.current_results and 0 <= self.current_track_idx < len(self.current_results):
                # ⏵ возобновление (v1.3.29): предзагруженный трек прошлого
                # запуска стартует с сохранённой секунды — один раз
                start_at = self._resume_start_at
                self._resume_start_at = None
                self._resume_pending = False
                self.play_track(self.current_track_idx, start_at=start_at)
                return
            # Иначе — трек из активной вкладки (учитываем, где находится пользователь)
            try:
                tab = self.notebook.index(self.notebook.select())
            except Exception:
                tab = 0
            if tab == 1:
                self.play_all_favorites()
                return
            if tab == 2:
                # Play из ленты: выбранное или первый пункт (если ещё ничего не выбрано)
                if self.rec_tree.selection():
                    self._on_feed_double_click()
                elif self._feed_results:
                    self.current_results = list(self._feed_results)
                    self.playlist_context = "search"
                    self._failed_keys.clear()
                    self.play_track(0)
                return
            if tab == 3:
                # Play из плейлистов: играем выбранный плейлист (v1.3.28)
                self.play_selected_playlist()
                return
            sel = self.tree.selection()
            if sel:
                idx = int(self.tree.item(sel[0]).get("tags", ["0"])[0])
                self.playlist_context = "search"
                self.play_track(idx)
            elif self.current_results:
                self.playlist_context = "search"
                self.play_track(0)
            return
        self.player.pause()
        if self.player.is_paused:
            self._set_play_icon(False)
            self.status_label.configure(text=self.t("paused"))
        else:
            self._set_play_icon(True)
            track = self.player.current_track or {}
            src = track.get("source", "?")[:2].upper()
            self.status_label.configure(text=f"[{src}] ▶ {track.get('artist', '')} — {track.get('title', '')[:30]}...")

    def stop(self):
        self._play_seq += 1  # отменяем все ещё висящие воркеры загрузки
        self._failed_keys.clear()  # битые из прошлой сессии очереди не должны портить новую
        self.player.stop()
        self._set_play_icon(False)
        self.progress_bar.set_value(0)
        self.progress_label.configure(text="0:00 / 0:00")
        self._reset_chapters_ui()  # v1.4.0: главы остановленного трека не актуальны
        self.meta_genre_label.configure(text="")
        self.meta_album_label.configure(text="")
        self.meta_bio_label.configure(text="")
        self._meta_album_name = ""
        self._meta_genre_first = ""
        self._set_source_badge("", active=False)
        self._last_meta = {}
        self.status_label.configure(
            text=f"{self.t('stopped')} | ♥:{len(self.fav_mgr.get_all())} | Cache: {get_cache_size_mb()} MB"
        )
        self._highlight_playing()
        self.root.title(f"LRed v{VERSION}")

    def play_next(self):
        # 🔀 Перемешивание (v1.3.29): ручной ⏭ тоже случайный, но если весь
        # список уже сыгран — начинаем новый проход (пользователь просит
        # трек — долг перед ним всегда есть, в отличие от конца трека)
        if self.shuffle_mode and len(self.current_results) > 1:
            idx = self._shuffle_next_index()
            if idx is None:
                idx = self._shuffle_next_index(wrap=True)
            if idx is not None:
                self.play_track(idx)
                return
        nxt = self.current_track_idx + 1
        if 0 <= nxt < len(self.current_results):
            self.play_track(nxt)
            return
        # Конец очереди — та же логика, что и при естественном конце трека
        self._advance_queue()

    def play_prev(self):
        if self.current_track_idx > 0:
            self.play_track(self.current_track_idx - 1)
        elif self.current_results and self.loop_enabled and self.current_track_idx == 0:
            self.play_track(len(self.current_results) - 1)
        elif self.current_results and self.current_track_idx == 0:
            self.play_track(0)  # перемотать текущий с начала

    def seek_forward(self):
        pos, dur = self.player.get_progress()
        self.player.seek(min(pos + 10, dur - 1) if dur > 0 else pos + 10)
        self.status_label.configure(text=self.t("seek_fwd"))
        self.root.after(1500, lambda: self._restore_status())

    def seek_back(self):
        pos, _ = self.player.get_progress()
        self.player.seek(max(0, pos - 10))
        self.status_label.configure(text=self.t("seek_bwd"))
        self.root.after(1500, lambda: self._restore_status())

    def _restore_status(self):
        if self.player.is_playing:
            track = self.player.current_track or {}
            src = track.get("source", "?")[:2].upper()
            self.status_label.configure(
                text=f"[{src}] ▶ {track.get('artist', '')} — {track.get('title', '')[:30]}... | Cache: {get_cache_size_mb()} MB"
            )
        else:
            self.status_label.configure(
                text=f"{self.t('ready')} | ♥:{len(self.fav_mgr.get_all())} | Cache: {get_cache_size_mb()} MB"
            )

    def _on_volume_change(self, val):
        v = float(val)
        self.player.set_volume(v)
        self.config["volume"] = v
        # Дебаунс записи конфига: слайдер шлёт событие на каждый тик
        if self._vol_save_id:
            try:
                self.root.after_cancel(self._vol_save_id)
            except Exception:
                pass
        self._vol_save_id = self.root.after(800, save_config, self.config)

    def _schedule_ui_update(self):
        """Тик UI 250 мс (v1.3.19: было 500). Позиция читается ЖИВО из
        player.get_position() — не из self.position, который фоновый поток
        обновляет раз в 0.5 с (суммарное устаревание достигало ~1 с —
        текст песни отставал). Время бора не растёт: чтение float из SDL
        и один set_value — копейки даже для слабых машин."""
        if self.player.is_playing:
            pos = self.player.get_position()
            if self.player.duration > 0:
                self.progress_bar.set_value(pos / self.player.duration)
            self.progress_label.configure(text=self.player.get_progress_str())
            # v1.4.0: подпись текущей главы у прогресс-бара
            self._update_chapter_label(pos)
            # Текст песни: подсветка текущей строки (только при открытой панели)
            if self._lyrics_open and self.lyrics_panel is not None:
                try:
                    self.lyrics_panel.update_position(pos)
                except tk.TclError:
                    pass
        # v1.4.16: автосейв «что играет» — power off больше не откатывает
        # очередь/позицию к прошлому чистому выходу (пишет только при изменениях)
        self._autosave_playback_tick()
        # v1.4.0: умная предзагрузка следующего трека (сам стережёт порог)
        self._update_job = self.root.after(250, self._schedule_ui_update)

    # ============================================================
    # ТЕКСТ ПЕСНИ (v1.3.18) — как в Spotify: 🎤 / Ctrl+L.
    # Панель LyricsPanel (lyrics.py) рисует строки канвасом; позиция приходит
    # из _schedule_ui_update (раз в 500 мс). Фетч ленивый: сеть ходит только
    # при открытой панели и при смене трека; результаты кэшируются на диск.
    # ============================================================
    def _current_playing_track(self):
        try:
            if 0 <= self.current_track_idx < len(self.current_results):
                return self.current_results[self.current_track_idx]
        except Exception:
            pass
        return None

    def _toggle_lyrics(self):
        if self._lyrics_open:
            self._hide_lyrics_panel()
        else:
            self._show_lyrics_panel()

    def _hotkey_toggle_lyrics(self, event=None):
        # v1.3.30-фикс: guard от полей ввода (см. _hotkey_next_theme)
        if is_typing(self.root.focus_get()):
            return None
        self._toggle_lyrics()
        return "break"

    def _show_lyrics_panel(self):
        if self._lyrics_open:
            return
        self._lyrics_open = True
        self.lyrics_panel = LyricsPanel(
            self.root, t_func=self.t, ui_family=self.ui_family,
            fa_font=self.fa_font_small, seek_callback=self._lyrics_seek,
            on_close=self._hide_lyrics_panel,
            shift_ms=self._lyrics_shift_ms, on_shift_change=self._on_lyrics_shift)
        # before=self.notebook — панель встает над карточкой метаданных,
        # под списками (списки остаются растягиваемыми); в видах Spotify/Nuclear
        # notebook живёт внутри слота оболочки — панель переезжает туда же
        slot = self._content_slot()
        if slot is not None:
            self.lyrics_panel.pack(in_=slot, fill=tk.X, side=tk.BOTTOM,
                                   before=self._page_anchor())
        else:
            self.lyrics_panel.pack(fill=tk.X, side=tk.BOTTOM, before=self.notebook)
        self.lyrics_panel.set_loading()
        self._lyrics_maybe_fetch()
        self.config.setdefault("ui", {})["lyrics_open"] = True
        save_config(self.config)
        log_info("Lyrics panel: opened")

    def _hide_lyrics_panel(self):
        if not self._lyrics_open:
            return
        self._lyrics_open = False
        self._lyrics_seq += 1  # летящий фетч больше не актуален
        if self.lyrics_panel is not None:
            try:
                self.lyrics_panel.destroy()
            except tk.TclError:
                pass
            self.lyrics_panel = None
        self.config.setdefault("ui", {})["lyrics_open"] = False
        save_config(self.config)
        log_info("Lyrics panel: closed")

    def _lyrics_on_track_start(self, track):
        """Новый трек пошёл — при открытой панели сбрасываем её и ищем текст."""
        if not self._lyrics_open:
            return
        if self.lyrics_panel is not None:
            try:
                self.lyrics_panel.set_loading()
            except tk.TclError:
                pass
        self._lyrics_fetch_async(track)

    def _lyrics_maybe_fetch(self):
        """Панель открыли: показать готовый результат или запустить поиск.
        Без играющего трека — приглашение вместо слепого запроса в сеть."""
        if not self._lyrics_open:
            return
        track = self._current_playing_track()
        if not track:
            if self.lyrics_panel is not None:
                try:
                    self.lyrics_panel.set_message("lyrics_no_track")
                except tk.TclError:
                    pass
            return
        key = self._track_key(track)
        state = self._lyrics_state
        if state and state.get("key") == key:
            if self.lyrics_panel is not None:
                try:
                    self.lyrics_panel.set_result(state["result"])
                except tk.TclError:
                    pass
            return
        self._lyrics_fetch_async(track)

    def _lyrics_fetch_async(self, track):
        """Фетч текста в worker-потоке (никогда не трогает Tk напрямую)."""
        if not track:
            return
        self._lyrics_seq += 1
        seq = self._lyrics_seq
        key = self._track_key(track)
        artist = track.get("artist") or ""
        title = track.get("title") or ""
        # длительность: сначала точная из плеера, затем обещанная источником (мс)
        duration = 0.0
        try:
            duration = float(self.player.duration or 0)
        except Exception:
            duration = 0.0
        if not duration:
            try:
                duration = float(track.get("duration") or 0) / 1000.0
            except (TypeError, ValueError):
                duration = 0.0
        audio_path = getattr(self.player, "_current_file", None)

        def worker():
            res = self._lyrics_fetcher.fetch(
                artist, title, duration=duration or None, audio_path=audio_path)
            self._ui(lambda r=res, s=seq, k=key: self._lyrics_apply(k, r, s))

        threading.Thread(target=worker, daemon=True).start()

    def _lyrics_apply(self, key, result, seq):
        """Результат фетча вернулся в главный поток: показываем, если трек ещё тот."""
        if seq != self._lyrics_seq:
            return  # трек сменился / панель закрыли — результат не актуален
        self._lyrics_state = {"key": key, "result": result}
        if self._lyrics_open and self.lyrics_panel is not None:
            try:
                self.lyrics_panel.set_result(result)
            except tk.TclError:
                pass

    def _lyrics_seek(self, sec):
        """Клик по строке текста — перемотка песни к этой строке."""
        try:
            if self.player.is_playing:
                self.player.seek(float(sec))
        except Exception as e:
            log_error("Lyrics seek", e)

    def _on_lyrics_shift(self, ms):
        """Калибровка ± в шапке панели: сдвиг подсветки текста, мс.
        Глобальный (как в Spotify) — сохраняем в config."""
        self._lyrics_shift_ms = int(ms)
        self.config["lyrics_shift_ms"] = self._lyrics_shift_ms
        save_config(self.config)

    def _init_tray(self):
        try:
            import pystray
            from PIL import Image
            icon_img = Image.new("RGB", (64, 64), color=(15, 15, 15))
            menu = pystray.Menu(
                pystray.MenuItem(self.t("tray_show"), self._show_window),
                pystray.MenuItem("Play/Pause", self.toggle_play),
                pystray.MenuItem("Stop", self.stop),
                pystray.MenuItem(self.t("tray_exit"), self._exit_from_tray),
            )
            self.tray_icon = pystray.Icon("lred", icon_img, "LRed", menu)
        except ImportError:
            self.tray_icon = None

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()

    def _exit_from_tray(self):
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.quit()

    def _init_hotkeys(self):
        # v1.3.37: pynput резолвит бэкенд через importlib (pynput.keyboard._win32
        # / ._xorg) — PyInstaller его не видел, в сборке from pynput import
        # keyboard падал с ImportError и хоткеи молча отключались (fixed в spec).
        # media_stop есть на Windows, но НЕТ в X11-перечне pynput — getattr.
        try:
            from pynput import keyboard
            media_stop = getattr(keyboard.Key, "media_stop", None)

            def on_press(key):
                try:
                    if key == keyboard.Key.media_play_pause:
                        self._ui(self.toggle_play)
                    elif key == keyboard.Key.media_next:
                        self._ui(self.play_next)
                    elif key == keyboard.Key.media_previous:
                        self._ui(self.play_prev)
                    elif media_stop is not None and key == media_stop:
                        self._ui(self.stop)
                except Exception as e:
                    log_error("Hotkeys", e)

            self._hotkeys_listener = keyboard.Listener(on_press=on_press)
            self._hotkeys_listener.daemon = True
            self._hotkeys_listener.start()
            log_info("[INFO] Медиа-хоткеи (глобальные): pynput OK")
        except ImportError as e:
            # macOS: pynput исключён из сборки намеренно; в замороженных
            # бинарях до 1.3.37 сюда попадали Windows/Linux из-за ._win32/._xorg
            log_info(f"[INFO] Медиа-хоткеи недоступны: {e.__class__.__name__}")
        except Exception as e:
            log_error("Hotkeys", e)

    # ============================================================
    # ЭКВАЛАЙЗЕР (v1.3.19): пресеты локализованы и переживают перезапуск,
    # смена полос НЕ перезапускает трек с 0:00 — ffmpeg считает новую
    # версию в worker-потоке (GUI не замирает), затем файл подменяется
    # с сохранением позиции (swap_eq_file). Подъём полос ограничивается
    # alimiter'ом — бас +12дБ больше не хрипит на громких пиках.
    # ============================================================
    EQ_PRESET_KEYS = ("off", "bass", "vocal", "rock", "electronic", "vshape", "custom")
    EQ_PRESETS = {
        "off":        {"enabled": False, "bass": 0,  "freq": 80,  "width": 80,  "mid": 0,  "treble": 0},
        "bass":       {"enabled": True,  "bass": 10, "freq": 90,  "width": 80,  "mid": -1, "treble": 2},
        "vocal":      {"enabled": True,  "bass": -2, "freq": 80,  "width": 80,  "mid": 5,  "treble": 3},
        "rock":       {"enabled": True,  "bass": 6,  "freq": 90,  "width": 90,  "mid": 2,  "treble": 4},
        "electronic": {"enabled": True,  "bass": 9,  "freq": 70,  "width": 110, "mid": 0,  "treble": 6},
        "vshape":     {"enabled": True,  "bass": 7,  "freq": 70,  "width": 120, "mid": -3, "treble": 7},
    }

    def _eq_values(self):
        return [self.t("eq_" + k) for k in self.EQ_PRESET_KEYS]

    def _eq_key(self):
        """Ключ пресета по текущей (локализованной) подписи комбо."""
        label = self.eq_preset_var.get()
        for k in self.EQ_PRESET_KEYS:
            if label == self.t("eq_" + k):
                return k
        return "custom"

    def refresh_eq_combo(self):
        """Язык сменился — переподписываем значения комбо, ключ сохраняем."""
        self.eq_preset_combo.configure(values=self._eq_values())
        key = getattr(self.player, "eq_preset", "off")
        if key not in self.EQ_PRESET_KEYS:
            key = "off"
        self.eq_preset_var.set(self.t("eq_" + key))

    def _save_eq_config(self):
        self.config["eq"] = {
            "preset": getattr(self.player, "eq_preset", "off") or "off",
            "enabled": bool(self.player.eq_enabled),
            "bass": float(self.eq_bass_var.get()),
            "freq": int(self.eq_bass_freq_var.get()),
            "width": int(self.eq_bass_w_var.get()),
            "mid": float(self.eq_mid_var.get()),
            "treble": float(self.eq_treble_var.get()),
        }
        save_config(self.config)

    def _restore_eq_config(self):
        cfg = self.config.get("eq") or {}
        key = cfg.get("preset", "off")
        if key not in self.EQ_PRESET_KEYS:
            key = "off"
        p = self.EQ_PRESETS.get(key) or {}
        self.eq_preset_var.set(self.t("eq_" + key))
        # «Свои» — дефолты слайдеров (как были до персиста)
        self.eq_bass_var.set(float(cfg.get("bass", p.get("bass", 5))))
        self.eq_bass_freq_var.set(float(cfg.get("freq", p.get("freq", 80))))
        self.eq_bass_w_var.set(float(cfg.get("width", p.get("width", 80))))
        self.eq_mid_var.set(float(cfg.get("mid", p.get("mid", 0))))
        self.eq_treble_var.set(float(cfg.get("treble", p.get("treble", 2))))
        self.player.eq_enabled = bool(cfg.get("enabled", p.get("enabled", False)))
        self.player.eq_preset = key
        self.player.eq_bass_gain = float(self.eq_bass_var.get())
        self.player.eq_bass_freq = int(self.eq_bass_freq_var.get())
        self.player.eq_bass_width = int(self.eq_bass_w_var.get())
        self.player.eq_mid_gain = float(self.eq_mid_var.get())
        self.player.eq_treble_gain = float(self.eq_treble_var.get())

    def _on_eq_preset(self, event=None):
        key = self._eq_key()
        if key not in self.EQ_PRESET_KEYS and key != "custom":
            return
        # Двигаем слайдеры сами: tk.Scale шлёт command при программном
        # var.set — флаг не даёт пресету мгновенно стать «Свои»
        self._eq_preset_guard = True
        try:
            if key != "custom":
                p = self.EQ_PRESETS[key]
                self.eq_bass_var.set(p["bass"])
                self.eq_bass_freq_var.set(p["freq"])
                self.eq_bass_w_var.set(p["width"])
                self.eq_mid_var.set(p["mid"])
                self.eq_treble_var.set(p["treble"])
        finally:
            self._eq_preset_guard = False
        self.player.eq_enabled = True if key == "custom" else self.EQ_PRESETS[key]["enabled"]
        self.player.eq_preset = key
        self.player.eq_bass_gain = self.eq_bass_var.get()
        self.player.eq_bass_freq = self.eq_bass_freq_var.get()
        self.player.eq_bass_width = self.eq_bass_w_var.get()
        self.player.eq_mid_gain = self.eq_mid_var.get()
        self.player.eq_treble_gain = self.eq_treble_var.get()
        log_info(f"[EQ] Preset: {key}")
        self._apply_sound_btn()
        self._save_eq_config()
        self._eq_apply_now()

    def _on_eq_param(self, val=None):
        if getattr(self, "_eq_preset_guard", False):
            return
        if self._eq_key() != "custom":
            self.eq_preset_var.set(self.t("eq_custom"))
        self.player.eq_enabled = True
        self.player.eq_preset = "custom"
        self.player.eq_bass_gain = self.eq_bass_var.get()
        self.player.eq_bass_freq = self.eq_bass_freq_var.get()
        self.player.eq_bass_width = self.eq_bass_w_var.get()
        self.player.eq_mid_gain = self.eq_mid_var.get()
        self.player.eq_treble_gain = self.eq_treble_var.get()
        self._apply_sound_btn()
        self._save_eq_config()
        # Debounced live apply
        if hasattr(self, '_eq_restart_id'):
            self.root.after_cancel(self._eq_restart_id)
        self._eq_restart_id = self.root.after(400, self._eq_apply_now)

    def _eq_apply_now(self):
        """Пересчитать звуковые варианты играющего трека (EQ + скорость/тон).
        ffmpeg в worker-потоке — GUI не зависает на секунды, как раньше
        (subprocess.run блокировал главный поток до 90 с). Не играем —
        параметры уже сохранены, следующий трек возьмёт их при старте."""
        self._variants_apply_now()

    def _speed_apply_now(self):
        """Пересчитать скорость/тон играющего трека (EQ сверху, если включён)."""
        self._variants_apply_now()

    def _variants_apply_now(self):
        """Единый пайплайн v1.4.0: apply_eq(orig) -> apply_speed(eq-выход) ->
        подмена файла на лету с сохранением позиции. Один воркер на обе живые
        смены (EQ и скорость), чтобы две обработки не гонялись за одним файлом."""
        if not self.player.is_playing:
            return
        if self.current_track_idx < 0 or self.current_track_idx >= len(self.current_results):
            return
        orig = getattr(self.player, "_current_original", None)
        if not orig or not os.path.exists(orig):
            return  # нет исходника (трек ещё качается) — применится при следующем старте
        self._speed_seq += 1
        seq = self._speed_seq
        play_seq = self._play_seq
        self._ui_set_status(self.t("speed_processing") if self.player.speed_enabled()
                            else self.t("eq_processing"))
        log_info(f"[SOUND] Live apply: eq={self.player.eq_enabled}/{self.player.eq_preset} "
                 f"speed={self.player.speed_rate}/pitch={self.player.pitch_semitones}")

        def worker():
            f = None
            rate = 1.0
            try:
                f = self.player.apply_eq(orig) if self.player.eq_enabled else orig
                if self.player.speed_enabled() and f:
                    sp = self.player.apply_speed(f)
                    if sp and sp != f:
                        f = sp
                        rate = self.player._speed_active_for(True)
            except Exception as e:
                log_error("Variants worker", e)
                f = None
            self._ui(lambda ff=f, r=rate, s=seq, ps=play_seq: self._variants_swapped(ff, r, s, ps))

        threading.Thread(target=worker, daemon=True).start()

    def _variants_swapped(self, f, rate, seq, play_seq):
        """ffmpeg закончил: подменяем файл, если трек и позиция актуальны."""
        if seq != self._speed_seq or play_seq != self._play_seq:
            return  # трек сменили / параметры трогают снова — результат не актуален
        if not f:
            self._ui_set_status(self.t("speed_error") if self.player.speed_enabled()
                                else self.t("eq_error"))
            self.root.after(1500, self._restore_status)
            return
        ok = self.player.swap_file(f, rate=rate)
        if ok:
            self._ui_set_status(self.t("speed_applied") if self.player.speed_enabled()
                                else self.t("eq_applied"))
        else:
            self._ui_set_status(self.t("speed_error") if self.player.speed_enabled()
                                else self.t("eq_error"))
        try:
            gc.collect()  # после пайплайна ffmpeg/PIL cycles не копим
        except Exception:
            pass
        self.root.after(1500, self._restore_status)

    # ============================================================
    # СКОРОСТЬ / ТОН (v1.4.0) — Nightcore / Slowed+Reverb
    # ============================================================
    def _restore_speed_config(self):
        cfg = self.config.get("speed") or {}
        try:
            rate = max(0.75, min(1.5, float(cfg.get("rate", 1.0))))
        except Exception:
            rate = 1.0
        try:
            pitch = max(-6.0, min(6.0, float(cfg.get("pitch", 0.0))))
        except Exception:
            pitch = 0.0
        self.player.speed_rate = rate
        self.player.pitch_semitones = pitch
        self.player.speed_reverb = bool(cfg.get("echo", False))
        self._update_speed_badge()

    def _save_speed_config(self):
        self.config["speed"] = {
            "rate": float(self.player.speed_rate),
            "pitch": float(self.player.pitch_semitones),
            "echo": bool(self.player.speed_reverb),
        }
        save_config(self.config)

    def _update_speed_badge(self):
        """Подпись у кнопки: активные значения скорости/тона или пусто."""
        try:
            if self.player.speed_enabled():
                self.speed_label.configure(text=self.t(
                    "speed_active", f"{self.player.speed_rate:.2f}x",
                    f"{self.player.pitch_semitones:+.1f}").strip())
            else:
                self.speed_label.configure(text="")
        except Exception:
            pass

    # (старый _apply_speed_btn перенесён к окну «Звук»: _apply_sound_btn + алиас)

    # ============================================================
    # ОКНО «ЗВУК» (v1.4.2): эквалайзер + скорость/тон — отдельное окно
    # по одной кнопке в транспорте. Постоянное скрытое Toplevel:
    # показ/скрытие — deiconify/withdraw, пересоздания нет.
    # ============================================================
    def _build_sound_panel(self):
        # Постоянное скрытое окно (withdraw): виджеты создаются один раз,
        # окно только показывается/прячется — параметры EQ/скорости живут
        # и применяются даже при закрытом окне (restore/save/config — как раньше).
        win = tk.Toplevel(self.root)
        self._sound_win = win
        self._speed_win = win  # совместимость со старыми ссылками
        win.title(self.t("sound_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(self.root)
        win.resizable(False, False)
        win.withdraw()
        win.protocol("WM_DELETE_WINDOW", win.withdraw)
        win.bind("<Escape>", lambda _e: win.withdraw())
        panel = win
        self._sound_i18n = []  # (виджет, ключ i18n) — смена языка обновляет тексты

        _t = self._reg(tk.Label(panel, text=self.t("sound_title"), bg=COLORS["bg"], fg=COLORS["fg"],
                           font=ui_font(12, "bold"), anchor="w"),
                  bg="bg", fg="fg")
        _t.pack(fill="x", padx=18, pady=(12, 2))
        self._sound_i18n.append((_t, "sound_title"))

        # --- Эквалайзер ---
        _t = self._reg(tk.Label(panel, text=self.t("eq_section"), bg=COLORS["bg"], fg=COLORS["accent"],
                           font=ui_font(10, "bold"), anchor="w"),
                  bg="bg", fg="accent")
        _t.pack(fill="x", padx=18, pady=(6, 2))
        self._sound_i18n.append((_t, "eq_section"))

        # Preset — значения комбо локализованы; стабильные ключи лежат в
        # EQ_PRESET_KEYS и пишутся в конфиг (v1.3.19: пресетов стало больше)
        self.eq_preset_var = tk.StringVar(value=self.t("eq_off"))
        self.eq_preset_combo = ttk.Combobox(panel, textvariable=self.eq_preset_var,
                                            values=self._eq_values(),
                                            width=14, state="readonly", font=ui_font(9),
                                            style="Custom.TCombobox")
        self.eq_preset_combo.pack(fill="x", padx=18, pady=(0, 6))
        self.eq_preset_combo.bind("<<ComboboxSelected>>", self._on_eq_preset)

        def _eqrow():
            fr = self._reg(tk.Frame(panel, bg=COLORS["bg"]), bg="bg")
            fr.pack(fill="x", padx=18, pady=(2, 0))
            return fr

        def _eqscale(row, var, lo, hi, res, length):
            return self._reg(tk.Scale(row, from_=lo, to=hi, resolution=res, orient=tk.HORIZONTAL,
                            variable=var, bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                            highlightthickness=0, troughcolor=COLORS["bg_tertiary"],
                            activebackground=COLORS["accent"], showvalue=True,
                            length=length, sliderlength=12, width=12, bd=0,
                            command=self._on_eq_param),
                            bg="bg", fg="fg_secondary", troughcolor="bg_tertiary", activebackground="accent")

        # НЧ (Bass) — усиление; отдельной строкой частота и ширина
        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("eq_bass"), bg=COLORS["bg"], fg=COLORS["fg"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "eq_bass"))
        self.eq_bass_var = tk.DoubleVar(value=5)
        self.eq_bass_scale = _eqscale(row, self.eq_bass_var, -15, 15, 1, 160)
        self.eq_bass_scale.pack(side=tk.LEFT, padx=(4, 0))

        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("eq_freq_lbl"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg_secondary")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "eq_freq_lbl"))
        self.eq_bass_freq_var = tk.DoubleVar(value=80)
        self.eq_bass_freq_scale = _eqscale(row, self.eq_bass_freq_var, 20, 500, 10, 110)
        self.eq_bass_freq_scale.pack(side=tk.LEFT, padx=(4, 0))
        self._reg(tk.Label(row, text="Hz", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                  font=ui_font(8)), bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(2, 8))
        self.eq_bass_w_var = tk.DoubleVar(value=80)
        self.eq_bass_w_scale = _eqscale(row, self.eq_bass_w_var, 10, 300, 10, 110)
        self.eq_bass_w_scale.pack(side=tk.LEFT, padx=(4, 0))
        self._reg(tk.Label(row, text="W", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                  font=ui_font(8)), bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(2, 0))

        # СЧ (Mid)
        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("eq_mid_row"), bg=COLORS["bg"], fg=COLORS["fg"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "eq_mid_row"))
        self.eq_mid_var = tk.DoubleVar(value=0)
        self.eq_mid_scale = _eqscale(row, self.eq_mid_var, -15, 15, 1, 160)
        self.eq_mid_scale.pack(side=tk.LEFT, padx=(4, 0))

        # ВЧ (Treble)
        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("eq_treble_row"), bg=COLORS["bg"], fg=COLORS["fg"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "eq_treble_row"))
        self.eq_treble_var = tk.DoubleVar(value=2)
        self.eq_treble_scale = _eqscale(row, self.eq_treble_var, -15, 15, 1, 160)
        self.eq_treble_scale.pack(side=tk.LEFT, padx=(4, 0))

        self._reg(tk.Frame(panel, bg=COLORS["bg_tertiary"], height=1), bg="bg_tertiary"
                  ).pack(fill="x", padx=18, pady=(10, 6))

        # --- Скорость / Тон (v1.4.0): Nightcore / Slowed+Reverb ---
        _t = self._reg(tk.Label(panel, text=self.t("speed_title"), bg=COLORS["bg"], fg=COLORS["accent"],
                           font=ui_font(10, "bold"), anchor="w"),
                  bg="bg", fg="accent")
        _t.pack(fill="x", padx=18, pady=(0, 2))
        self._sound_i18n.append((_t, "speed_title"))
        self._reg(tk.Label(panel, text="Nightcore / Slowed + Reverb — asetrate + aresample + atempo + aecho",
                           bg=COLORS["bg"], fg=COLORS["fg_secondary"], font=ui_font(8), anchor="w"),
                  bg="bg", fg="fg_secondary").pack(fill="x", padx=18, pady=(0, 4))

        self.speed_rate_var = tk.DoubleVar(value=float(getattr(self.player, "speed_rate", 1.0)))
        self.speed_pitch_var = tk.DoubleVar(value=float(getattr(self.player, "pitch_semitones", 0.0)))
        self.speed_echo_var = tk.BooleanVar(value=bool(getattr(self.player, "speed_reverb", False)))
        # пресеты двигают слайдеры — не считать это ручным вводом
        self._speed_preset_guard = False

        def _apply_params():
            try:
                self.player.speed_rate = max(0.75, min(1.5, float(self.speed_rate_var.get())))
                self.player.pitch_semitones = max(-6.0, min(6.0, float(self.speed_pitch_var.get())))
                self.player.speed_reverb = bool(self.speed_echo_var.get())
            except Exception:
                return
            self._update_speed_badge()
            self._apply_sound_btn()
            self._save_speed_config()
            if hasattr(self, "_speed_restart_id"):
                try:
                    self.root.after_cancel(self._speed_restart_id)
                except Exception:
                    pass
            self._speed_restart_id = self.root.after(500, self._speed_apply_now)

        def _on_param(_v=None):
            if self._speed_preset_guard:
                return
            _apply_params()

        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("speed_tempo"), bg=COLORS["bg"], fg=COLORS["fg"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "speed_tempo"))
        self._reg(tk.Scale(row, from_=0.75, to=1.5, resolution=0.05, orient=tk.HORIZONTAL,
                  variable=self.speed_rate_var, bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                  highlightthickness=0, troughcolor=COLORS["bg_tertiary"],
                  activebackground=COLORS["accent"], showvalue=True, length=160,
                  sliderlength=12, width=12, bd=0, command=_on_param),
                  bg="bg", fg="fg_secondary", troughcolor="bg_tertiary",
                  activebackground="accent").pack(side=tk.LEFT, padx=(4, 0))

        row = _eqrow()
        _l = self._reg(tk.Label(row, text=self.t("speed_pitch"), bg=COLORS["bg"], fg=COLORS["fg"],
                  font=ui_font(9), width=10, anchor="w"), bg="bg", fg="fg")
        _l.pack(side=tk.LEFT)
        self._sound_i18n.append((_l, "speed_pitch"))
        self._reg(tk.Scale(row, from_=-6, to=6, resolution=1, orient=tk.HORIZONTAL,
                  variable=self.speed_pitch_var, bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                  highlightthickness=0, troughcolor=COLORS["bg_tertiary"],
                  activebackground=COLORS["accent"], showvalue=True, length=160,
                  sliderlength=12, width=12, bd=0, command=_on_param),
                  bg="bg", fg="fg_secondary", troughcolor="bg_tertiary",
                  activebackground="accent").pack(side=tk.LEFT, padx=(4, 0))

        echo_cb = self._reg(tk.Checkbutton(panel, text=self.t("speed_echo"), variable=self.speed_echo_var,
                          command=_on_param, bg=COLORS["bg"], fg=COLORS["fg"],
                          activebackground=COLORS["bg"], selectcolor=COLORS["bg_tertiary"],
                          highlightthickness=0, bd=0, font=ui_font(9)),
                  bg="bg", fg="fg", activebackground="bg", selectcolor="bg_tertiary")
        echo_cb.pack(fill="x", padx=18, pady=(4, 0))
        self._sound_i18n.append((echo_cb, "speed_echo"))

        presets = self._reg(tk.Frame(panel, bg=COLORS["bg"]), bg="bg")
        presets.pack(fill="x", padx=18, pady=(8, 0))

        def _preset(rate, pitch, echo):
            def handler():
                self._speed_preset_guard = True
                try:
                    self.speed_rate_var.set(rate)
                    self.speed_pitch_var.set(pitch)
                    self.speed_echo_var.set(echo)
                finally:
                    self._speed_preset_guard = False
                _apply_params()
            return handler

        for key_i18n, args in (("speed_preset_nc", (1.25, 2.0, False)),
                            ("speed_preset_slowed", (0.85, -1.0, True)),
                            ("speed_preset_off", (1.0, 0.0, False))):
            _b = self._reg(tk.Button(presets, text=self.t(key_i18n), command=_preset(*args),
                       bg=COLORS["bg_tertiary"], fg=COLORS["fg"], activebackground=COLORS["hover"],
                       activeforeground=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                       font=ui_font(9), padx=10, pady=4),
                bg="bg_tertiary", fg="fg", activebackground="hover",
                activeforeground="fg")
            _b.pack(side=tk.LEFT, padx=(0, 6))
            self._sound_i18n.append((_b, key_i18n))

        self._reg(tk.Button(panel, text="OK",
                   command=win.withdraw,
                   bg=COLORS["accent"], fg="#FFFFFF",
                   activebackground=COLORS["hover"], relief=tk.FLAT, cursor="hand2",
                   font=ui_font(9, "bold"), padx=14, pady=4),
            bg="accent", fg="fg", activebackground="hover").pack(pady=(12, 12))

        self._apply_sound_btn()

    def _open_sound_dialog(self):
        """Отдельное окно «Эквалайзер и скорость» (кнопка с иконкой ползунков).
        Окно постоянное: показ/скрытие — deiconify/withdraw, виджеты не
        пересоздаются ни при каком сценарии, параметры живут между открытиями."""
        win = self._sound_win
        try:
            win.title(self.t("sound_title"))  # язык мог смениться с прошлого показа
            win.deiconify()
            win.lift()
            win.focus_set()
        except tk.TclError:
            return
        self._apply_sound_btn()

    def _open_speed_dialog(self):
        """Совместимость: окно «Скорость и тон» теперь часть окна «Звук»."""
        return self._open_sound_dialog()

    def _apply_sound_btn(self):
        """Хук темы/состояния: кнопка «Звук» подсвечена акцентом (иконка
        перекрашивается), когда EQ или скорость/тон активны."""
        try:
            active = self.player.speed_enabled() or bool(getattr(self.player, "eq_enabled", False))
            self._set_vec_color(self.sound_btn, "accent" if active else "fg")
        except Exception:
            pass

    def _apply_speed_btn(self):
        """Совместимость: старое имя хука подсветки скорости."""
        self._apply_sound_btn()

    # ============================================================
    # ГЛАВЫ ТРЕКА (v1.4.0) — кликабельные метки на прогресс-баре
    # ============================================================
    def _on_chapter_click(self, hit):
        """Клик по засечке главы: перемотка на её начало."""
        try:
            sec, title = hit
        except Exception:
            return
        dur = self.player.duration
        if dur <= 0:
            return
        self.player.seek(float(sec))
        self.progress_bar.set_value(float(sec) / dur)
        self.progress_label.configure(text=self._fmt_time(sec) + " / " + self._fmt_time(dur))
        self._ui_set_status(f"⤷ {title}" if title else f"➤ {self._fmt_time(sec)}")
        self.root.after(1200, self._restore_status)

    def _progress_hover(self, event):
        """Наведение на прогресс-бар: подсказка «время — глава» у засечки."""
        hit = self.progress_bar.marker_at_x(event.x, tol=6)
        if hit is None:
            self._tooltip_hide()
            return
        sec, title = hit
        text = f"{self._fmt_time(sec)} — {title}" if title else self._fmt_time(sec)
        self._show_tooltip_at(text, event.x_root, event.y_root - 8)

    @staticmethod
    def _track_chapters_key(track):
        try:
            return (track.get("source"), str(track.get("id")))
        except Exception:
            return None

    def _reset_chapters_ui(self):
        self._chapter_label_text = ""
        try:
            self.chapter_label.configure(text="")
            self.progress_bar.set_markers([], 0)
        except Exception:
            pass

    def _apply_current_chapters(self):
        """Наложить главы текущего трека на прогресс-бар (GUI-поток)."""
        track = self._current_playing_track()
        if not track or self.player.duration <= 0:
            return
        chs = self._chapters.get(self._track_chapters_key(track))
        if chs:
            self.progress_bar.set_markers(chs, self.player.duration)

    def _store_chapters(self, track, api_chapters, description, duration):
        """normalize_chapters + кэш на сессию. Возвращает список глав ([] — нет)."""
        chs = normalize_chapters(api_chapters, description, duration)
        key = self._track_chapters_key(track)
        if key:
            if chs:
                self._chapters[key] = chs
            else:
                self._chapters.pop(key, None)
        return chs

    def _chapters_on_track_start(self, track, api_chapters=None, description=None):
        """Смена трека: сброс меток; YouTube — главы из выгрузки (без нового
        запроса), из сессии-кэша или лёгким fetch_chapters.
        Вызывается из worker-потока _play_track_worker — Tk трогаем только
        через _ui (очередь GUI-потока)."""
        self._chapters_seq += 1
        seq = self._chapters_seq
        self._ui(self._reset_chapters_ui)
        if not track or track.get("source") != "youtube":
            return
        key = self._track_chapters_key(track)
        # v1.4.0: главы пришли из той же выгрузки (chapters_box) — кладём
        # сразу, сети не нужно
        if api_chapters:
            chs = self._store_chapters(track, api_chapters, description, 0)
            if chs:
                self._ui(self._apply_current_chapters)
            return
        if key and self._chapters.get(key):
            self._ui(self._apply_current_chapters)
            return
        url = track.get("url") or ""
        if not url:
            return

        def worker():
            res = None
            try:
                res = self.yt_api.fetch_chapters(url)
            except Exception as e:
                log_error("Chapters fetch", e)
            chs = []
            if res:
                chs = self._store_chapters(track, res.get("chapters"),
                                           res.get("description"), 0) or []
            if chs and seq == self._chapters_seq:
                self._ui(self._apply_current_chapters)
                self._ui_set_status(self.t("chapters_fetched", len(chs)))
                self.root.after(1500, self._restore_status)

        threading.Thread(target=worker, daemon=True).start()

    def _update_chapter_label(self, pos):
        """Подпись текущей главы справа от прогресс-бара."""
        track = self._current_playing_track()
        chs = self._chapters.get(self._track_chapters_key(track)) if track else None
        text = ""
        if chs:
            cur = None
            for ch in chs:
                if ch.get("start", 0) <= pos:
                    cur = ch
                else:
                    break
            if cur and cur.get("title"):
                text = cur["title"][:34]
        if text != self._chapter_label_text:
            self._chapter_label_text = text
            try:
                self.chapter_label.configure(text=text)
            except tk.TclError:
                pass

    # ============================================================
    # «РАДИО ПО ТРЕКУ» (v1.4.0) — очередь из похожих треков
    # ============================================================
    @staticmethod
    def dedup_related(seed, rels, failed_keys=()):
        """Фильтр радио: без сида, без дублей по ключу, без битых и локальных.
        Лежит на LRed, чтобы тесты звали честную реализацию без приложения."""
        try:
            seed_key = (seed.get("source"), str(seed.get("id")))
        except Exception:
            seed_key = None
        seen = {seed_key}
        out = []
        for t in rels or []:
            if not isinstance(t, dict):
                continue
            src, tid = t.get("source"), t.get("id")
            if not src or tid is None or src in ("local", "stream"):
                continue
            k = (src, str(tid))
            if k in seen or k in set(failed_keys or ()):
                continue
            seen.add(k)
            out.append(t)
        return out

    def _radio_from_ctx(self):
        track = self._ctx_last_track or self._current_playing_track()
        if track:
            self._start_radio(track)

    def _start_radio(self, seed):
        """Собрать очередь радио вокруг трека. Если он прямо сейчас играет —
        играющий трек продолжает звучать, очередь заполняется похожими."""
        if not seed:
            return
        keep_playing = (self._track_key(self._current_playing_track() or {}) == self._track_key(seed)
                        and (self.player.is_playing or self.player.is_paused))
        self._ui_set_status(self.t("radio_searching"))
        threading.Thread(target=self._radio_worker, args=(dict(seed), keep_playing), daemon=True).start()

    def _radio_worker(self, seed, keep_playing):
        rels = []
        try:
            src = seed.get("source")
            if src == "soundcloud" and seed.get("id") and self.sc_api.client_id:
                rels = self.sc_api.get_related(seed["id"], limit=RADIO_SIZE) or []
            elif src == "audius" and seed.get("id"):
                rels = self.au_api.get_related(seed["id"], limit=RADIO_SIZE) or []
            elif src == "youtube" and seed.get("id"):
                rels = self.yt_api.get_radio(seed["id"], limit=RADIO_SIZE) or []
        except Exception as e:
            log_error("Radio native", e)
        # Мало живых related — добираем поиском по артисту (как fallback-цепочка)
        if len(rels) < RADIO_MIN_FILL:
            artist = (seed.get("artist") or "").strip()
            q = f"{artist} {seed.get('title', '')}".strip()
            getters = []
            if self.sc_api.client_id and artist:
                getters.append(lambda: self.sc_api.search(artist, limit=10))
            getters.append(lambda: self.au_api.search(q, limit=10))
            getters.append(lambda: self.hh_api.search(q, limit=10))
            for g in getters:
                try:
                    rels.extend(g() or [])
                except Exception as e:
                    log_error("Radio fill", e)
                if len(rels) >= RADIO_SIZE:
                    break
        uniq = self.dedup_related(seed, rels, self._failed_keys)[:RADIO_SIZE]

        def apply():
            if not uniq:
                self._ui_set_status(self.t("radio_empty"))
                self.root.after(1800, self._restore_status)
                return
            self.current_results = [seed] + uniq
            self.playlist_context = "search"
            self._failed_keys.clear()
            # 🔀 новый список = новый проход перемешивания
            self._shuffle_list = None
            self._shuffle_played = set()
            if keep_playing:
                self.current_track_idx = 0
                self._highlight_playing()
            else:
                self.play_track(0)
            self._refresh_queue_panel()
            self._ui_set_status(self.t("radio_filled", len(uniq)))
            self.root.after(2500, self._restore_status)

        self._ui(apply)

    # ============================================================
    # УМНАЯ ПРЕДЗАГРУЗКА СЛЕДУЮЩЕГО ТРЕКА (v1.4.0)
    # За N секунд до конца текущего трека следующий качается в кэш в фоне:
    # пауз между треками на медленном интернете больше нет.
    # ============================================================
    def _prefetch_resolve_url(self, track):
        """URL фоновой скачки (зеркало веток _play_track_worker). None — не умеем."""
        try:
            source = track.get("source")
            if source == "deezer":
                return self.dz_api.get_stream_url(track["id"])
            if source == "itunes":
                return self.it_api.get_stream_url(track["id"])
            if source == "hearthis":
                return track.get("stream_url") or self.hh_api.get_stream_url(track["id"])
            if source == "audius":
                return self.au_api.get_stream_url(track["id"])
            if source == "soundcloud":
                return self.sc_api.get_stream_url(track["id"])
            if source == "ccmixter":
                return track.get("url") or self.ccm_api.get_stream_url(track["id"])
            if source == "bandcamp":
                res = self.bc_api.get_stream_url(track.get("url", ""))
                return res[0] if isinstance(res, tuple) else res
        except Exception as e:
            log_error("Prefetch resolve", e)
        return None

    def _yt_cached_path(self, track):
        """Закэшированный YouTube-файл (любой поддержанный ext) | None."""
        # v1.4.11 (аудит): id санитайзится — путь не выходит за пределы кэша
        base = os.path.join(self.player.cache_dir,
                            f"youtube_{safe_id(track.get('id'), 'no_id')}")
        for ext in ("mp3", "webm", "m4a", "ogg", "opus"):
            cand = f"{base}.{ext}"
            try:
                if os.path.exists(cand) and os.path.getsize(cand) >= 100 * 1024:
                    return cand
            except OSError:
                continue
        return None

    def _pf_download_track(self, track, cancel_check=None, allow_auto_source=True):
        """Скачать трек в кэш БЕЗ воспроизведения (предзагрузка / экспорт).
        Возвращает путь файла | None. v1.4.5: при неудаче своего источника
        и включённой опции «Авто-источник» качает ту же песню с другого."""
        res = self._pf_download_track_direct(track, cancel_check)
        if res:
            return res
        # Свой источник не дал файл — та же песня с другого. Один уровень
        # подмены: у альтернативы allow_auto_source=False, иначе битый
        # кандидат бесконечно перекачивал бы сам себя.
        if not allow_auto_source or not self.auto_source:
            return None
        if cancel_check is not None and cancel_check():
            return None  # текущий запуск устарел — не тратим сеть
        if not self._song_key(track):
            return None
        alt = self._find_on_other_sources(track, exclude={track.get("source")})
        if alt and self._track_key(alt) != self._track_key(track):
            log_info(f"[AUTO-SOURCE][export] {track.get('source')} -> {alt.get('source')}")
            return self._pf_download_track(alt, cancel_check=cancel_check,
                                           allow_auto_source=False)
        return None

    def _pf_download_track_direct(self, track, cancel_check=None):
        """Прямая скачка с СВОЕГО источника (без подмен). Путь | None."""
        try:
            source = track.get("source")
            if source in ("local", "stream", None):
                return None
            if source == "youtube":
                cached = self._yt_cached_path(track)
                if cached:
                    return cached
                url = track.get("url") or f"https://www.youtube.com/watch?v={track.get('id')}"
                base = os.path.join(
                    self.player.cache_dir,
                    f"youtube_{safe_id(track.get('id'), 'no_id')}")
                res = self.yt_api.download_track(url, base, cancel_check=cancel_check,
                                                 allow_explicit=self.yt18_enabled,
                                                 cookies=self.yt_cookies)
                if isinstance(res, str) and res not in (CANCELLED, "AGE_RESTRICTED", "AGE_FAILED") \
                        and os.path.exists(res):
                    return res
                return None
            url = self._prefetch_resolve_url(track)
            if not url:
                return None
            res = self.player.prefetch_url(url, track, cancel_check=cancel_check)
            if isinstance(res, str) and res != CANCELLED and os.path.exists(res):
                return res
            return None
        except Exception as e:
            log_error("PF download", e)
            return None

    # ============================================================
    # ЧИСТЫЙ ЭКСПОРТ (v1.4.0): «Сохранить на диск» с обложкой и тегами
    # ============================================================
    def _is_current(self, track):
        return self._track_key(track) == self._track_key(self._current_playing_track() or {})

    def _resolve_cover_path(self, track):
        """Путь к обложке трека в кэше обложек (скачиваем при отсутствии).
        None — обложки нет (экспорт пройдёт без неё)."""
        url = track.get("artwork_url") or ""
        if not url and self._is_current(track):
            url = (getattr(self, "_last_meta", {}) or {}).get("album_image") or ""
        if not url:
            return None
        try:
            p = get_cache_path(url, "covers")
            if os.path.exists(p):
                return str(p)
            downloaders = {"soundcloud": self.sc_api, "bandcamp": self.bc_api,
                           "deezer": self.dz_api, "itunes": self.it_api,
                           "audius": self.au_api, "hearthis": self.hh_api,
                           "ccmixter": self.ccm_api}
            api = downloaders.get(track.get("source"))
            if api is not None:
                cp = api.download_cover(url)
                if cp and os.path.exists(cp):
                    return cp
            if download_image_urllib(url, str(p)):
                return str(p)
        except Exception as e:
            log_error("Export cover", e)
        return None

    def _export_from_ctx(self):
        track = self._ctx_last_track
        if track:
            self._export_track_dialog(track)

    def _export_track_dialog(self, track):
        """ПКМ -> «Сохранить на диск…»: путь спрашиваем сразу (GUI-поток),
        скачивание/экспорт — в worker-потоке."""
        if not isinstance(track, dict):
            return
        from exporter import safe_name
        artist = safe_name(track.get("artist", "") or "Artist")
        title = safe_name(track.get("title", "") or "Title")
        default = f"{self.t('export_default_name', artist, title)}.mp3"
        path = filedialog.asksaveasfilename(
            parent=self.root, title=self.t("export_save"),
            initialfile=default, defaultextension=".mp3",
            filetypes=[(self.t("export_mp3"), "*.mp3"),
                       (self.t("export_ogg"), "*.ogg"),
                       ("All files", "*.*")])
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".mp3", ".ogg"):
            path += ".mp3"
        self._ui_set_status(self.t("export_preparing"))
        threading.Thread(target=self._export_worker, args=(dict(track), path), daemon=True).start()

    def _export_worker(self, track, dest_path):
        try:
            # Трек не в кэше? Честно качаем сначала (тот же пайплайн предзагрузки)
            self._ui_set_status(self.t("export_downloading"))
            src = self._pf_download_track(track)
            if not src and track.get("source") == "local":
                src = track.get("url") or ""
            if not src or not os.path.exists(src):
                self._ui_set_status(self.t("export_fail", "файл недоступен"))
                self.root.after(2500, self._restore_status)
                return
            from exporter import export_track
            cover = self._resolve_cover_path(track)
            meta = {
                "artist": track.get("artist", ""),
                "title": track.get("title", ""),
                "album": track.get("album", ""),
                "year": track.get("year", ""),
                "genre": track.get("genre", ""),
            }
            if self._is_current(track) and getattr(self, "_last_meta", None):
                # у играющего трека метаданные богаче (альбом/год из мета-источника)
                meta["album"] = meta.get("album") or (self._last_meta.get("album") or "")
                meta["year"] = meta.get("year") or (self._last_meta.get("year") or "")
                meta["genre"] = meta.get("genre") or \
                    (", ".join(self._last_meta.get("tags") or [])[:40])
            out = export_track(src, dest_path, meta, cover)
            if out:
                self._ui_set_status(self.t("export_done", os.path.basename(out)))
            else:
                self._ui_set_status(self.t("export_fail", os.path.basename(dest_path)))
        except Exception as e:
            log_error("Export worker", e)
            self._ui_set_status(self.t("export_fail", str(e)[:60]))
        self.root.after(2500, self._restore_status)

    # ============================================================
    # КОНТЕКСТ: трек под курсором (радио/экспорт из любого списка)
    # ============================================================
    def _ctx_track_for(self, tree, event):
        """Трек под курсором ПКМ для дерева контекстного меню.
        Каждый список — своя маппинг tags[0] -> трек."""
        try:
            row = tree.identify_row(event.y)
            if not row:
                return None
            idx = int((tree.item(row).get("tags") or ["-1"])[0])
        except Exception:
            return None
        if tree is self.tree:
            return self.current_results[idx] if 0 <= idx < len(self.current_results) else None
        if tree is self.fav_tree:
            tracks = self._fav_results if self._fav_results else self.fav_mgr.get_all()
            return tracks[idx] if 0 <= idx < len(tracks) else None
        if tree is self.rec_tree:
            return self._feed_results[idx] if 0 <= idx < len(self._feed_results) else None
        if tree is self.pl_track_tree:
            pl = self._pl_selected_playlist()
            if pl and 0 <= idx < len(pl["entries"]):
                return self._pl_playable_track(pl["entries"][idx])
            return None
        if tree is getattr(self, "queue_tree", None):
            return self.current_results[idx] if 0 <= idx < len(self.current_results) else None
        return None

    def _show_queue_context(self, event):
        if self.layout_key != "nuclear":
            return
        self._ctx_last_track = self._ctx_track_for(self.queue_tree, event)
        if self._ctx_last_track is not None:
            row = self.queue_tree.identify_row(event.y)
            self.queue_tree.selection_set(row)
            self.queue_context.post(event.x_root, event.y_root)

    # ============================================================
    # ДИАГНОСТИКА СЕТИ (v1.3.26): «фичи не работают» -> видимая причина
    # Проверяет доступность каждого источника и текст-сервера прямо на
    # машине пользователя: блокировка провайдера, гео-лимиты, перехват
    # HTTPS (антивирус/прокси) перестают быть невидимыми.
    # ============================================================
    DIAG_PROBES = (
        # (ключ-метка, URL) — любой HTTP-ответ значит «сеть до сервера дошла»
        ("soundcloud", "https://api.soundcloud.com/tracks?limit=1"),
        ("audius", "https://api.audius.co"),
        ("hearthis", "https://hearthis.at/api/v2/categories/?depth=1"),
        ("ccmixter", "https://ccmixter.org/api/query?f=json&sinced=1d&limit=1"),
        ("itunes", "https://itunes.apple.com/search?term=a&limit=1"),
        ("deezer", "https://api.deezer.com/search?q=a&limit=1"),
        ("bandcamp", "https://bandcamp.com"),
        ("youtube", "https://www.youtube.com/generate_204"),
        ("lrclib", "https://lrclib.net/api/search?q=test&limit=1"),
    )

    def _net_diagnostics(self, parent=None):
        """Окно самодиагностики: строка на источник, статус в главном потоке,
        сама сеть — в worker-потоке (UI не блокируем)."""
        win = tk.Toplevel(parent or self.root)
        win.title(self.t("diag_title"))
        win.configure(bg=COLORS["bg"])
        win.transient(parent or self.root)
        win.geometry("560x380")
        win.minsize(500, 340)
        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w

        def _diag_destroyed(e=None):
            if e is not None and e.widget is not win:
                return
            self._dialog_themed = []

        win.bind("<Destroy>", _diag_destroyed)

        dlg(tk.Label(win, text=self.t("diag_title"), bg=COLORS["bg"], fg=COLORS["fg"],
                     font=ui_font(12, "bold"), anchor="w"),
            bg="bg", fg="fg").pack(fill="x", padx=14, pady=(12, 2))
        dlg(tk.Label(win, text=self.t("diag_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                     font=ui_font(8), anchor="w", justify=tk.LEFT),
            bg="bg", fg="fg_secondary").pack(fill="x", padx=14, pady=(0, 6))

        body = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        body.pack(fill="both", expand=True, padx=14)
        rows = {}
        for key, _url in self.DIAG_PROBES:
            name = SOURCE_LABELS.get(key, key)
            lbl_name = tk.Label(body, text=name, bg=COLORS["bg"], fg=COLORS["fg"],
                                font=ui_font(10), anchor="w")
            lbl_name.pack(fill="x", pady=(6, 0))
            lbl_st = tk.Label(body, text=self.t("diag_run"), bg=COLORS["bg"],
                              fg=COLORS["fg_secondary"], font=ui_font(9), anchor="w")
            lbl_st.pack(fill="x")
            rows[key] = lbl_st

        summary = dlg(tk.Label(win, text="", bg=COLORS["bg"], fg=COLORS["accent"],
                               font=ui_font(9), anchor="w"),
                      bg="bg", fg="accent")
        summary.pack(fill="x", padx=14, pady=(8, 10))

        import requests as _rq

        def probe_one(key, url):
            """Любой HTTP-ответ = сеть до сервера дошла; SSL/таймаут/DNS = нет."""
            if key == "soundcloud" and self.sc_api.client_id:
                url += f"&client_id={self.sc_api.client_id}"
            try:
                r = _rq.get(url, timeout=6, headers={
                    "User-Agent": f"LRed/{VERSION}"})
                return True, r.status_code, ""
            except Exception as e:
                reason = str(getattr(e, "reason", e) or e)[:60]
                return False, 0, reason

        def worker():
            results = []
            for key, url in self.DIAG_PROBES:
                ok, code, err = probe_one(key, url)
                results.append((key, ok, code, err))
                def paint(key=key, ok=ok, code=code, err=err):
                    try:
                        if ok:
                            rows[key].configure(
                                text=self.t("diag_ok", code) if code == 200
                                else self.t("diag_alive", code),
                                fg=COLORS["accent"] if code == 200 else COLORS["fg_secondary"])
                        else:
                            rows[key].configure(text=self.t("diag_dead", err),
                                                fg=COLORS["fg"])
                    except tk.TclError:
                        pass
                self._ui(paint)
            alive_n = sum(1 for _, ok, _, _ in results if ok)
            total = len(results)
            sc = self.sc_api.client_id
            def finish():
                try:
                    summary.configure(text=self.t("diag_done", alive_n, total))
                except tk.TclError:
                    pass
                log_info(f"[DIAG] {alive_n}/{total} alive; "
                         + "; ".join(f"{k}={'OK' if ok else 'FAIL:' + err}"
                                     for k, ok, _, err in results)
                         + f"; sc_client_id={'yes' if sc else 'no'}")
            self._ui(finish)

        threading.Thread(target=worker, daemon=True).start()
        return win

    # ============================================================
    # НАСТРОЙКИ (шестерёнка ⚙) — очередь, fallback и иконки
    # ============================================================
    def _open_layout_menu(self):
        """Меню выбора вида интерфейса (v1.3.32): радиопункты Default/Spotify/Nuclear.
        Выбор применяется сразу и пишется в конфиг — без визита в ⚙."""
        m = tk.Menu(self.root, tearoff=0, bg=COLORS["bg_tertiary"],
                    fg=COLORS["fg"], activebackground=COLORS["hover"],
                    activeforeground=COLORS["fg"])
        for key in INTERFACES:
            m.add_radiobutton(label=self.t(INTERFACES[key]["name_key"]),
                              variable=self._layout_var, value=key,
                              command=lambda k=key: self._apply_interface(k, save=True))
        m.tk_popup(self.layout_btn.winfo_rootx(),
                   self.layout_btn.winfo_rooty() + self.layout_btn.winfo_height())
        return "break"

    # ============================================================
    # ВИДЫ ИНТЕРФЕЙСА (v1.3.32): Default / Spotify / Nuclear
    # Один набор живых виджетов (notebook, карточка, пульт, статус),
    # три оболочки перестраивают их в разные раскладки. Пересоздания
    # деревьев нет — поиск/избранное/лента/плейлисты живут как жили.
    # ============================================================
    def _nav_label(self, key):
        """Подпись пункта сайдбара Spotify: «иконка  Название»."""
        for nav_key, icon, txt in _NAV_ITEMS:
            if nav_key == key:
                return f"{FA[icon]}  {self.t(txt)}"
        return key

    def _rail_icon(self, key):
        """Имя векторной иконки кнопки рейки Nuclear (v1.4.3: имя PIL-иконки
        вместо юникод-глифа FA)."""
        for nav_key, icon, _txt in _NAV_ITEMS:
            if nav_key == key:
                return icon
        return ""

    def _build_shell_default(self):
        """Default — интерфейс как был: вкладки сверху, карточка и пульт снизу."""
        sh = self._reg(tk.Frame(self.root, bg=COLORS["bg"]), bg="bg")
        self._shells["default"] = sh

    def _build_shell_spotify(self):
        """Spotify — как веб-плеер: слева сайдбар-навигация, вкладки спрятаны,
        снизу узкий player-бар (карточка трека + пульт), EQ прячется."""
        sh = self._reg(tk.Frame(self.root, bg=COLORS["bg"]), bg="bg")
        self._shells["spotify"] = sh

        side = self._reg(tk.Frame(sh, bg=COLORS["bg"], padx=10, pady=10), bg="bg")
        self.sp_sidebar = side
        self.sp_logo = self._reg(tk.Label(side, text="LRed Music", bg=COLORS["bg"],
                                          fg=COLORS["fg"], font=ui_font(13, "bold"),
                                          anchor="w"), bg="bg", fg="fg")
        self.sp_logo.pack(fill=tk.X, pady=(0, 12))
        self.sp_nav = {}
        for key, _icon, _txt in _NAV_ITEMS:
            btn = tk.Button(side, text=self._nav_label(key), anchor="w",
                            relief=tk.FLAT, bd=0, cursor="hand2",
                            font=ui_font(11), padx=10, pady=6,
                            activebackground=COLORS["hover"], activeforeground=COLORS["fg"],
                            command=lambda k=key: self._nav_to(k))
            btn.pack(fill=tk.X, pady=1)
            self.sp_nav[key] = btn

        content = self._reg(tk.Frame(sh, bg=COLORS["bg"]), bg="bg")
        self.sp_content = content

        bar = self._reg(tk.Frame(sh, bg=COLORS["bg_secondary"], pady=6), bg="bg_secondary")
        self.sp_bar = bar

    def _build_shell_nuclear(self):
        """Nuclear — как плеер Nuclear: слева узкая иконочная рейка, сверху
        баннер «сейчас играет» (карточка + пульт), справа панель Очереди."""
        sh = self._reg(tk.Frame(self.root, bg=COLORS["bg"]), bg="bg")
        self._shells["nuclear"] = sh

        top = self._reg(tk.Frame(sh, bg=COLORS["bg_secondary"], pady=8), bg="bg_secondary")
        self.nu_top = top

        body = self._reg(tk.Frame(sh, bg=COLORS["bg"]), bg="bg")
        self.nu_body = body

        rail = self._reg(tk.Frame(body, bg=COLORS["bg"], padx=4, pady=6), bg="bg")
        self.nu_rail = rail
        self.nu_nav = {}
        # v1.4.3: рейка Nuclear — векторные PIL-иконки вместо юникод-глифов
        # FA (🏠/⌕/♫/♬ — тофу без нужных шрифтов; скриншот Xvfb v1.4.2:
        # пустые боксы). Кнопки регистрируются в _vec_btns — перекраска
        # темы на лету, подсветка активного пункта в _apply_nav_highlight.
        for key, _icon, _txt in _NAV_ITEMS:
            icon = self._rail_icon(key)
            btn = self._make_fa_btn(rail, "", lambda k=key: self._nav_to(k),
                                    icon=icon, isize=20, padx=9, pady=9)
            btn.configure(activebackground=COLORS["hover"])
            btn.pack(fill=tk.X, pady=2)
            self.nu_nav[key] = btn

        content = self._reg(tk.Frame(body, bg=COLORS["bg"]), bg="bg")
        self.nu_content = content

        qpanel = self._reg(tk.Frame(body, bg=COLORS["bg_secondary"], padx=8, pady=6),
                           bg="bg_secondary")
        self.nu_queue = qpanel
        self.queue_head = self._reg(tk.Label(qpanel, text=self.t("queue_title"),
                                             bg=COLORS["bg_secondary"], fg=COLORS["fg"],
                                             font=ui_font(11, "bold"), anchor="w"),
                                    bg="bg_secondary", fg="fg")
        self.queue_head.pack(fill=tk.X, pady=(0, 4))
        self.queue_tree = ttk.Treeview(qpanel, columns=("n", "artist", "title"),
                                       show="headings", style="Custom.Treeview",
                                       selectmode="browse", height=20)
        self.queue_tree.heading("n", text="#", anchor=tk.W)
        self.queue_tree.heading("artist", text=self.t("col_artist"), anchor=tk.W)
        self.queue_tree.heading("title", text=self.t("col_title"), anchor=tk.W)
        self.queue_tree.column("n", width=28, minwidth=28, anchor=tk.W, stretch=False)
        self.queue_tree.column("artist", width=90, minwidth=60, anchor=tk.W)
        self.queue_tree.column("title", width=120, minwidth=80, anchor=tk.W)
        self.queue_tree.tag_configure("even", background=COLORS["zebra"])
        self.queue_tree.tag_configure("odd", background=COLORS["bg_secondary"])
        self.queue_tree.tag_configure("playing", foreground=COLORS["accent"])
        self.queue_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        q_sb = ttk.Scrollbar(qpanel, orient=tk.VERTICAL, command=self.queue_tree.yview,
                             style="Custom.Vertical.TScrollbar")
        self.queue_tree.configure(yscrollcommand=q_sb.set)
        q_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.queue_tree.bind("<Double-1>", self._on_queue_double_click)
        # v1.4.0: ПКМ по Очереди Nuclear — играть/радио/сохранить на диск
        self.queue_tree.bind("<Button-3>", self._show_queue_context)

    def _nb_forget_all(self):
        """Официально снимает все страницы с notebook (pane-менеджер их отпускает) —
        виджеты остаются живыми и могут показываться напрямую в слотах оболочек.
        Обратная операция — _nb_restore()."""
        for tid in list(self.notebook.tabs()):
            try:
                self.notebook.forget(tid)
            except tk.TclError:
                pass

    def _nb_restore(self):
        """Возвращает страницы на notebook (вид Default) и восстанавливает
        выбор активной вкладки."""
        if self.notebook.tabs():
            return  # страницы уже на месте
        for key in self._tab_order:
            self.notebook.add(self._tabs[key], **self._tab_add_kw(key))
        try:
            self.notebook.select(self._tabs.get(self._active_tab_key, self._tabs["search"]))
        except tk.TclError:
            self.notebook.select(0)

    def _show_tab_page(self):
        """Spotify/Nuclear: notebook не упакован — активная страница кладётся
        в контент-слот напрямую (заголовки вкладок скрыты целиком; страницы —
        дети root, поэтому in_-упаковка легальна). В Default notebook сам
        управляет страницами — там вызов no-op."""
        if self.layout_key == "default" or not getattr(self, "_tabs", None):
            return
        slot = self._content_slot()
        if slot is None:
            return
        for w in self._tabs.values():
            w.pack_forget()
        w = self._tabs.get(getattr(self, "_active_tab_key", "search"))
        if w is not None:
            w.pack(in_=slot, fill=tk.BOTH, expand=True)

    def _page_anchor(self):
        """Виджет, перед которым ставится панель лирики в текущем виде:
        notebook в Default, активная страница в Spotify/Nuclear."""
        if self.layout_key != "default":
            return self._tabs.get(getattr(self, "_active_tab_key", "search"), self.notebook)
        return self.notebook

    def _content_slot(self):
        """Контейнер, в котором сейчас живёт notebook (для панели лирики)."""
        return {"default": self._shells.get("default"),
                "spotify": getattr(self, "sp_content", None),
                "nuclear": getattr(self, "nu_content", None)}.get(self.layout_key)

    def _nav_to(self, key):
        """Навигация сайдбара Spotify / рейки Nuclear: смена активной вкладки.
        В не-Default видах notebook скрыт — страница меняется напрямую,
        лента лениво грузится при первом открытии «Главная»."""
        if key not in self._tabs:
            return
        self._active_tab_key = key
        self._show_tab_page()
        if key == "rec" and not self._feed_loaded and not self._feed_refreshing:
            self._refresh_feed(manual=False)  # ленивая загрузка ленты
        self._apply_nav_highlight()

    def _current_nav_key(self):
        if self.notebook.tabs():  # Default: выбор живёт в notebook
            try:
                sel = str(self.notebook.select())
            except Exception:
                sel = None
            for key, w in self._tabs.items():
                if str(w) == sel:
                    return key
            return None
        return getattr(self, "_active_tab_key", None)

    def _apply_nav_highlight(self):
        """Активный пункт сайдбара/рейки: акцент + подложка, остальные — тихие.
        v1.4.3: у векторных кнопок рейки дополнительно перекрашивается
        сама иконка (accent/fg_secondary)."""
        active = self._current_nav_key()
        for nav in (getattr(self, "sp_nav", None), getattr(self, "nu_nav", None)):
            if not nav:
                continue
            for key, btn in nav.items():
                on = (key == active)
                try:
                    btn.configure(bg=COLORS["hover"] if on else COLORS["bg"],
                                  fg=COLORS["accent"] if on else COLORS["fg_secondary"])
                    if getattr(btn, "_vec_name", None):
                        role = "accent" if on else "fg_secondary"
                        btn._fg_role = role
                        img = vector_photo(self.root, btn._vec_name, btn._vec_size, COLORS[role])
                        btn.configure(image=img)
                        btn._vec_img = img
                except tk.TclError:
                    pass

    def _apply_shell_theme(self):
        """Хук перекраски оболочек: сайдбар Spotify, рейка Nuclear, панель Очереди."""
        self._apply_nav_highlight()
        tree = getattr(self, "queue_tree", None)
        if tree is not None:
            tree.tag_configure("playing", foreground=COLORS["accent"])
            tree.tag_configure("even", background=COLORS["zebra"])
            tree.tag_configure("odd", background=COLORS["bg_secondary"])

    def _refresh_queue_panel(self):
        """Очередь Nuclear = текущий список воспроизведения (self.current_results).
        Дешёвая перерисовка; вызывается из _highlight_playing (список/позиция
        изменились) и _apply_interface (переключение вида)."""
        tree = getattr(self, "queue_tree", None)
        if tree is None or self.layout_key != "nuclear":
            return
        tree.delete(*tree.get_children())
        results = self.current_results or []
        for i, tr in enumerate(results, 1):
            playing = (i - 1 == self.current_track_idx and self.player.is_playing)
            tag = "playing" if playing else ("even" if (i - 1) % 2 == 0 else "odd")
            tree.insert("", tk.END,
                        values=(i, tr.get("artist", ""), tr.get("title", "")),
                        tags=(str(i - 1), tag))
        self.queue_head.configure(
            text=f"{self.t('queue_title')} · {len(results)}" if results else self.t("queue_title"))

    def _on_queue_double_click(self, event=None):
        """Двойной клик по Очереди Nuclear играет этот трек (тот же список)."""
        item = self.queue_tree.focus()
        if not item:
            return
        try:
            idx = int(self.queue_tree.item(item, "tags")[0])
        except Exception:
            return
        if 0 <= idx < len(self.current_results or []):
            self.play_track(idx)

    def _ctrl_compact(self, on):
        """Плотный пульт (v1.3.33, вид Nuclear): внутренние padx кнопок
        транспорта ужимаются, чтобы ряд «кнопки + EQ + громкость» влезал
        в баннер по ширине. on=False — штатные отступы Default/Spotify."""
        for b in (self.prev_btn, self.rewind_btn, self.forward_btn, self.next_btn,
                  self.repeat_btn, self.shuffle_btn, self.stop_btn, self.sleep_btn,
                  self.speed_btn):
            # v1.4.2: у кнопок-картинок Tk игнорирует padx — компактность через width
            if getattr(b, "_vec_name", None):
                b.configure(width=b._vec_size + (8 if on else 12))
            else:
                b.configure(padx=4 if on else 8)
        if getattr(self.play_btn, "_vec_name", None):
            self.play_btn.configure(width=self.play_btn._vec_size + (10 if on else 22))
        else:
            self.play_btn.configure(padx=10 if on else 14)

    def _apply_interface(self, key, save=True):
        """Применяет вид интерфейса (v1.3.32): три настоящие раскладки на одних
        виджетах. Каждый вид — своя упаковка notebook/карточки/пульта и набор
        видимости (карточка/био/EQ/вкладки). save=True пишет config.ui.layout
        сразу (кнопка 🖼); в ⚙ применяется save=False — конфиг сохраняет _save.
        Старые значения v1.3.31 мигрируют в default (_INTERFACE_ALIASES)."""
        if key not in INTERFACES:
            return
        self.layout_key = key
        self._layout_var.set(key)
        spec = INTERFACES[key]
        try:
            self.root.geometry(spec["geometry"])
            self.root.minsize(*spec["minsize"])
        except tk.TclError:
            pass
        # --- спрятать всё, что переезжает между оболочками
        for sh in self._shells.values():
            sh.pack_forget()
        for w in (self.notebook, self.meta_panel, self.ctrl, self.status_label):
            w.pack_forget()
        # --- карточка трека: ВСЕГДА forget -> pack в каноническом порядке.
        # pack() на уже упакованном виджете переносит его в КОНЕЦ очереди
        # упаковщика — без forget обложка уезжает вправо от текста, а EQ —
        # мимо громкости. Поэтому: спрятать всё, показать нужное по порядку.
        for w in (self.cover_label, self.info_frame):
            w.pack_forget()
        if spec["card_cover"]:
            self.cover_label.pack(side=tk.LEFT, padx=(0, 12))
        self.info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        for w in (self.meta_album_label, self.meta_genre_label, self.meta_bio_label):
            w.pack_forget()
        if spec["card_details"]:
            self.meta_album_label.pack(fill=tk.X)
            self.meta_genre_label.pack(fill=tk.X)
        if spec["card_bio"]:
            self.meta_bio_label.pack(fill=tk.X)
        # --- эквалайзер (v1.4.2): вынесен в отдельное окно «Звук», в раскладке
        # не участвует — прежняя ветка spec["eq"] показа/сокрытия inline-кластера удалена
        # --- пульт по видам (v1.3.33): вертикальная центровка уже задана
        # распорками внутри пульта; здесь — горизонталь ряда и плотность.
        if key == "spotify":
            # транспортный ряд по центру, как в веб-плеере: распорки с expand
            # до prev_btn и до громкости делят свободную ширину пополам;
            # громкость длиннее, пульт плотнее к краям player-бара
            self._btn_spacer_l.pack(before=self.prev_btn, side=tk.LEFT, expand=True)
            self._btn_spacer_r.pack(before=self._vol_frame, side=tk.LEFT, expand=True)
            self.volume_scale.configure(length=130)
            self.ctrl.configure(pady=4)
        else:
            self._btn_spacer_l.pack_forget()
            self._btn_spacer_r.pack_forget()
            self.volume_scale.configure(length=90)
            self.ctrl.configure(pady=10)
        if key == "nuclear":
            # v1.4.2: EQ в отдельном окне «Звук» — прежняя посадка длин
            # «ряд кнопки+EQ+громкость влезает в баннер» больше не нужна
            self._ctrl_compact(True)
        else:
            self._ctrl_compact(False)
        # --- вкладки: в Default видны, в Spotify/Nuclear навигация из сайдбара.
        # Notebook в этих видах вообще не показывается — активная страница
        # кладётся в слот напрямую (_show_tab_page), заголовков нет вовсе.
        self.notebook.configure(style="Custom.TNotebook" if spec["tabs"] else "NoTabs.TNotebook")
        sh = self._shells[key]
        if key == "default":
            # порядок как в v1.3.30: пульт, статус, карточка — снизу вверх
            self.ctrl.pack(in_=sh, fill=tk.X, side=tk.BOTTOM)
            self.status_label.pack(in_=sh, fill=tk.X, side=tk.BOTTOM)
            self.meta_panel.pack(in_=sh, fill=tk.X, side=tk.BOTTOM, padx=12, pady=(0, 6))
            for page in self._tabs.values():
                page.pack_forget()  # pages возвращает под управление notebook
            self._nb_restore()
            self.notebook.pack(in_=sh, fill=tk.BOTH, expand=True, padx=0, pady=0)
        elif key == "spotify":
            # player-бар: карточка слева, пульт занимает остальное;
            # статус — самая нижняя полоса окна
            self.status_label.pack(in_=sh, fill=tk.X, side=tk.BOTTOM)
            self.sp_bar.pack(side=tk.BOTTOM, fill=tk.X)
            self.meta_panel.pack(in_=self.sp_bar, side=tk.LEFT, fill=tk.Y)
            self.ctrl.pack(in_=self.sp_bar, side=tk.LEFT, fill=tk.BOTH, expand=True)
            self.sp_sidebar.pack(side=tk.LEFT, fill=tk.Y)
            self.sp_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            self._nb_forget_all()  # pane-менеджер отпускает страницы для прямого показа
            self._show_tab_page()
        else:  # nuclear
            # баннер «сейчас играет» сверху, рейка слева, Очередь справа
            self.nu_top.pack(side=tk.TOP, fill=tk.X)
            self.status_label.pack(in_=sh, fill=tk.X, side=tk.BOTTOM)
            self.nu_body.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            self.meta_panel.pack(in_=self.nu_top, side=tk.LEFT, fill=tk.Y)
            self.ctrl.pack(in_=self.nu_top, side=tk.LEFT, fill=tk.BOTH, expand=True)
            self.nu_queue.pack(side=tk.RIGHT, fill=tk.Y)
            self.nu_rail.pack(side=tk.LEFT, fill=tk.Y)
            self.nu_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            self._nb_forget_all()  # pane-менеджер отпускает страницы для прямого показа
            self._show_tab_page()
        sh.pack(fill=tk.BOTH, expand=True)
        # Виджеты, упакованные через in_, остаются ДЕТЬМИ root — а оболочка
        # создана позже них и без этого рисуется ПОВЕРХ (контент не виден).
        # Опускаем шелл в самый низ стека root: контент (notebook/карточка/
        # пульт/статус/лирика) всегда выше и не перекрывается.
        sh.lower()
        # --- панель лирики переезжает вместе с содержимым (если открыта)
        if self._lyrics_open and getattr(self, "lyrics_panel", None) is not None:
            try:
                self.lyrics_panel.pack_forget()
                self.lyrics_panel.pack(in_=self._content_slot(), fill=tk.X,
                                       side=tk.BOTTOM, before=self._page_anchor())
            except tk.TclError:
                pass
        self._apply_nav_highlight()
        self._refresh_queue_panel()
        if save:
            self.config.setdefault("ui", {})["layout"] = key
            save_config(self.config)
            self._ui_set_status(self.t("status_layout", self.t(spec["name_key"])))

    def _import_legacy_data(self):
        """v1.4.11: импорт любимых и плейлистов из старой установки.

        Сценарий: пользователь распаковал новый portable-билд в ДРУГУЮ папку
        (или переустановил плеер) — favorites.json/playlists.json остались в
        старой, и библиотека «пропала». Здесь: выбор папки -> чтение обоих
        файлов (плюс _internal для one-dir-сборок и .bak-копий) -> merge
        с дедупом -> обновление вкладок."""
        from tkinter import filedialog, messagebox
        folder = filedialog.askdirectory(title=self.t("import_pick_dir"),
                                         parent=self.root)
        if not folder:
            return
        # где в установке могут лежать данные: корень, _internal (PyInstaller
        # one-dir), рядом с кодом (запуск из исходников)
        candidates = [folder,
                      os.path.join(folder, "_internal"),
                      os.path.join(folder, "music_player")]

        def read_json(name):
            """Первый существующий валидный JSON между name и name.bak."""
            for d in candidates:
                for fn in (name, name + ".bak"):
                    p = os.path.join(d, fn)
                    if not os.path.isfile(p):
                        continue
                    try:
                        with open(p, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        if isinstance(data, (list, dict)):
                            return data
                    except Exception as e:
                        log_error(f"Импорт: чтение {p}", e)
            return None

        try:
            favs = read_json("favorites.json")
            pls = read_json("playlists.json")
        except Exception as e:
            log_error("Импорт старой версии", e)
            favs = pls = None
        if favs is None and pls is None:
            messagebox.showinfo("LRed", self.t("import_nothing"), parent=self.root)
            return

        fav_added = fav_dupe = pl_created = pl_entries = pl_dupe = 0
        try:
            if isinstance(favs, list):
                fav_added, fav_dupe = self.fav_mgr.merge_tracks(favs)
        except Exception as e:
            log_error("Импорт: избранное", e)
        try:
            if isinstance(pls, list):
                pl_created, pl_entries, pl_dupe = self.pl_mgr.merge_playlists(pls)
        except Exception as e:
            log_error("Импорт: плейлисты", e)

        try:
            self.refresh_favorites()
            if hasattr(self, "refresh_playlists"):
                self.refresh_playlists()
            self._refresh_search_hearts()
        except Exception as e:
            log_error("Импорт: обновление вкладок", e)
        msg = self.t("import_done", fav_added, fav_dupe, pl_created, pl_entries, pl_dupe)
        self._ui_set_status(msg)
        log_info("[IMPORT] " + msg)
        messagebox.showinfo("LRed", msg, parent=self.root)

    def _open_settings(self):

        top = tk.Toplevel(self.root)
        top.title(self.t("settings_title"))
        top.configure(bg=COLORS["bg"])
        top.transient(self.root)
        top.resizable(False, False)
        self._dialog_themed = []
        dlg = lambda w, **spec: self._dialog_themed.append((w, spec)) or w
        _settings_hooks = []  # хуки чипов темы — снимаются при закрытии окна

        def _settings_destroyed(e=None):
            if e is not None and e.widget is not top:
                return
            self._dialog_themed = []
            for h in _settings_hooks:
                if h in self._theme_ui_hooks:
                    self._theme_ui_hooks.remove(h)

        top.bind("<Destroy>", _settings_destroyed)

        # v1.4.11: настройки прокручиваются. Контент вырос (v1.4.11: импорт,
        # alt-бэкенды, жанры...) и окно 1203px выше экрана ноутбуков —
        # низ (чипы тем, кнопки) физически не было видно. Секции — в canvas,
        # «Сохранить/Отмена» — фиксированы под областью прокрутки.
        body = dlg(tk.Frame(top, bg=COLORS["bg"]), bg="bg")
        body.pack(fill="both", expand=True)
        canvas = dlg(tk.Canvas(body, bg=COLORS["bg"], highlightthickness=0), bg="bg")
        vsb = tk.Scrollbar(body, orient=tk.VERTICAL, command=canvas.yview,
                           bg=COLORS["bg"], troughcolor=COLORS["bg_tertiary"],
                           activebackground=COLORS["bg_secondary"])
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side=tk.LEFT, fill="both", expand=True)
        inner = dlg(tk.Frame(canvas, bg=COLORS["bg"]), bg="bg")
        _cwin = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _inner_conf(_e=None):
            # канва запрашивает размер контента (items НЕ влияют на reqsize
            # канвы сами по себе — без этого окно сжималось до дефолтных
            # ~390x270 и секции обрезались); при кэпе высоты окна канва
            # получает меньше — тогда включается прокрутка
            canvas.configure(width=max(1, inner.winfo_reqwidth()),
                             height=max(1, inner.winfo_reqheight()))
            canvas.configure(scrollregion=canvas.bbox("all"))
            # полоса прокрутки видна только когда контент выше области
            if inner.winfo_reqheight() <= canvas.winfo_height():
                vsb.pack_forget()
            else:
                vsb.pack(side=tk.RIGHT, fill=tk.Y)
        inner.bind("<Configure>", _inner_conf)
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(_cwin, width=e.width))
        top.bind("<MouseWheel>", lambda e: canvas.yview_scroll(-1 * int(e.delta / 120), "units"))
        top.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))   # Linux колесо вверх
        top.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))    # Linux колесо вниз

        # весь код ниже пакует секции в прокручиваемую область
        win = inner

        dlg(tk.Label(win, text=self.t("settings_queue"), bg=COLORS["bg"], fg=COLORS["accent"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent").pack(fill="x", padx=16, pady=(14, 4))

        var_loop = tk.BooleanVar(value=self.loop_enabled)
        var_rec = tk.BooleanVar(value=self.recommend_on_end)
        var_fb = tk.BooleanVar(value=self.fallback_enabled)
        var_as = tk.BooleanVar(value=self.auto_source)      # v1.4.5 авто-источник
        var_gapless = tk.BooleanVar(value=self.gapless_enabled)   # v1.4.6 gapless
        var_resume = tk.BooleanVar(value=self.resume_enabled)   # v1.3.29: ⏵ возобновление
        var_qrestore = tk.BooleanVar(value=getattr(self, "queue_restore_enabled", True))   # v1.4.15
        var_posmem = tk.BooleanVar(value=getattr(self, "remember_positions", True))        # v1.4.15
        for var, label in ((var_loop, self.t("set_loop")),
                           (var_rec, self.t("set_rec")),
                           (var_fb, self.t("set_fb")),
                           (var_as, self.t("set_auto_source")),
                           (var_gapless, self.t("set_gapless")),
                           (var_resume, self.t("set_resume")),
                           (var_qrestore, self.t("set_qrestore")),
                           (var_posmem, self.t("set_posmem"))):
            dlg(tk.Checkbutton(win, text=label, variable=var, bg=COLORS["bg"], fg=COLORS["fg"],
                           selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                           activeforeground=COLORS["fg"], highlightthickness=0,
                           font=ui_font(9), anchor="w"),
                           bg="bg", fg="fg", selectcolor="bg_tertiary",
                           activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)

        row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        row.pack(fill="x", padx=16, pady=(4, 6))
        dlg(tk.Label(row, text=self.t("set_fb_limit"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9)), bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(0, 6))
        var_limit = tk.IntVar(value=self.fallback_limit)
        dlg(tk.Spinbox(row, from_=1, to=10, textvariable=var_limit, width=4,
                   bg=COLORS["bg_tertiary"], fg=COLORS["fg"], buttonbackground=COLORS["bg_tertiary"],
                   insertbackground=COLORS["fg"], relief=tk.FLAT,
                   font=ui_font(9)),
                   bg="bg_tertiary", fg="fg", buttonbackground="bg_tertiary", insertbackground="fg").pack(side=tk.LEFT)

        # ===== Импорт из старой версии (v1.4.11) =====
        dlg(tk.Label(win, text=self.t("set_import_header"), bg=COLORS["bg"], fg=COLORS["accent"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent").pack(fill="x", padx=16, pady=(14, 4))
        import_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        import_row.pack(fill="x", padx=16, pady=(0, 2))
        dlg(tk.Button(import_row, text=self.t("set_import_btn"), command=self._import_legacy_data,
                      bg=COLORS["btn_bg"], fg=COLORS["fg"], activebackground=COLORS["btn_hover"],
                      activeforeground=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9), padx=10, pady=4),
            bg="btn_bg", fg="fg", activebackground="btn_hover",
            activeforeground="fg").pack(side=tk.LEFT)
        dlg(tk.Label(win, text=self.t("set_import_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(8), anchor="w", wraplength=420, justify=tk.LEFT),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(0, 4))

        # ===== YouTube и 18+ =====
        dlg(tk.Label(win, text=self.t("set_yt_header"), bg=COLORS["bg"], fg=COLORS["accent_yt"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent_yt").pack(fill="x", padx=16, pady=(10, 4))
        var_yt18 = tk.BooleanVar(value=self.yt18_enabled)
        dlg(tk.Checkbutton(win, text=self.t("set_yt18"), variable=var_yt18, bg=COLORS["bg"], fg=COLORS["fg"],
                       selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                       activeforeground=COLORS["fg"], highlightthickness=0,
                       font=ui_font(9), anchor="w"),
                       bg="bg", fg="fg", selectcolor="bg_tertiary",
                       activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)
        dlg(tk.Label(win, text=self.t("set_yt_cookies"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(4, 1))
        var_cookies = tk.StringVar(value=self.yt_cookies)
        dlg(tk.Entry(win, textvariable=var_cookies, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                 insertbackground=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                 highlightthickness=1, highlightcolor=COLORS["accent_yt"],
                 highlightbackground=COLORS["border"]),
                 bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border"
                 ).pack(fill="x", padx=16, ipady=3)
        # v1.4.10: самоисцеление yt-dlp — по умолчанию включено
        var_yt_autoheal = tk.BooleanVar(value=bool(getattr(self, "yt_auto_update", True)))
        dlg(tk.Checkbutton(win, text=self.t("set_ytdlp_autoheal"), variable=var_yt_autoheal,
                       bg=COLORS["bg"], fg=COLORS["fg"],
                       selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                       activeforeground=COLORS["fg"], highlightthickness=0,
                       font=ui_font(9), anchor="w", wraplength=420,
                       justify=tk.LEFT),
                       bg="bg", fg="fg", selectcolor="bg_tertiary",
                       activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)

        # v1.4.10 (test): альтернативный бэкенд скачивания YouTube.
        # Cobalt/Invidious/Piped — открытые API альтернатив youtube-dl.
        # Порядок в alt_keys совпадает с alt_labels — маппинг по индексу.
        alt_labels = (self.t("set_yt_alt_off"), "Cobalt (test)",
                      "Invidious (test)", "Piped (test)")
        alt_keys = ("", "cobalt", "invidious", "piped")
        var_alt = tk.StringVar(value=alt_labels[alt_keys.index(self.yt_alt_backend)]
                               if self.yt_alt_backend in alt_keys else alt_labels[0])
        dlg(tk.Label(win, text=self.t("set_yt_alt"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(6, 1))
        dlg(ttk.Combobox(win, textvariable=var_alt, values=list(alt_labels),
                     state="readonly", font=ui_font(9),
                     style="Custom.TCombobox")).pack(fill="x", padx=16, pady=(0, 2))
        dlg(tk.Label(win, text=self.t("set_yt_alt_hint"), bg=COLORS["bg"],
                 fg=COLORS["fg_secondary"], font=ui_font(8),
                 anchor="w", wraplength=420, justify=tk.LEFT),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16)
        dlg(tk.Label(win, text=self.t("set_yt_alt_instance"), bg=COLORS["bg"],
                 fg=COLORS["fg_secondary"], font=ui_font(9), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(4, 1))
        var_alt_base = tk.StringVar(value=self.yt_alt_base)
        dlg(tk.Entry(win, textvariable=var_alt_base, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                 insertbackground=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                 highlightthickness=1, highlightcolor=COLORS["accent_yt"],
                 highlightbackground=COLORS["border"]),
                 bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border"
                 ).pack(fill="x", padx=16, ipady=3)
        dlg(tk.Label(win, text=self.t("set_yt_alt_key"), bg=COLORS["bg"],
                 fg=COLORS["fg_secondary"], font=ui_font(9), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(4, 1))
        var_alt_key = tk.StringVar(value=self.yt_alt_key)
        dlg(tk.Entry(win, textvariable=var_alt_key, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                 insertbackground=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                 highlightthickness=1, highlightcolor=COLORS["accent_yt"],
                 highlightbackground=COLORS["border"]),
                 bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border"
                 ).pack(fill="x", padx=16, ipady=3)

        # ===== yt-dlp: версия + обновление одной кнопкой (v1.3.22) =====
        # Устаревший yt-dlp -> YouTube-поиск молча приходит пустым. Версию
        # узнаём в воркере (yt_dlp живёт и умирает в потомке), обновляем
        # pip'ом (исходники) или runtime-бинарником (portable, v1.4.10).
        ytdlp_ver_lbl = dlg(tk.Label(win, text=self.t("set_ytdlp_ver", "..."),
                             bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                             font=ui_font(9), anchor="w"),
                            bg="bg", fg="fg_secondary")
        ytdlp_ver_lbl.pack(fill="x", padx=16, pady=(6, 1))

        from youtube_api import _version_tuple, MIN_YTDLP_VERSION

        def _set_ytdlp_ver_label(ver, js_runtime="", runtime_ver=""):
            try:
                vt = _version_tuple(ver)
                # runtime-бинарник новее встроенного — встроенный «устарел» не помеха
                old = bool(vt) and vt < MIN_YTDLP_VERSION and not _version_tuple(runtime_ver)
                # v1.4.8: рядом с версией виден и JS-рантайм — без него
                # часть YouTube-треков может не качаться (бот-стена)
                extra = self.t("set_js_ok", js_runtime) if js_runtime \
                    else (self.t("set_js_missing") if ver else "")
                if runtime_ver:
                    extra += self.t("set_ytdlp_runtime_ver", runtime_ver)
                ytdlp_ver_lbl.configure(text=self.t("set_ytdlp_ver", ver or "?")
                                        + (self.t("set_ytdlp_old") if old else "")
                                        + extra)
            except tk.TclError:
                pass  # окно настроек закрыли до ответа воркера

        ytdlp_btn = dlg(tk.Button(win, text=self.t("set_ytdlp_update"),
                        bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                        font=ui_font(9), padx=10, pady=3),
                        bg="btn_bg", fg="fg")
        ytdlp_btn.pack(anchor="w", padx=16, pady=(2, 0))

        def _update_ytdlp_done(ok, ver, err="", jsrt="", up_to_date=False):
            try:
                frozen = getattr(sys, "frozen", False)
                ytdlp_btn.configure(state="normal",
                                    text=self.t("set_ytdlp_runtime" if frozen else "set_ytdlp_update"))
                _set_ytdlp_ver_label(ver, jsrt, runtime_ver=ver if frozen else "")
                if ok and ver:
                    self.status_label.configure(text=self.t(
                        "set_ytdlp_current" if up_to_date else "set_ytdlp_done", ver))
                else:
                    self.status_label.configure(text=self.t("set_ytdlp_fail", err or "pip"))
            except Exception:
                pass

        def _update_ytdlp_click():
            ytdlp_btn.configure(state="disabled", text=self.t("set_ytdlp_updating"))
            self.status_label.configure(text=self.t("set_ytdlp_updating"))

            def worker():
                if getattr(sys, "frozen", False):
                    # v1.4.10: portable-сборка больше не заперта на новый релиз
                    # плеера: качаем официальный standalone yt-dlp с релизов
                    # yt-dlp (sha256 из GitHub API), воркер подхватит его сам.
                    try:
                        import ytdlp_runtime as rt
                        rel = rt.latest_release()
                        if not rel or not rel.get("version"):
                            self._ui(lambda: _update_ytdlp_done(False, "", "сеть недоступна"))
                            return
                        cur = rt.installed_version()
                        if rt.version_tuple(cur) >= rt.version_tuple(rel["version"]):
                            self._ui(lambda: _update_ytdlp_done(True, rel["version"], up_to_date=True))
                            return
                        last = {"t": 0.0}

                        def _prog(done, total):
                            now = time.time()
                            if now - last["t"] < 0.5 and done and total and done < total:
                                return
                            last["t"] = now
                            if total:
                                self._ui_set_status(
                                    f"yt-dlp runtime: {done / 1e6:.1f}/{total / 1e6:.1f} MB")
                            else:
                                self._ui_set_status(f"yt-dlp runtime: {done / 1e6:.1f} MB")

                        info = rt.download(progress_cb=_prog)
                        self._ui_set_status(self.t("set_ytdlp_done", info.get("version", "")))
                        ver = ""
                        try:
                            ver = self.yt_api.probe_version()
                        except Exception:
                            ver = info.get("version", "")
                        self._ui(lambda: _update_ytdlp_done(True, ver or info.get("version", "")))
                    except Exception as e:
                        self._ui(lambda e=str(e): _update_ytdlp_done(False, "", e[:80]))
                    return
                err = ""
                try:
                    r = subprocess.run(
                        [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
                        capture_output=True, text=True, timeout=600,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                        if os.name == "nt" else 0,
                    )
                    ok = (r.returncode == 0)
                    err = (r.stderr or "").strip().splitlines()[-1][:60] if r.stderr and r.returncode else ""
                except Exception as e:
                    ok, err = False, str(e)[:60]
                try:
                    ver = self.yt_api.probe_version()
                    jsrt = self.yt_api.probe_js_runtime()
                except Exception:
                    ver, jsrt = "", ""
                self._ui(lambda: _update_ytdlp_done(ok, ver, err, jsrt))

            threading.Thread(target=worker, daemon=True).start()

        ytdlp_btn.configure(command=_update_ytdlp_click)
        if getattr(sys, "frozen", False):
            # v1.4.10: кнопка в portable БОЛЬШЕ не прячется — она качает свежий
            # yt-dlp (runtime-бинарник с GitHub, sha256) прямо из окна настроек
            ytdlp_btn.configure(text=self.t("set_ytdlp_runtime"))

        def _probe_ytdlp_async():
            def _probe():
                try:
                    ver = self.yt_api.probe_version()
                    jsrt = self.yt_api.probe_js_runtime()
                except Exception:
                    ver, jsrt = "", ""
                rtver = ""
                try:
                    import ytdlp_runtime as rt
                    rtver = rt.installed_version()
                except Exception:
                    rtver = ""
                self._ui(lambda: _set_ytdlp_ver_label(ver or "", jsrt or "", rtver or ""))
            threading.Thread(target=_probe, daemon=True).start()

        _probe_ytdlp_async()

        # ===== Last.fm скробблинг (v1.4.6) =====
        dlg(tk.Label(win, text=self.t("lfm_header"), bg=COLORS["bg"], fg=COLORS["accent"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent").pack(fill="x", padx=16, pady=(10, 4))
        var_lfm_en = tk.BooleanVar(value=self._lfm_enabled)
        lfm_status_lbl = dlg(tk.Label(win, text=self._lfm_status_text(),
                             bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                             font=ui_font(9), anchor="w"),
                            bg="bg", fg="fg_secondary")
        lfm_status_lbl.pack(fill="x", padx=16)

        if self._lfm_api_key and self._lfm_api_secret:
            dlg(tk.Checkbutton(win, text=self.t("lfm_enabled"), variable=var_lfm_en,
                           bg=COLORS["bg"], fg=COLORS["fg"],
                           selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                           activeforeground=COLORS["fg"], highlightthickness=0,
                           font=ui_font(9), anchor="w",
                           command=lambda: self._lfm_set_enabled(bool(var_lfm_en.get()))),
                           bg="bg", fg="fg", selectcolor="bg_tertiary",
                           activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)
            lfm_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
            lfm_row.pack(fill="x", padx=16, pady=(2, 0))
            lfm_connect_btn = dlg(tk.Button(lfm_row, text=self.t("lfm_connect"),
                            bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                            font=ui_font(9), padx=10, pady=3),
                            bg="btn_bg", fg="fg")
            lfm_connect_btn.pack(side=tk.LEFT)
            lfm_disconnect_btn = dlg(tk.Button(lfm_row, text=self.t("lfm_disconnect"),
                            bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                            font=ui_font(9), padx=10, pady=3),
                            bg="btn_bg", fg="fg")
            lfm_disconnect_btn.pack(side=tk.LEFT, padx=(8, 0))

            def _lfm_connect_click():
                client = self._lastfm_client(session="")
                if client is None:
                    lfm_status_lbl.configure(text=self.t("lfm_status_nokeys"))
                    return
                def worker():
                    try:
                        token = client.get_token()
                    except Exception as e:
                        self._ui(lambda e=str(e): lfm_status_lbl.configure(
                            text=self.t("lfm_fail", e[:40])))
                        return
                    self._lfm_token = token
                    def opened():
                        lfm_status_lbl.configure(text=self.t("lfm_opening"))
                        lfm_connect_btn.configure(text=self.t("lfm_check"))
                    self._ui(opened)
                    try:
                        webbrowser.open(client.auth_url(token))
                    except Exception as e:
                        log_error("lfm browser", e)
                threading.Thread(target=worker, daemon=True).start()

            def _lfm_check_click():
                token = self._lfm_token
                if not token:
                    return
                def worker():
                    client = self._lastfm_client(session="")
                    try:
                        key, name = client.get_session(token)
                    except Exception as e:
                        self._ui(lambda e=str(e): lfm_status_lbl.configure(
                            text=self.t("lfm_fail", e[:40])))
                        return
                    self._lfm_session = key
                    self._lfm_username = name
                    self._lfm_enabled = True
                    self._lfm_token = None
                    self._lfm_persist()
                    def done():
                        lfm_status_lbl.configure(text=self._lfm_status_text())
                        lfm_connect_btn.configure(text=self.t("lfm_connect"))
                        var_lfm_en.set(True)
                        self._ui_set_status(self.t("lfm_ok", name))
                    self._ui(done)
                threading.Thread(target=worker, daemon=True).start()

            def _lfm_disconnect_click():
                self._lfm_session = ""
                self._lfm_username = ""
                self._lfm_enabled = False
                self._lfm_token = None
                self._lfm_persist()
                lfm_status_lbl.configure(text=self._lfm_status_text())
                lfm_connect_btn.configure(text=self.t("lfm_connect"))
                var_lfm_en.set(False)
                self._ui_set_status(self.t("lfm_off"))

            lfm_connect_btn.configure(command=_lfm_connect_click)
            lfm_disconnect_btn.configure(command=_lfm_disconnect_click)

        # ===== SoundCloud =====
        dlg(tk.Label(win, text=self.t("set_sc_header"), bg=COLORS["bg"], fg=COLORS["accent_bc"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent_bc").pack(fill="x", padx=16, pady=(10, 4))
        dlg(tk.Label(win, text=self.t("set_sc_cid"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(4, 1))
        var_sc_cid = tk.StringVar(value=self.sc_cid_manual)
        dlg(tk.Entry(win, textvariable=var_sc_cid, bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                 insertbackground=COLORS["fg"], font=ui_font(9), relief=tk.FLAT,
                 highlightthickness=1, highlightcolor=COLORS["accent_bc"],
                 highlightbackground=COLORS["border"]),
                 bg="bg_tertiary", fg="fg", insertbackground="fg", highlightbackground="border"
                 ).pack(fill="x", padx=16, ipady=3)
        dlg(tk.Label(win, text=self.t("set_sc_cid_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(8), anchor="w"),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16, pady=(1, 0))

        # ===== Кэш (v1.3.20): лимит реально работает, разбивка, очистка =====
        dlg(tk.Label(win, text=self.t("set_cache_header"), bg=COLORS["bg"], fg=COLORS["accent_hh"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent_hh").pack(fill="x", padx=16, pady=(10, 4))
        cm = get_cache_manager()
        st = cm.stats(force=True)
        cache_info_lbl = dlg(tk.Label(win, text=self.t("set_cache_info", st["audio"], st["covers"], st["lyrics"]),
                                  bg=COLORS["bg"], fg=COLORS["fg_secondary"], font=ui_font(9), anchor="w"),
                             bg="bg", fg="fg_secondary")
        cache_info_lbl.pack(fill="x", padx=16, pady=(0, 2))
        var_cache_limit = tk.IntVar(value=self.cache_limit_mb)
        cache_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        cache_row.pack(fill="x", padx=16, pady=(2, 2))
        dlg(tk.Label(cache_row, text=self.t("set_cache_limit"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9)), bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(0, 6))
        dlg(tk.Spinbox(cache_row, from_=50, to=5000, increment=50, textvariable=var_cache_limit, width=7,
                   bg=COLORS["bg_tertiary"], fg=COLORS["fg"], buttonbackground=COLORS["bg_tertiary"],
                   insertbackground=COLORS["fg"], relief=tk.FLAT, font=ui_font(9)),
                   bg="bg_tertiary", fg="fg", buttonbackground="bg_tertiary", insertbackground="fg").pack(side=tk.LEFT)
        var_keep_audio = tk.BooleanVar(value=self.keep_audio_on_exit)
        dlg(tk.Checkbutton(win, text=self.t("set_cache_keep"), variable=var_keep_audio, bg=COLORS["bg"], fg=COLORS["fg"],
                       selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                       activeforeground=COLORS["fg"], highlightthickness=0,
                       font=ui_font(9), anchor="w"),
                       bg="bg", fg="fg", selectcolor="bg_tertiary",
                       activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)

        def _clear_cache_click():
            if not messagebox.askyesno(self.t("settings_title"), self.t("cache_confirm")):
                return
            freed = cm.clear()
            st2 = cm.stats(force=True)
            cache_info_lbl.configure(text=self.t("set_cache_info", st2["audio"], st2["covers"], st2["lyrics"]))
            self.status_label.configure(text=self.t("cache_cleared", freed))
            log_info(f"[CACHE] Очищено из настроек: {freed} MB")

        dlg(tk.Button(win, text=self.t("set_cache_clear"), command=_clear_cache_click,
                  bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9), padx=10, pady=3),
                  bg="btn_bg", fg="fg").pack(anchor="w", padx=16, pady=(2, 0))

        # v1.3.26: самодиагностика — «фичи не работают» превращается в видимый
        # ответ, какой источник жив, а какой недоступен на этой машине
        dlg(tk.Button(win, text=self.t("diag_btn"), command=lambda: self._net_diagnostics(win),
                  bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9), padx=10, pady=3),
                  bg="btn_bg", fg="fg").pack(anchor="w", padx=16, pady=(2, 0))

        dlg(tk.Label(win, text=self.t("set_ui"), bg=COLORS["bg"], fg=COLORS["accent"],
                 font=ui_font(10, "bold"), anchor="w"),
                 bg="bg", fg="accent").pack(fill="x", padx=16, pady=(10, 4))
        var_icons = tk.BooleanVar(value=self.icon_mode == "emoji")
        dlg(tk.Checkbutton(win, text=self.t("set_icons"), variable=var_icons, bg=COLORS["bg"], fg=COLORS["fg"],
                       selectcolor=COLORS["bg_tertiary"], activebackground=COLORS["bg"],
                       activeforeground=COLORS["fg"], highlightthickness=0,
                       font=ui_font(9), anchor="w"),
                       bg="bg", fg="fg", selectcolor="bg_tertiary",
                       activebackground="bg", activeforeground="fg").pack(fill="x", padx=16, pady=2)

        # v1.3.32: вид интерфейса — радио-ряд (Default/Spotify/Nuclear).
        # Применяется в _save (там же пишется config.ui.layout); отмена возвращает
        # прежний вид. Быстрая смена — кнопка 🖼 в верхней панели.
        layout_row = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        layout_row.pack(fill="x", padx=16, pady=(4, 0))
        dlg(tk.Label(layout_row, text=self.t("set_layout"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9)), bg="bg", fg="fg_secondary").pack(side=tk.LEFT, padx=(0, 8))
        self._layout_var.set(self.layout_key)
        for key in INTERFACES:
            dlg(tk.Radiobutton(layout_row, text=self.t(INTERFACES[key]["name_key"]),
                           variable=self._layout_var, value=key,
                           bg=COLORS["bg"], fg=COLORS["fg"], selectcolor=COLORS["bg_tertiary"],
                           activebackground=COLORS["bg"], activeforeground=COLORS["fg"],
                           highlightthickness=0, font=ui_font(9)),
                           bg="bg", fg="fg", selectcolor="bg_tertiary",
                           activebackground="bg", activeforeground="fg").pack(side=tk.LEFT, padx=(0, 8))

        # v1.4.12: шрифт интерфейса — комбобокс с ЖИВЫМ предпросмотром.
        # apply_ui_font() переконфигурирует общие именованные шрифты (ui_font) —
        # Tk сам перерисовывает все виджеты сразу, без рестарта; «Отмена»
        # возвращает прежний шрифт, «Сохранить» пишет config.ui.font.
        dlg(tk.Label(win, text=self.t("set_font"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(9)), bg="bg", fg="fg_secondary").pack(anchor="w", padx=16, pady=(6, 1))
        # v1.4.14: «Default» (вид до v1.4.12, Сегое UI) / «Авто» (подбор с
        # кириллицей) / все семейства системы. None в конфиге теперь значит
        # «Default», "auto" — «Авто» (как было записано в v1.4.12-13).
        _raw_font = (self.config.get("ui", {}) or {}).get("font")
        _font_before = "default" if not _raw_font else (
            "auto" if _raw_font == "auto" else str(_raw_font))
        _lbl_def, _lbl_auto = self.t("set_font_default"), self.t("set_font_auto")
        _font_labels = [_lbl_def, _lbl_auto] + list_ui_families(self.root)
        _font_keys = ["default", "auto"] + _font_labels[2:]

        def _font_family_from_lbl(lbl):
            # подпись в комбобоксе -> выбор для config ("default"/"auto"/семейство)
            return _font_keys[_font_labels.index(lbl)] if lbl in _font_labels else "default"

        var_font = tk.StringVar(value=(
            _font_labels[_font_keys.index(_font_before)]
            if _font_before in _font_keys else _lbl_def))
        font_cmb = dlg(ttk.Combobox(win, textvariable=var_font, values=_font_labels,
                     state="readonly", font=ui_font(9),
                     style="Custom.TCombobox"))
        font_cmb.pack(fill="x", padx=16, pady=(0, 2))
        dlg(tk.Label(win, text=self.t("set_font_hint"), bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                 font=ui_font(8), anchor="w", wraplength=420, justify=tk.LEFT),
                 bg="bg", fg="fg_secondary").pack(fill="x", padx=16)

        def _font_selected(_e=None):
            choice = _font_family_from_lbl(var_font.get())
            if apply_font_choice(choice, self.root):
                self._ui_set_status(self.t("status_font", var_font.get()))
            else:
                # семейство исчезло из системы, пока открыты настройки: откат в Default
                var_font.set(_lbl_def)
                apply_font_choice("default", self.root)

        font_cmb.bind("<<ComboboxSelected>>", _font_selected)

        # ===== Тема: свотчи-чипы — живой предпросмотр одним кликом без выпадающих списков =====
        # v1.4.11: тем 14 — один ряд уже не влезает в окно, поэтому чипы
        # переносятся по 7 на ряд (новогодний блок — вторым рядом целиком)
        _theme_rows_frame = dlg(tk.Frame(win, bg=COLORS["bg"]), bg="bg")
        _theme_rows_frame.pack(fill="x", padx=16, pady=(4, 0))
        dlg(tk.Label(_theme_rows_frame, text=self.t("set_theme"), bg=COLORS["bg"],
                 fg=COLORS["fg_secondary"], font=ui_font(9)),
                 bg="bg", fg="fg_secondary").pack(anchor="w")
        _theme_before_dialog = self.theme_key
        chips = {}
        _CHIPS_PER_ROW = 7
        for _ri in range(0, len(THEME_ORDER), _CHIPS_PER_ROW):
            theme_row = dlg(tk.Frame(_theme_rows_frame, bg=COLORS["bg"]), bg="bg")
            theme_row.pack(anchor="w", pady=(2, 0))
            for key in THEME_ORDER[_ri:_ri + _CHIPS_PER_ROW]:
                pal = THEMES[key]
                chip = tk.Frame(theme_row, bg=pal["bg"], width=34, height=34, cursor="hand2",
                                highlightthickness=2, highlightbackground=pal["border"],
                                highlightcolor=pal["border"])
                chip.pack(side=tk.LEFT, padx=(0, 5), pady=2)
                chip.pack_propagate(False)
                tk.Frame(chip, bg=pal["accent"], height=8).pack(side=tk.BOTTOM, fill=tk.X)
                chips[key] = chip
                self._add_tooltip(chip, f"theme_{key}")

        def _chip_pal_of(key):
            """Палитра чипа: встроенная тема или собранная «Своя» (заглушка, если пусто)."""
            if key in THEMES:
                return THEMES[key]
            return dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else dict(CUSTOM_PLACEHOLDER)

        # v1.4.13: чип «Своя» в хвосте последнего ряда — вне THEME_ORDER,
        # цикл Ctrl+T из 14 тем не меняется; клик — предпросмотр собранной
        # темы или редактор, если пользователь ещё ничего не собрал
        _cust_row_last = [w for w in _theme_rows_frame.winfo_children()][-1]
        _cpal = _chip_pal_of(CUSTOM_KEY)
        cust_chip = tk.Frame(_cust_row_last, bg=_cpal["bg"], width=34, height=34, cursor="hand2",
                             highlightthickness=2, highlightbackground=_cpal["border"],
                             highlightcolor=_cpal["border"])
        cust_chip.pack(side=tk.LEFT, padx=(0, 5), pady=2)
        cust_chip.pack_propagate(False)
        tk.Frame(cust_chip, bg=_cpal["accent"], height=8).pack(side=tk.BOTTOM, fill=tk.X)
        chips[CUSTOM_KEY] = cust_chip
        self._add_tooltip(cust_chip, "theme_custom")
        self._settings_chips = chips  # доступ для тестов

        def _chip_handler(key):
            def handler(_e):
                if key == CUSTOM_KEY and not CUSTOM_PALETTE:
                    self._open_custom_theme_editor()
                    return "break"
                self._theme_preview(key)
                return "break"
            return handler

        for key, chip in chips.items():
            LRed._bind_tree(chip, "<Button-1>", _chip_handler(key))

        theme_name_lbl = dlg(tk.Label(win, text=self._theme_name(self.theme_key),
                                      bg=COLORS["bg"], fg=COLORS["fg"],
                                      font=ui_font(9, "bold"), anchor="w"),
                             bg="bg", fg="fg")
        theme_name_lbl.pack(anchor="w", padx=16, pady=(2, 0))
        # v1.4.14: заметность — акцентная кнопка вместо тихой серой (настройки
        # перегружены, «Свою тему» было легко не заметить)
        dlg(tk.Button(win, text="✎ " + self.t("cust_open_editor"), command=self._open_custom_theme_editor,
                      bg=COLORS["accent"], fg=COLORS["accent_fg"], relief=tk.FLAT, cursor="hand2",
                      font=ui_font(9, "bold"), padx=10, pady=3, anchor="w"),
            bg="accent", fg="accent_fg").pack(anchor="w", padx=16, pady=(2, 0))

        def _chip_rings():
            for k, ch in chips.items():
                if k == self.theme_key:
                    ring = _chip_pal_of(k)["accent"] if k == CUSTOM_KEY else COLORS["fg"]
                elif k == CUSTOM_KEY:
                    ring = _chip_pal_of(k)["accent"]   # заметность «Своей» (v1.4.14)
                else:
                    ring = _chip_pal_of(k)["border"]
                ch.configure(highlightbackground=ring, highlightcolor=ring)
            theme_name_lbl.configure(text=self._theme_name(self.theme_key))

        self._theme_ui_hooks.append(_chip_rings)
        _settings_hooks.append(_chip_rings)
        _chip_rings()

        # кнопки — вне прокручиваемой области, всегда видны внизу окна
        btns = dlg(tk.Frame(top, bg=COLORS["bg"]), bg="bg")
        btns.pack(fill="x", padx=16, pady=(10, 14))

        def _save():
            self.loop_enabled = bool(var_loop.get())
            self.recommend_on_end = bool(var_rec.get())
            self.fallback_enabled = bool(var_fb.get())
            # v1.4.5: опция «Авто-источник» применяется сразу к следующему треку
            self.auto_source = bool(var_as.get())
            try:
                self.fallback_limit = max(1, min(10, int(var_limit.get())))
            except Exception:
                self.fallback_limit = MAX_FALLBACK_DEPTH
            # v1.4.12: галка «Зацикливать список» меняет режим повтора как
            # кнопка 🔁 — queued-файл SDL тоже нужно пересобрать (иначе по
            # концу трека сыграет старый queued-файл, «песня скипается»)
            mode_before = (self.repeat_one, self.loop_enabled)
            self.config["queue"] = {
                "loop": self.loop_enabled,
                "repeat_one": self.repeat_one,  # 🔁 кнопка повтора — не затирается при сохранении ⚙
                "shuffle": self.shuffle_mode,   # 🔀 кнопка перемешивания — не затирается (v1.3.29)
                "recommend_on_end": self.recommend_on_end,
                "fallback_enabled": self.fallback_enabled,
                "auto_source": self.auto_source,
                "fallback_limit": self.fallback_limit,
            }
            # ⏵ возобновление (v1.3.29): галочка применяется сразу;
            # last (трек+позиция) сохраняется в self.config и переживает ⚙
            self.resume_enabled = bool(var_resume.get())
            self.config.setdefault("playback", {})["resume"] = self.resume_enabled
            # v1.4.15: очередь и память позиций — применяются сразу
            self.queue_restore_enabled = bool(var_qrestore.get())
            self.config.setdefault("playback", {})["restore_queue"] = self.queue_restore_enabled
            self.remember_positions = bool(var_posmem.get())
            self.config.setdefault("playback", {})["remember_positions"] = self.remember_positions
            self.config.setdefault("playback", {})["positions"] = self.positions
            # v1.4.6 gapless: применяется со следующего трека
            self.gapless_enabled = bool(var_gapless.get())
            self.config.setdefault("playback", {})["gapless"] = self.gapless_enabled
            # YouTube 18+ и cookies — применяются сразу к следующему треку
            self.yt18_enabled = bool(var_yt18.get())
            self.yt_cookies = var_cookies.get().strip()
            # v1.4.10 (test): альтернативный бэкенд скачивания применяется
            # сразу к следующему треку (и пишется в config.json)
            try:
                self.yt_alt_backend = alt_keys[alt_labels.index(var_alt.get())] \
                    if var_alt.get() in alt_labels else ""
            except Exception:
                self.yt_alt_backend = ""
            self.yt_alt_base = var_alt_base.get().strip()
            self.yt_alt_key = var_alt_key.get().strip()
            self.config["youtube"] = {
                "allow_explicit": self.yt18_enabled,
                "cookies": self.yt_cookies,
                "auto_update": bool(var_yt_autoheal.get()),
                "alt_backend": self.yt_alt_backend or None,
                "alt_instance": self.yt_alt_base or None,
                "alt_key": self.yt_alt_key or None,
            }
            self.yt_api.alt_backend = self.yt_alt_backend
            self.yt_api.alt_base = self.yt_alt_base
            self.yt_api.alt_key = self.yt_alt_key
            # v1.4.10: галка самоисцеления применяется сразу к следующей поломке
            self.yt_auto_update = bool(var_yt_autoheal.get())
            try:
                import youtube_api as _yta
                _yta.AUTO_HEAL = self.yt_auto_update
            except Exception:
                pass
            self.icon_mode = "emoji" if var_icons.get() else "plain"
            self.config.setdefault("ui", {})["icon_mode"] = self.icon_mode
            # Вид интерфейса (v1.3.32): применяем выбранный и пишем в конфиг
            self._apply_interface(self._layout_var.get(), save=False)
            self.config.setdefault("ui", {})["layout"] = self.layout_key
            # Тема: сохраняем выбранную (предпросмотр уже применён на лету)
            self.config.setdefault("ui", {})["theme"] = self.theme_key
            # Шрифт (v1.4.12/v1.4.14): предпросмотр уже применил выбор живьём —
            # здесь только пишем его в конфиг: «Default» — None (старый вид при
            # старте), «Авто» — "auto", имя — семейство.
            _font_choice = _font_family_from_lbl(var_font.get())
            self.config.setdefault("ui", {})["font"] = (
                None if _font_choice == "default" else _font_choice)
            self.config.setdefault("soundcloud", {})["client_id"] = var_sc_cid.get().strip() or None
            # Кэш (v1.3.20): лимит и персистентность аудио между запусками
            try:
                self.cache_limit_mb = max(50, min(5000, int(var_cache_limit.get())))
            except Exception:
                self.cache_limit_mb = 500
            self.config["cache_limit_mb"] = self.cache_limit_mb
            self.keep_audio_on_exit = bool(var_keep_audio.get())
            self.config["cache"] = {"keep_audio_on_exit": self.keep_audio_on_exit}
            get_cache_manager().set_limit(self.cache_limit_mb)
            get_cache_manager().cleanup(force=True)  # новый лимит применяем сразу
            save_config(self.config)
            # v1.4.12: режим повтора сменился галкой цикла — пересобираем
            # queued-файл SDL (та же логика, что у кнопки 🔁)
            if (self.repeat_one, self.loop_enabled) != mode_before:
                self._rebuild_gapless_queue()
                self._apply_repeat_btn()
            # SoundCloud client_id — перепроверяем в фоне ПОСЛЕ сохранения конфига
            sc_cid = var_sc_cid.get().strip()
            if sc_cid != self.sc_cid_manual:
                self.sc_cid_manual = sc_cid
                threading.Thread(target=self._sc_reinit_worker, args=(sc_cid or None,), daemon=True).start()
            self._apply_icon_mode()
            log_info(f"[SETTINGS] loop={self.loop_enabled} repeat={self.repeat_one} rec={self.recommend_on_end} "
                     f"fb={self.fallback_enabled} as={self.auto_source} limit={self.fallback_limit} shuffle={self.shuffle_mode} "
                     f"resume={self.resume_enabled} icons={self.icon_mode} "
                     f"theme={self.theme_key} font={_font_choice or 'default'} "
                     f"yt18={self.yt18_enabled} cookies={'да' if self.yt_cookies else 'нет'} "
                     f"cache={self.cache_limit_mb}MB keep_audio={self.keep_audio_on_exit}")
            top.destroy()

        def _cancel():
            # Отмена возвращает тему, которая была до открытия окна
            if self.theme_key != _theme_before_dialog:
                self._set_theme(_theme_before_dialog, save=False)
            self._layout_var.set(self.layout_key)  # и режим интерфейса (v1.3.31)
            # и шрифт (v1.4.12/v1.4.14): предпросмотр красил живьём — откатываем
            # ("default"/"auto"/семейство — apply_font_choice понимает все три)
            if _font_family_from_lbl(var_font.get()) != _font_before:
                if not apply_font_choice(_font_before, self.root):
                    apply_font_choice("default", self.root)  # прежнее исчезло из системы — Default
            top.destroy()

        dlg(tk.Button(btns, text=self.t("set_save"), command=_save,
                  bg=COLORS["accent"], fg=COLORS["accent_fg"], relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9, "bold"), padx=14, pady=4),
                  bg="accent", fg="accent_fg").pack(side=tk.RIGHT)
        dlg(tk.Button(btns, text=self.t("set_cancel"), command=_cancel,
                  bg=COLORS["btn_bg"], fg=COLORS["fg"], relief=tk.FLAT, cursor="hand2",
                  font=ui_font(9), padx=14, pady=4),
                  bg="btn_bg", fg="fg").pack(side=tk.RIGHT, padx=(0, 8))

        # Центрируем окно настроек над главным окном; высота кэпится экраном —
        # на ноутбуках низ (чипы тем, кнопки) больше не срезается, настройки
        # прокручиваются (v1.4.11)
        top.update_idletasks()
        try:
            w = top.winfo_reqwidth() + vsb.winfo_reqwidth() + 2
            h = top.winfo_reqheight() + 2
            max_h = int(top.winfo_screenheight() * 0.86)
            if h > max_h:
                top.geometry(f"{w}x{max_h}")
                top.update_idletasks()
                _inner_conf()  # полоса прокрутки теперь нужна
            w2, h2 = top.winfo_width(), top.winfo_height()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - w2) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - h2) // 3)
            top.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _sc_reinit_worker(self, manual):
        """Перечитывает SoundCloud client_id в фоне (настройки)."""
        try:
            self.sc_api.reinit_client_id(manual)
            ok = self.t("status_ok") if self.sc_api.client_id else self.t("status_no")
            self._ui_set_status(f"SC:{ok} | {self.t('ready')}")
        except Exception as e:
            log_error("SC reinit", e)

    def _apply_icon_mode(self):
        """Перерисовывает все иконки после смены набора (emoji <-> plain)."""
        FA.update(build_icons(self.icon_mode))
        emoji_font = self.icon_mode == "emoji"
        self.fa_font = load_font(self.root, size=14, emoji=emoji_font)
        self.fa_font_big = load_font(self.root, size=18, emoji=emoji_font)
        self.fa_font_small = load_font(self.root, size=11, emoji=emoji_font)

        self._refresh_vector_icons()
        # v1.4.3: флаги — векторные кнопки, юникод-глиф больше не назначается
        # v1.3.32: навигация Spotify (иконка+текст); рейка Nuclear — вектор
        for _nav_key, _nav_btn in getattr(self, "sp_nav", {}).items():
            _nav_btn.configure(text=self._nav_label(_nav_key))
        self._apply_nav_highlight()

    def on_close(self):
        self._play_seq += 1
        # ⏵ возобновление (v1.3.29): запоминаем последний трек и секунду,
        # чтобы следующий запуск мог продолжить с того же места.
        # v1.4.15: текущий трек тоже запоминает позицию (память позиций),
        # затем снапшот пишет очередь целиком.
        self._remember_position_save()
        self._save_resume_snapshot()
        self._cancel_sleep()
        # v1.3.20: аудио-кэш по умолчанию ПЕРЕЖИВАЕТ перезапуск (быстрый повтор
        # треков после закрытия) — при выходе только LRU-подрезка по лимиту.
        # Старое поведение (полная очистка) включается чекбоксом в ⚙.
        if self.keep_audio_on_exit:
            self.status_label.configure(text="Trimming cache...")
            self.root.update()
            self.player.trim_cache()
        else:
            self.status_label.configure(text="Cleaning cache before exit...")
            self.root.update()
            self.player.cleanup_all()
        save_config(self.config)
        self.player.cleanup()
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except:
                pass
        if self._update_job:
            self.root.after_cancel(self._update_job)
        log_info(f"[INFO] Exit. Version {VERSION}")
        self.root.destroy()
        os._exit(0)


def _set_low_priority():
    """Пониженный приоритет процесса: игра на low-end ПК всегда важнее музыки.
    Плееру CPU хватает и так (аудио — копеечная нагрузка), а при конкуренции
    за CPU планировщик сначала обслуживает игру, звук за счёт буфера
    микшера не заикается. Best-effort: не критично, если не сработало."""
    try:
        if sys.platform == "win32":
            import ctypes
            BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            ctypes.windll.kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS)
            log_info("[INFO] Приоритет процесса: BELOW_NORMAL (играм важнее)")
        elif hasattr(os, "nice"):
            os.nice(5)
            log_info("[INFO] Приоритет процесса понижен (nice +5)")
    except Exception as e:
        log_error("Приоритет процесса не изменён", e)


def main():
    _set_low_priority()
    # ===== МАСТЕР ПЕРВОГО ЗАПУСКА (v1.3.20) =====
    # Показывается ровно один раз: config.json создаётся load_config() на
    # первом старте, флага setup_done в нём ещё нет -> мастер -> выбор темы,
    # языка и базовых настроек -> setup_done=True. Все последующие запуски
    # (и обновления со старых версий, где пользователь уже всё настроил,
    # пропустив мастер через MP_SETUP=0) работают без мастера.
    # Тестам и kiosk-сценариям: MP_SETUP=0 отключает мастер без правки конфига.
    if os.environ.get("MP_SETUP", "1") != "0":
        try:
            cfg_probe = load_config()
        except Exception:
            cfg_probe = {}
        if not cfg_probe.get("setup_done"):
            try:
                import wizard
                wroot = tk.Tk()
                ok = wizard.run_wizard(
                    wroot, app_version=VERSION,
                    editor_cb=lambda host: LRed._open_custom_theme_editor(host))
                wroot.destroy()
                log_info(f"[INFO] Setup wizard finished={ok}")
            except Exception as e:
                # Мастер не должен уметь ломать запуск плеера: упал — пишем
                # в лог и продолжаем с дефолтами.
                log_error("Setup wizard", e)
                try:
                    cfg = load_config()
                    cfg["setup_done"] = True
                    save_config(cfg)
                except Exception:
                    pass
    root = tk.Tk()
    try:
        LRed(root)
    except Exception as e:
        # Краш при построении интерфейса больше не «молчит»: причина попадает
        # в player.log с полным трейсом, и если окно уже можно показать —
        # пользователь видит сообщение вместо тихо умершего процесса.
        log_error("КРАШ ПРИ ЗАПУСКЕ ИНТЕРФЕЙСА", e)
        try:
            messagebox.showerror(
                "LRed — ошибка запуска",
                f"Не удалось запустить плеер:\n{e}\n\nПодробности в player.log рядом с программой.")
        except Exception:
            pass
        raise
    root.mainloop()


if __name__ == "__main__":
    # v1.3.24: переносимая сборка (PyInstaller) — yt-dlp воркер живёт в том же
    # exe и запускается флагом --yt-worker (youtube_api._spawn_worker в frozen).
    # Протокол тот же, что у yt_worker.py: JSON в stdin, @@RESULT@ в stdout.
    if len(sys.argv) >= 2 and sys.argv[1] == "--yt-worker":
        import json as _json
        try:
            import yt_worker as _ytw
            _raw = sys.stdin.read()
            _params = _json.loads(_raw) if _raw.strip() else {}
            _params["cmd"] = sys.argv[2] if len(sys.argv) > 2 else ""
            _ytw._out(_ytw.run_params(_params))
        except Exception as _we:
            try:
                import yt_worker as _ytw
                _ytw._out({"status": "error", "err": str(_we)[:300]})
            except Exception:
                print("@@RESULT@" + _json.dumps({"status": "error", "err": str(_we)[:300]},
                                                ensure_ascii=True), flush=True)
            sys.exit(1)
        sys.exit(0)
    main()
