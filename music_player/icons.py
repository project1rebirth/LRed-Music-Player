"""
Иконки — два набора:
1) EMOJI — нормальные цветные эмодзи (Segoe UI Emoji на Windows 10+,
   variation selector FE0F, чтобы ▶ ⏸ ⏹ ⏮ ⏭ рендерились иконками).
2) PLAIN — классические Unicode-символы из базового набора (стиль v1.3.5).

Переключаются в настройках (шестерёнка ⚙ в верхней панели).
Без внешних шрифтов и скачиваний.
"""
import tkinter.font as tkfont

# VS16 (\uFE0F) — переключает символ в "эмодзи"-режим, чтобы Windows
# рендерил ▶ ⏸ ⏹ ⏮ ⏭ цветными иконками, а не квадратиками/текстом.
_VS = "\ufe0f"

# Ключи совпадают с FA в main.py
ICONS_EMOJI = {
    "play": "▶" + _VS,           # ▶️
    "pause": "⏸" + _VS,          # ⏸️
    "stop": "⏹" + _VS,           # ⏹️
    "rewind": "⏪",              # ⏪
    "forward": "⏩",             # ⏩
    "prev": "⏮" + _VS,           # ⏮️
    "next": "⏭" + _VS,           # ⏭️
    "search": "🔍",              # лупа (была ⌕ — квадратик в большинстве шрифтов)
    "volume": "🔊",              # динамик
    "fav_play_all": "🎵",        # Play all (была ▶)
    "fav_del": "🗑" + _VS,        # корзина (была ❌)
    "fav_clear": "🧹",           # метла (была ✕)
    "fav_add": "♥",              # в дереве монохром надёжнее
    "fav_remove": "♡",
    "settings": "⚙" + _VS,       # шестерёнка
    "theme": "🎨",               # быстрая смена темы
    "lyrics": "🎤",              # текст песни (Spotify-стиль)
    "rec_refresh": "🔄",         # обновить ленту рекомендаций (v1.3.21)
    "repeat": "🔁",              # повтор текущего трека (v1.3.23)
    "shuffle": "🔀",             # перемешивание очереди (v1.3.29)
    "sleep": "⏱" + _VS,          # таймер сна (v1.3.29)
    "layout": "🖼" + _VS,        # режим интерфейса (v1.3.31)
    "pl_import": "📥",          # импорт плейлиста (v1.3.28)
    "pl_match": "🎯",           # подобрать треки плейлиста (v1.3.28)
    "pl_export": "📤",          # экспорт плейлиста (v1.3.28)
    "speed": "🎚" + _VS,        # скорость/тон Nightcore (v1.4.0)
    "radio": "📡",              # радио по треку (v1.4.0)
    "save_disk": "💾",          # сохранить на диск (v1.4.0)
    "home": "🏠",               # «Главная» — навигация Spotify/Nuclear (v1.3.32)
    "library": "📚",            # «Медиатека» — навигация (v1.3.32)
    "playlist": "🎼",           # «Плейлисты» — навигация (v1.3.32)
    "queue": "📋",              # заголовок панели Очереди (v1.3.32)
    "flag_ru": "🇷🇺",
    "flag_us": "🇺🇸",
}

ICONS_PLAIN = {
    "play": "▶",
    "pause": "⏸",
    "stop": "⏹",
    "rewind": "⏪",
    "forward": "⏩",
    "prev": "⏮",
    "next": "⏭",
    "search": "⌕",
    "volume": "♪",
    "fav_play_all": "♫",
    "fav_del": "✖",
    "fav_clear": "✕",
    "fav_add": "♥",
    "fav_remove": "♡",
    "settings": "⚙",
    "theme": "◐",               # полукруг — классический символ темы
    "lyrics": "≡",               # строки текста песни
    "rec_refresh": "↻",          # обновить ленту (v1.3.21)
    "repeat": "↺",               # повтор текущего трека (v1.3.23)
    "shuffle": "⇄",              # перемешивание (U+21C4 — есть в DejaVu Sans)
    "sleep": "◷",                # таймер сна (U+25F7 — есть в DejaVu Sans;
                                 # U+23F1 stopwatch в DejaVu НЕТ — был бы квадрат)
    "layout": "▤",              # режим интерфейса (U+25A4 — есть в DejaVu Sans)
    "pl_import": "⤓",           # импорт плейлиста (v1.3.28)
    "pl_match": "◎",            # подобрать треки плейлиста (v1.3.28)
    "pl_export": "⤒",           # экспорт плейлиста (v1.3.28)
    "speed": "»",               # скорость/тон (U+00BB есть в DejaVu Sans)
    "radio": "◉",               # радио по треку (U+25C9 есть в DejaVu Sans)
    "save_disk": "⌘",           # сохранить на диск (U+2318 есть в DejaVu Sans)
    # v1.3.32: навигация Spotify/Nuclear — только глифы из DejaVu Sans
    "home": "⌂",                # U+2302 house
    "library": "♫",             # библиотека (музыкальный стек)
    "playlist": "♬",            # U+266C beamed sixteenth notes
    "queue": "≣",               # U+2263 строки очереди
    # Флаги-эмодзи есть даже в старых системах — оставляем в обоих наборах
    "flag_ru": "🇷🇺",
    "flag_us": "🇺🇸",
}

_SETS = {"emoji": ICONS_EMOJI, "plain": ICONS_PLAIN}


def build_icons(mode="emoji"):
    """Возвращает словарь иконок для режима 'emoji' или 'plain'."""
    icons = dict(ICONS_EMOJI)  # база — на случай недостающих ключей
    icons.update(_SETS.get(mode, ICONS_EMOJI))
    return icons


# Текущее действующее семейство (кэш ui_family(); меняется apply_ui_font)
_UI_FAMILY = None
# Кэш автоподбора — не зависит от выбора пользователя
_AUTO_FAMILY = None
# Выбор пользователя из config.ui.font (семейство из настроек)
_USER_FAMILY = None
# Общие именованные шрифты UI: (size, weight, slant) -> tkfont.Font
_FONTS = {}

# v1.4.14: «Default» — вид ДО v1.4.12: захардкоженный Segoe UI, Tk молча
# подставлял фолбэк, если шрифта нет. Режимы выбора шрифта (_FONT_MODE):
#   "default" — как раньше (дефолт для новых/старых конфигов);
#   "auto"    — v1.4.12: честный подбор с кириллицей (Segoe UI -> Noto Sans -> ...);
#   "custom"  — семейство, выбранное пользователем в настройках.
DEFAULT_FAMILY = "Segoe UI"
_FONT_MODE = "default"


def _auto_family(root=None):
    """Автоподбор семейства без учёта выбора пользователя: "Segoe UI" на Windows
    (родной вид), на прочих системах — первый реально доступный шрифт с кириллицей.
    Раньше "Segoe UI" был захардкожен: Tk молча подставлял фолбэк, который на
    некоторых системах не имел кириллицы — текст превращался в квадратики."""
    global _AUTO_FAMILY
    if _AUTO_FAMILY is not None:
        return _AUTO_FAMILY
    try:
        fams = set(tkfont.families(root)) if root is not None else set(tkfont.families())
    except Exception:
        fams = set()
    for cand in ("Segoe UI", "Noto Sans", "DejaVu Sans", "Tahoma",
                 "Noto Sans SC", "Arial", "Helvetica"):
        if cand in fams:
            _AUTO_FAMILY = cand
            break
    else:
        _AUTO_FAMILY = "TkDefaultFont"  # последнее средство — встроенный шрифт Tk
    return _AUTO_FAMILY


def _family_available(family, root=None):
    """Реально ли установлено семейство в системе. Если перечислить шрифты
    не удалось (нет окна) — не блокируем: Tk сам подставит ближайший фолбэк."""
    if not family:
        return False
    try:
        fams = set(tkfont.families(root)) if root is not None else set(tkfont.families())
    except Exception:
        return True
    if not fams:
        return True
    return family in fams


def ui_family(root=None):
    """Семейство шрифта для текста интерфейса.
    Порядок: выбор пользователя (config.ui.font -> set_user_font, только если
    семейство реально установлено) -> режим: "default" — Segoe UI как до
    v1.4.12 (Tk молча подставит фолбэк — вид ровно как раньше), "auto" —
    честный подбор с кириллицей."""
    global _UI_FAMILY
    if _USER_FAMILY and _family_available(_USER_FAMILY, root):
        _UI_FAMILY = _USER_FAMILY
        return _UI_FAMILY
    if _FONT_MODE == "default":
        _UI_FAMILY = DEFAULT_FAMILY
        return _UI_FAMILY
    _UI_FAMILY = _auto_family(root)
    return _UI_FAMILY


def set_user_font(family, root=None):
    """Запоминает выбор пользователя (config.ui.font) ДО построения UI.
    Незнакомое/пустое семейство сбрасывается в авто. -> True, если применено.
    v1.4.14: перекрашивает уже созданные именованные шрифты — при рестарте
    плеера стартовый set_font_mode("default") успевает покрасить их в Segoe UI,
    а сохранённое семейство должно взять верх и на уже построенных шрифтах."""
    global _USER_FAMILY, _UI_FAMILY, _FONT_MODE
    if family and _family_available(family, root):
        _USER_FAMILY = family
        _FONT_MODE = "custom"
        _UI_FAMILY = family
        _retune(root)
        return True
    _USER_FAMILY = None
    return False


def _retune(root=None):
    """Переконфигурирует все общие именованные шрифты на текущее _UI_FAMILY —
    Tk сам перерисовывает все виджеты, ссылающиеся на них (без рестарта)."""
    for f in _FONTS.values():
        try:
            f.configure(family=_UI_FAMILY)
        except Exception:
            pass  # шрифт-заглушка Tk — переживаем, остальные перекрасятся


def set_font_mode(mode, root=None):
    """Живое переключение режима шрифта: "default" (вид до v1.4.12) или "auto"
    (подбор с кириллицей, v1.4.12). Выбор пользователя сбрасывается.
    -> True (default/auto применяются всегда)."""
    global _FONT_MODE, _USER_FAMILY, _UI_FAMILY
    if mode not in ("default", "auto"):
        return False
    _FONT_MODE = mode
    _USER_FAMILY = None
    _UI_FAMILY = ui_family(root)
    _retune(root)
    return True


def apply_font_choice(choice, root=None):
    """Живая смена шрифта по выбору из настроек (v1.4.14).
    choice: None/''/'default' — «Default» (вид до v1.4.12); 'auto' — подбор
    с кириллицей; иначе — имя семейства. -> True, если применено."""
    global _FONT_MODE, _USER_FAMILY, _UI_FAMILY
    if choice is None or str(choice) in ("", "default"):
        return set_font_mode("default", root)
    if str(choice) == "auto":
        return set_font_mode("auto", root)
    family = str(choice)
    if not _family_available(family, root):
        return False
    _FONT_MODE = "custom"
    _USER_FAMILY = family
    _UI_FAMILY = family
    _retune(root)
    return True


def apply_ui_font(family, root=None):
    """Живая смена шрифта интерфейса (v1.4.12). family=""/None — авто-подбор.
    Для вариантов настроек v1.4.14 («Default»/«Авто») используйте
    apply_font_choice(). Все текстовые шрифты UI — общие именованные
    tkfont.Font (реестр _FONTS): один configure(family=...) — и Tk
    перерисовывает ВСЕ виджеты без рестарта (тот же приём, что у живых тем)."""
    return apply_font_choice(family if family else "auto", root)


def ui_font(size, weight="normal", slant="roman"):
    """Общий именованный шрифт UI на (размер, вес, наклон).
    Виджеты с одинаковым ui_font(N) делят ОДИН Font-объект — потому
    apply_ui_font() обновляет их все разом, живьём. Заменяет старые
    кортежи font=(family, N[, weight]), которые запекали семейство в момент
    создания виджета и не позволяли сменить его без пересоздания окна."""
    key = (int(size), weight, slant)
    f = _FONTS.get(key)
    if f is None:
        fam = _UI_FAMILY or ui_family()
        f = tkfont.Font(family=fam, size=int(size), weight=weight, slant=slant)
        _FONTS[key] = f
    return f


def list_ui_families(root=None):
    """Все семейства шрифтов, установленные в системе, по алфавиту
    (без учёта регистра) — для комбобокса выбора шрифта в настройках."""
    try:
        fams = tkfont.families(root) if root is not None else tkfont.families()
    except Exception:
        return []
    uniq = sorted({str(f).strip() for f in fams if str(f).strip()}, key=str.lower)
    return uniq


def load_font(root, size=14, emoji=True):
    """Возвращает tkinter Font. Для эмодзи — Segoe UI Emoji / Noto Color Emoji."""
    candidates = (
        ["Segoe UI Emoji", "Noto Color Emoji", "Segoe UI Symbol", "DejaVu Sans",
         "Noto Sans Symbols", "Arial Unicode MS", "Lucida Sans Unicode"]
        if emoji else
        ["Segoe UI Symbol", "Segoe UI Emoji", "DejaVu Sans",
         "Noto Sans Symbols", "Arial Unicode MS", "Lucida Sans Unicode"]
    )
    for family in candidates:
        try:
            f = tkfont.Font(family=family, size=size)
            actual = f.actual("family")
            if actual and actual.lower() == family.lower():
                return f
        except Exception:
            continue
    return tkfont.Font(family="Arial", size=size)


def get_icon(name, mode="emoji"):
    """Возвращает unicode-символ иконки по имени (совместимость)."""
    return build_icons(mode).get(name, "")


# ============================================================
# ВЕКТОРНЫЕ ИКОНКИ (v1.4.2)
# Рисуются PIL'ом на 24-сетке с суперсэмплингом 4x и сжатием LANCZOS:
# чёткие, одинакового стиля и толщины, монохром — цвет берётся из палитры
# темы на лету. Ничего не зависят от шрифтов системы: «квадратик-тофу»
# (□) на Windows-скриншоте v1.4.1 больше невозможен физически.
# ============================================================
import math as _math

try:
    from PIL import Image as _Img, ImageDraw as _IDraw, ImageTk as _ITk
    _PIL_OK = True
except Exception:  # PIL всегда в requirements, но пусть падение будет мягким
    _PIL_OK = False

_VEC_CACHE = {}
_VEC_S = 96      # холст 96x96 = 24-сетка * 4 (суперсэмплинг)
_VEC_K = 4.0     # масштаб сетки -> холст


def _ln(d, pts, w=2.0, col=None):
    d.line([(x * _VEC_K, y * _VEC_K) for x, y in pts],
           fill=col, width=max(1, round(w * _VEC_K)), joint="curve")


def _dot(d, x, y, r, col):
    d.ellipse([(x - r) * _VEC_K, (y - r) * _VEC_K, (x + r) * _VEC_K, (y + r) * _VEC_K], fill=col)


def _ring(d, x, y, r, w, col):
    d.ellipse([(x - r) * _VEC_K, (y - r) * _VEC_K, (x + r) * _VEC_K, (y + r) * _VEC_K],
              outline=col, width=max(1, round(w * _VEC_K)))


def _arc(d, x, y, r, a0, a1, w, col):
    d.arc([(x - r) * _VEC_K, (y - r) * _VEC_K, (x + r) * _VEC_K, (y + r) * _VEC_K],
          start=a0, end=a1, fill=col, width=max(1, round(w * _VEC_K)))


def _poly(d, pts, col):
    d.polygon([(x * _VEC_K, y * _VEC_K) for x, y in pts], fill=col)


def _rrect(d, x0, y0, x1, y1, r, col):
    d.rounded_rectangle([x0 * _VEC_K, y0 * _VEC_K, x1 * _VEC_K, y1 * _VEC_K],
                        radius=r * _VEC_K, fill=col)


def _rect(d, x0, y0, x1, y1, r, w, col):
    d.rounded_rectangle([x0 * _VEC_K, y0 * _VEC_K, x1 * _VEC_K, y1 * _VEC_K],
                        radius=r * _VEC_K, outline=col, width=max(1, round(w * _VEC_K)))


def _gear(d, col):
    _ring(d, 12, 12, 4.6, 2.0, col)
    _dot(d, 12, 12, 1.5, col)
    for i in range(8):
        a = _math.radians(i * 45)
        x0, y0 = 12 + 6.6 * _math.cos(a), 12 + 6.6 * _math.sin(a)
        x1, y1 = 12 + 9.3 * _math.cos(a), 12 + 9.3 * _math.sin(a)
        _ln(d, [(x0, y0), (x1, y1)], 2.2, col)


def _vec_settings(d, col):
    _gear(d, col)


def _vec_play(d, col):
    _poly(d, [(8.2, 5.2), (19.2, 12), (8.2, 18.8)], col)


def _vec_pause(d, col):
    _rrect(d, 6.4, 5.6, 10.0, 18.4, 1.2, col)
    _rrect(d, 14.0, 5.6, 17.6, 18.4, 1.2, col)


def _vec_stop(d, col):
    _rrect(d, 6.8, 6.8, 17.2, 17.2, 1.6, col)


def _vec_prev(d, col):
    _ln(d, [(7, 6.2), (7, 17.8)], 2.2, col)
    _poly(d, [(18, 6.4), (18, 17.6), (9.4, 12)], col)


def _vec_next(d, col):
    _ln(d, [(17, 6.2), (17, 17.8)], 2.2, col)
    _poly(d, [(6, 6.4), (6, 17.6), (14.6, 12)], col)


def _vec_rewind(d, col):
    _poly(d, [(11.4, 6.2), (11.4, 17.8), (4.2, 12)], col)
    _poly(d, [(20.6, 6.2), (20.6, 17.8), (13.4, 12)], col)


def _vec_forward(d, col):
    _poly(d, [(12.6, 6.2), (12.6, 17.8), (19.8, 12)], col)
    _poly(d, [(3.4, 6.2), (3.4, 17.8), (10.6, 12)], col)


def _vec_search(d, col):
    _ring(d, 10.3, 10.3, 6.1, 2.1, col)
    _ln(d, [(15.1, 15.1), (19.9, 19.9)], 2.6, col)


def _vec_theme(d, col):
    # v1.4.3: контраст-круг (полкруга залито) — универсальный символ
    # «оформления/темы». Прежний «палитра-смайлик» из дуги и трёх точек
    # на 19px читался как часы — пользователь назвал его «не соответствует».
    _ring(d, 12, 12, 8.0, 2.1, col)
    _pieslice(d, 12, 12, 8.0, -90, 90, col)


def _pieslice(d, x, y, r, a0, a1, col):
    d.pieslice([(x - r) * _VEC_K, (y - r) * _VEC_K, (x + r) * _VEC_K, (y + r) * _VEC_K],
               start=a0, end=a1, fill=col)


def _vec_lyrics(d, col):
    _ln(d, [(4.4, 7), (14.6, 7)], 2.0, col)
    _ln(d, [(4.4, 11), (12.6, 11)], 2.0, col)
    _ln(d, [(4.4, 15), (10.4, 15)], 2.0, col)
    _dot(d, 16.7, 16.4, 1.9, col)
    _ln(d, [(18.6, 8.6), (18.6, 16.4)], 1.8, col)
    _ln(d, [(18.6, 8.6), (21.2, 10.1)], 1.8, col)


def _vec_layout(d, col):
    _rect(d, 4.2, 4.2, 10.8, 10.8, 1.4, 1.8, col)
    _rect(d, 13.2, 4.2, 19.8, 10.8, 1.4, 1.8, col)
    _rect(d, 4.2, 13.2, 10.8, 19.8, 1.4, 1.8, col)
    _rect(d, 13.2, 13.2, 19.8, 19.8, 1.4, 1.8, col)


def _vec_rec_refresh(d, col):
    _arc(d, 12, 12, 7.4, -42, 180, 2.2, col)
    _poly(d, [(16.6, 4.4), (20.8, 7.4), (16.4, 9.8)], col)


def _vec_repeat(d, col):
    # v1.4.3: классическая петля повторения (Material «repeat»): верхняя
    # линия со стрелкой вправо, нижняя со стрелкой влево. Прежние две дуги
    # с крошечными стрелками на 19px сливались в нечитаемую «шестёрку»,
    # которую путали со stop/clear.
    _ln(d, [(5.0, 7.8), (18.6, 7.8)], 2.2, col)
    _poly(d, [(15.8, 4.2), (20.6, 7.8), (15.8, 11.4)], col)
    _ln(d, [(19.0, 16.2), (5.4, 16.2)], 2.2, col)
    _poly(d, [(8.2, 12.6), (3.4, 16.2), (8.2, 19.8)], col)


def _vec_repeat_one(d, col):
    # v1.4.11: петля + цифра «1» — повтор ОДНОГО трека (как в Spotify).
    # Верхняя линия укорочена, чтобы внутри петли встала цифра из линий.
    _ln(d, [(5.0, 7.8), (13.6, 7.8)], 2.2, col)
    _poly(d, [(12.8, 4.2), (17.6, 7.8), (12.8, 11.4)], col)
    _ln(d, [(19.0, 16.2), (5.4, 16.2)], 2.2, col)
    _poly(d, [(8.2, 12.6), (3.4, 16.2), (8.2, 19.8)], col)
    _ln(d, [(10.4, 9.2), (12.0, 8.2)], 1.9, col)    # засечка единицы
    _ln(d, [(12.0, 8.2), (12.0, 14.2)], 2.0, col)  # стебель
    _ln(d, [(10.2, 14.2), (13.8, 14.2)], 2.0, col) # основание


def _vec_shuffle(d, col):
    _ln(d, [(4.4, 7.4), (8.6, 7.4)], 2.1, col)
    _ln(d, [(8.6, 7.4), (15.2, 16.6)], 2.1, col)
    _ln(d, [(15.2, 16.6), (19.4, 16.6)], 2.1, col)
    _ln(d, [(4.4, 16.6), (8.6, 16.6)], 2.1, col)
    _ln(d, [(8.6, 16.6), (15.2, 7.4)], 2.1, col)
    _ln(d, [(15.2, 7.4), (19.4, 7.4)], 2.1, col)
    _poly(d, [(18.6, 14.8), (21.6, 16.6), (18.6, 18.4)], col)
    _poly(d, [(18.6, 5.6), (21.6, 7.4), (18.6, 9.2)], col)


def _vec_sleep(d, col):
    # полумесяц: залитый круг + выколотый смещённый
    _dot(d, 12.6, 12, 7.8, col)
    _dot(d, 9.4, 9.2, 6.2, (0, 0, 0, 0))


def _vec_eq(d, col):
    _ln(d, [(6, 4.4), (6, 19.6)], 2.2, col)
    _ln(d, [(12, 4.4), (12, 19.6)], 2.2, col)
    _ln(d, [(18, 4.4), (18, 19.6)], 2.2, col)
    _dot(d, 6, 15.6, 2.6, col)
    _dot(d, 12, 8.0, 2.6, col)
    _dot(d, 18, 12.6, 2.6, col)


def _vec_volume(d, col):
    _poly(d, [(4.4, 9.8), (8.0, 9.8), (12.6, 5.8), (12.6, 18.2), (8.0, 14.2), (4.4, 14.2)], col)
    _arc(d, 13.6, 12, 3.4, -55, 55, 2.0, col)
    _arc(d, 13.6, 12, 6.4, -55, 55, 2.0, col)


def _vec_fav_play_all(d, col):
    _ring(d, 12, 12, 8.6, 2.0, col)
    _poly(d, [(10.0, 8.4), (16.6, 12), (10.0, 15.6)], col)


def _vec_fav_del(d, col):
    _ln(d, [(5.4, 7.0), (18.6, 7.0)], 2.2, col)
    _ln(d, [(10.0, 4.6), (14.0, 4.6)], 1.8, col)
    _rect(d, 8.0, 7.0, 16.0, 19.4, 1.5, 2.0, col)
    _ln(d, [(10.8, 10.0), (10.8, 16.2)], 1.6, col)
    _ln(d, [(13.2, 10.0), (13.2, 16.2)], 1.6, col)


def _vec_fav_clear(d, col):
    _ring(d, 12, 12, 8.4, 2.0, col)
    _ln(d, [(9.0, 9.0), (15.0, 15.0)], 2.2, col)
    _ln(d, [(15.0, 9.0), (9.0, 15.0)], 2.2, col)


def _vec_pl_import(d, col):
    _ln(d, [(5.0, 13.6), (5.0, 19.0), (19.0, 19.0), (19.0, 13.6)], 2.1, col)
    _ln(d, [(12, 4.4), (12, 13.0)], 2.1, col)
    _poly(d, [(8.6, 9.6), (12, 13.4), (15.4, 9.6)], col)


def _vec_pl_export(d, col):
    _ln(d, [(5.0, 13.6), (5.0, 19.0), (19.0, 19.0), (19.0, 13.6)], 2.1, col)
    _ln(d, [(12, 13.2), (12, 4.8)], 2.1, col)
    _poly(d, [(8.6, 8.2), (12, 4.4), (15.4, 8.2)], col)


def _vec_pl_match(d, col):
    # v1.4.3: прицел (кольцо + точка + риски) — читается как «подбор/поиск
    # совпадений» и больше не сливается с fav_clear (кольцо с крестом):
    # в тулбаре Nuclear они стояли рядом как два одинаковых ⊗.
    _ring(d, 12, 12, 6.8, 2.0, col)
    _dot(d, 12, 12, 1.9, col)
    _ln(d, [(12, 2.6), (12, 6.2)], 2.0, col)
    _ln(d, [(12, 17.8), (12, 21.4)], 2.0, col)
    _ln(d, [(2.6, 12), (6.2, 12)], 2.0, col)
    _ln(d, [(17.8, 12), (21.4, 12)], 2.0, col)


def _vec_radio(d, col):
    # v1.4.3: «вещание» — точка-антенна с волнами В ОБЕ стороны (как Wi-Fi
    # на боку). Прежние полудуги над точкой на 14px выглядели вопросительным
    # знаком в заголовке колонки источников.
    _dot(d, 12, 12, 2.3, col)
    _arc(d, 12, 12, 5.4, 150, 210, 2.1, col)
    _arc(d, 12, 12, 5.4, -30, 30, 2.1, col)
    _arc(d, 12, 12, 8.6, 150, 210, 2.1, col)
    _arc(d, 12, 12, 8.6, -30, 30, 2.1, col)


def _vec_save_disk(d, col):
    _rect(d, 4.8, 4.8, 19.2, 19.2, 2.0, 2.0, col)
    _rect(d, 9.0, 4.8, 15.4, 10.4, 1.0, 1.7, col)
    _rect(d, 8.0, 13.2, 16.2, 19.2, 1.0, 1.7, col)


def _vec_download(d, col):
    # v1.4.6: стрелка вниз в лоток — кнопка скачивания трека в шапке поиска
    _ln(d, [(12, 4.6), (12, 14.6)], 2.2, col)
    _ln(d, [(12, 14.6), (8.2, 10.8)], 2.2, col)
    _ln(d, [(12, 14.6), (15.8, 10.8)], 2.2, col)
    _ln(d, [(4.8, 15.2), (4.8, 18.4)], 2.0, col)
    _ln(d, [(19.2, 15.2), (19.2, 18.4)], 2.0, col)
    _ln(d, [(4.8, 19.2), (19.2, 19.2)], 2.0, col)


def _vec_home(d, col):
    _ln(d, [(3.8, 12), (12, 4.6), (20.2, 12)], 2.2, col)
    _ln(d, [(6.4, 10.4), (6.4, 19.0), (17.6, 19.0), (17.6, 10.4)], 2.0, col)


def _vec_library(d, col):
    _rect(d, 4.8, 5.6, 8.0, 18.4, 1.0, 1.8, col)
    _rect(d, 9.2, 5.6, 12.4, 18.4, 1.0, 1.8, col)
    _ln(d, [(15.0, 5.4), (17.4, 18.6)], 1.9, col)
    _ln(d, [(18.4, 5.4), (20.8, 18.6)], 1.9, col)


def _vec_playlist(d, col):
    _ln(d, [(4.4, 7), (13.0, 7)], 2.0, col)
    _ln(d, [(4.4, 11), (13.0, 11)], 2.0, col)
    _ln(d, [(4.4, 15), (10.0, 15)], 2.0, col)
    _dot(d, 16.6, 16.2, 1.9, col)
    _ln(d, [(18.5, 8.8), (18.5, 16.2)], 1.8, col)
    _ln(d, [(18.5, 8.8), (21.0, 10.2)], 1.8, col)


def _vec_queue(d, col):
    _dot(d, 5.6, 7, 1.3, col)
    _dot(d, 5.6, 12, 1.3, col)
    _dot(d, 5.6, 17, 1.3, col)
    _ln(d, [(9.0, 7), (19.0, 7)], 2.0, col)
    _ln(d, [(9.0, 12), (19.0, 12)], 2.0, col)
    _ln(d, [(9.0, 17), (19.0, 17)], 2.0, col)


def _vec_speed(d, col):
    _arc(d, 12, 13.6, 8.0, 180, 360, 2.1, col)
    _ln(d, [(12, 13.6), (16.8, 8.8)], 2.2, col)
    _dot(d, 12, 13.6, 1.8, col)


def _vec_heart(d, col):
    _dot(d, 8.6, 9.6, 3.5, col)
    _dot(d, 15.4, 9.6, 3.5, col)
    _poly(d, [(5.6, 11.4), (18.4, 11.4), (12, 19.4)], col)


def _vec_star(d, col):
    _poly(d, [(12, 4.2), (13.9, 10.1), (19.8, 12), (13.9, 13.9), (12, 19.8),
              (10.1, 13.9), (4.2, 12), (10.1, 10.1)], col)


def _vec_clock(d, col):
    _ring(d, 12, 12, 7.8, 2.0, col)
    _ln(d, [(12, 7.4), (12, 12.2)], 2.0, col)
    _ln(d, [(12, 12.2), (16.0, 14.4)], 2.0, col)


def _vec_grid(d, col):
    """2x2 карточки-обложки (режим «Обложки» в поиске, v1.4.19)."""
    for x0, y0 in ((4.0, 4.0), (13.0, 4.0), (4.0, 13.0), (13.0, 13.0)):
        d.rounded_rectangle([x0 * _VEC_K, y0 * _VEC_K, (x0 + 7.0) * _VEC_K,
                             (y0 + 7.0) * _VEC_K],
                            radius=1.4 * _VEC_K, outline=col,
                            width=max(1, round(1.8 * _VEC_K)))


def _vec_list(d, col):
    """Три строки списка (режим «Список» в поиске, v1.4.19)."""
    for y in (6.2, 12.0, 17.8):
        _dot(d, 5.2, y, 1.3, col)
        _ln(d, [(9.0, y), (19.4, y)], 2.0, col)


# ------------------------------------------------------------------
# v1.4.3: векторные флаги языков — последние юникод-эмодзи в UI.
# На системах без флаг-шрифтов кнопки RU/US были пустыми боксами
# (скриншот под Xvfb: два цветных прямоугольника без содержимого).
# Рисуются в собственных цветах независимо от параметра col.
# ------------------------------------------------------------------
_RU_WHITE = (242, 242, 242, 255)
_RU_BLUE = (45, 90, 190, 255)
_RU_RED = (210, 55, 60, 255)
_US_RED = (190, 60, 60, 255)
_US_BLUE = (50, 75, 165, 255)


def _flag_frame(d, col):
    d.rounded_rectangle([3.4 * _VEC_K, 4.6 * _VEC_K, 20.6 * _VEC_K, 19.4 * _VEC_K],
                        radius=1.6 * _VEC_K, fill=_RU_WHITE)
    d.rounded_rectangle([3.4 * _VEC_K, 4.6 * _VEC_K, 20.6 * _VEC_K, 19.4 * _VEC_K],
                        radius=1.6 * _VEC_K, outline=col, width=max(1, round(1.6 * _VEC_K)))


def _vec_flag_ru(d, col):
    _flag_frame(d, col)
    d.rectangle([3.4 * _VEC_K, 9.5 * _VEC_K, 20.6 * _VEC_K, 13.6 * _VEC_K], fill=_RU_BLUE)
    d.rectangle([3.4 * _VEC_K, 13.6 * _VEC_K, 20.6 * _VEC_K, 19.4 * _VEC_K], fill=_RU_RED)
    # тонкая рамка поверх полос, чтобы флаг не сливался с кнопкой
    d.rounded_rectangle([3.4 * _VEC_K, 4.6 * _VEC_K, 20.6 * _VEC_K, 19.4 * _VEC_K],
                        radius=1.6 * _VEC_K, outline=col, width=max(1, round(1.6 * _VEC_K)))


def _vec_flag_us(d, col):
    _flag_frame(d, col)
    for i in range(4):
        y0 = 4.6 + i * 3.7
        d.rectangle([3.4 * _VEC_K, (y0 + 1.85) * _VEC_K, 20.6 * _VEC_K, (y0 + 3.7) * _VEC_K],
                    fill=_US_RED)
    d.rectangle([3.4 * _VEC_K, 4.6 * _VEC_K, 12.4 * _VEC_K, 12.0 * _VEC_K], fill=_US_BLUE)
    for iy in range(2):
        for ix in range(3):
            _dot(d, 5.4 + ix * 2.6, 6.5 + iy * 2.6, 0.65, _RU_WHITE)
    d.rounded_rectangle([3.4 * _VEC_K, 4.6 * _VEC_K, 20.6 * _VEC_K, 19.4 * _VEC_K],
                        radius=1.6 * _VEC_K, outline=col, width=max(1, round(1.6 * _VEC_K)))


_VEC_DRAW = {
    "settings": _vec_settings, "play": _vec_play, "pause": _vec_pause,
    "stop": _vec_stop, "prev": _vec_prev, "next": _vec_next,
    "rewind": _vec_rewind, "forward": _vec_forward, "search": _vec_search,
    "theme": _vec_theme, "lyrics": _vec_lyrics, "layout": _vec_layout,
    "rec_refresh": _vec_rec_refresh, "repeat": _vec_repeat,
    "repeat_one": _vec_repeat_one,
    "shuffle": _vec_shuffle, "sleep": _vec_sleep, "eq": _vec_eq,
    "volume": _vec_volume, "fav_play_all": _vec_fav_play_all,
    "fav_del": _vec_fav_del, "fav_clear": _vec_fav_clear,
    "pl_import": _vec_pl_import, "pl_export": _vec_pl_export,
    "pl_match": _vec_pl_match, "radio": _vec_radio,
    "save_disk": _vec_save_disk, "home": _vec_home,
    "library": _vec_library, "playlist": _vec_playlist,
    "speed": _vec_speed, "heart": _vec_heart, "star": _vec_star,
    "clock": _vec_clock, "flag_ru": _vec_flag_ru, "flag_us": _vec_flag_us,
    "download": _vec_download, "grid": _vec_grid, "list": _vec_list,
}


_VEC_CACHE_MAX = 400   # v1.4.3: ОЗУ-капа (темы x имена x размеры x цвета)


def vector_photo(root, name, px=16, color="#FFFFFF"):
    """tk.PhotoImage векторной иконки: 24-сетка -> 96px (4x) -> LANCZOS -> px.
    Кэш по (интерпретатор, имя, размер, цвет): смена темы просто просит
    другой цвет; ключ привязан к root — пересоздание Tk (тесты) не подсовывает
    картинки мёртвого интерпретатора («pyimage1 does not exist»)."""
    key = (id(root), name, int(px), str(color))
    img = _VEC_CACHE.get(key)
    if img is not None:
        return img
    if not _PIL_OK:
        return None
    im = _Img.new("RGBA", (_VEC_S, _VEC_S), (0, 0, 0, 0))
    d = _IDraw.Draw(im)
    fn = _VEC_DRAW.get(name)
    if fn:
        fn(d, color)
    im = im.resize((int(px), int(px)), _Img.LANCZOS)
    img = _ITk.PhotoImage(im, master=root)
    # v1.4.3: капа кэша иконок — смена тем/языков не должна копить мёртвые
    # PhotoImage. Самые старые записи вытесняются (активные пересоздаются
    # дёшево при первом обращении).
    if len(_VEC_CACHE) >= _VEC_CACHE_MAX:
        try:
            for k in list(_VEC_CACHE)[: len(_VEC_CACHE) - _VEC_CACHE_MAX + 1]:
                _VEC_CACHE.pop(k, None)
        except Exception:
            pass
    _VEC_CACHE[key] = img
    return img
