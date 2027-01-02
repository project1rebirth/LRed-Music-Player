"""
Темы интерфейса — палитры цветов без картинок и без затрат ОЗУ (десятки строк).

Каждая тема — обычный dict с теми же ключами, что COLORS в main.py.
Переключение живое: apply_theme() мутирует общий COLORS, а плеер перенастраивает
зарегистрированные виджеты — без рестарта и без пересоздания окна.

Бренд-цвета сервисов (SoundCloud-оранжевый, Deezer-лаймовый и т.д.) сознательно
НЕ зависят от темы: бейджи источников остаются фирменными. В палитре темы лежат
ПРИСПОСОБЛЕННЫЕ ДЛЯ ТЕКСТА варианты (accent_dz и т.п.) — в светлой теме лаймовый
#c2f950 на белом нечитабелен, там он затемнён.
"""
import re

# Ключи, которые обязаны быть в каждой теме (валидация в тестах)
REQUIRED_KEYS = (
    "bg", "bg_secondary", "bg_tertiary", "fg", "fg_secondary",
    "accent", "accent_fg", "accent_hover",
    "accent_bc", "accent_yt", "accent_dz", "accent_it", "accent_au",
    "accent_hh", "accent_cc",
    "border", "hover", "selection", "selection_fg",
    "btn_bg", "btn_hover", "btn_active",
    "progress_bg", "progress_fill", "zebra",
)

# Фирменные цвета сервисов — не зависят от темы (бейджи, подсветка поля поиска)
BRAND_COLORS = {
    "soundcloud": "#ff5500",
    "bandcamp": "#1da0c3",
    "youtube": "#ff0000",
    "deezer": "#c2f950",
    "itunes": "#fa57c1",
    "audius": "#7b61ff",
    "hearthis": "#e5204e",   # розово-красный HearThis (отличим от iTunes-розового)
    "ccmixter": "#3fae7a",   # зелёный CC-логотипа (не путается с lime Deezer)
}

THEMES = {
    # 1. Тёмная — классика плеера (дефолт), тёплый оранжевый SoundCloud-акцент
    "dark": {
        "bg": "#0f0f0f", "bg_secondary": "#1a1a1a", "bg_tertiary": "#272727",
        "fg": "#f1f1f1", "fg_secondary": "#aaaaaa",
        "accent": "#ff5500", "accent_fg": "#0f0f0f", "accent_hover": "#ff6a1f",
        "accent_bc": "#1da0c3", "accent_yt": "#ff4444", "accent_dz": "#c2f950",
        "accent_it": "#fa57c1", "accent_au": "#a48dff",
        "accent_hh": "#e8496b", "accent_cc": "#55c78a",
        "border": "#3f3f3f", "hover": "#3d3d3d",
        "selection": "#4d4d4d", "selection_fg": "#f1f1f1",
        "btn_bg": "#1a1a1a", "btn_hover": "#2a2a2a", "btn_active": "#3a3a3a",
        "progress_bg": "#272727", "progress_fill": "#ff5500", "zebra": "#161616",
    },
    # 2. Чёрная (OLED) — идеальный чёрный: на OLED-мониторах выключенные пиксели не жрут подсветку
    "black": {
        "bg": "#000000", "bg_secondary": "#0a0a0a", "bg_tertiary": "#1c1c1c",
        "fg": "#f5f5f5", "fg_secondary": "#9e9e9e",
        "accent": "#ff5500", "accent_fg": "#000000", "accent_hover": "#ff6a1f",
        "accent_bc": "#3ab5dd", "accent_yt": "#ff5555", "accent_dz": "#c2f950",
        "accent_it": "#ff6cc8", "accent_au": "#a48dff",
        "accent_hh": "#ef5577", "accent_cc": "#5ccf96",
        "border": "#2e2e2e", "hover": "#262626",
        "selection": "#3a3a3a", "selection_fg": "#f5f5f5",
        "btn_bg": "#111111", "btn_hover": "#1f1f1f", "btn_active": "#2c2c2c",
        "progress_bg": "#1c1c1c", "progress_fill": "#ff5500", "zebra": "#060606",
    },
    # 3. Светлая — для дневного света, оранжевый остаётся фирменным
    "light": {
        "bg": "#f7f7f8", "bg_secondary": "#ffffff", "bg_tertiary": "#e6e8ec",
        "fg": "#1c1e22", "fg_secondary": "#5a6270",
        "accent": "#ff5500", "accent_fg": "#1c1e22", "accent_hover": "#ff6a1f",
        "accent_bc": "#147aa8", "accent_yt": "#cc0000", "accent_dz": "#5a9e1f",
        "accent_it": "#c72486", "accent_au": "#5b3fd6",
        "accent_hh": "#c41e45", "accent_cc": "#237a4e",
        "border": "#cdd2da", "hover": "#dfe3e9",
        "selection": "#ffd9c7", "selection_fg": "#1c1e22",
        "btn_bg": "#eceef2", "btn_hover": "#dfe3e9", "btn_active": "#d0d5dd",
        "progress_bg": "#e6e8ec", "progress_fill": "#ff5500", "zebra": "#f2f4f7",
    },
    # 3а. Латте — тёплая светлая: крем и кофе с карамельным акцентом.
    #    Для тех, кому холодно-серый light не нравится: мягкий тёплый фон,
    #    читаемость та же (все сервисные цвета затемнены, как в light).
    "latte": {
        "bg": "#f6f1e7", "bg_secondary": "#fffdf8", "bg_tertiary": "#e9e1d2",
        "fg": "#2e2418", "fg_secondary": "#6e5d47",
        "accent": "#c2762b", "accent_fg": "#1c1410", "accent_hover": "#d58538",
        "accent_bc": "#147aa8", "accent_yt": "#cc0000", "accent_dz": "#5a9e1f",
        "accent_it": "#c72486", "accent_au": "#5b3fd6",
        "accent_hh": "#c41e45", "accent_cc": "#237a4e",
        "border": "#d8cdb8", "hover": "#e7ddc9",
        "selection": "#f0dcbd", "selection_fg": "#2e2418",
        "btn_bg": "#efe8d9", "btn_hover": "#e7ddc9", "btn_active": "#dccfb4",
        "progress_bg": "#e9e1d2", "progress_fill": "#c2762b", "zebra": "#f1ebe0",
    },
    # 4. Океан — глубокий сине-бирюзовый, холодный и спокойный
    "ocean": {
        "bg": "#0d1420", "bg_secondary": "#131c2b", "bg_tertiary": "#1e2a3d",
        "fg": "#e6edf5", "fg_secondary": "#8fa1b8",
        "accent": "#4db6e2", "accent_fg": "#06121c", "accent_hover": "#6cc4ea",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#f26284", "accent_cc": "#62c89a",
        "border": "#2a3850", "hover": "#23304a",
        "selection": "#2e4a66", "selection_fg": "#e6edf5",
        "btn_bg": "#16202f", "btn_hover": "#1f2c40", "btn_active": "#28374f",
        "progress_bg": "#1e2a3d", "progress_fill": "#4db6e2", "zebra": "#101826",
    },
    # 5. Синтвейв — вечерний пурпур с неоново-розовым и неон-магента бейджей
    "sunset": {
        "bg": "#14101f", "bg_secondary": "#1c1530", "bg_tertiary": "#2a1f44",
        "fg": "#f3eaff", "fg_secondary": "#a89ec8",
        "accent": "#ff3e8a", "accent_fg": "#14101f", "accent_hover": "#ff5f9f",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#ff5fd7", "accent_au": "#b39dff",
        "accent_hh": "#ff5c7f", "accent_cc": "#66d9a0",
        "border": "#3a2c5e", "hover": "#322653",
        "selection": "#4a2f6b", "selection_fg": "#f3eaff",
        "btn_bg": "#221940", "btn_hover": "#2e2250", "btn_active": "#3a2c60",
        "progress_bg": "#2a1f44", "progress_fill": "#ff3e8a", "zebra": "#181226",
    },
    # 6. Лес — тёмно-зелёный, мягкий для глаз
    "forest": {
        "bg": "#0f1510", "bg_secondary": "#162019", "bg_tertiary": "#213025",
        "fg": "#ecf5ee", "fg_secondary": "#9db8a6",
        "accent": "#58c470", "accent_fg": "#0a1a0e", "accent_hover": "#6fd486",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#e86e88", "accent_cc": "#6fd486",
        "border": "#2c4233", "hover": "#25372b",
        "selection": "#2f5240", "selection_fg": "#ecf5ee",
        "btn_bg": "#18231c", "btn_hover": "#223126", "btn_active": "#2c3f31",
        "progress_bg": "#213025", "progress_fill": "#58c470", "zebra": "#121a14",
    },
    # 7. GTA VI — неоновый Vice City: тёмный пурпур ночи и градиент лого
    #    (розовый акцент -> оранжевый прогресс-бар, как переход в градиенте GTA VI)
    "gta6": {
        "bg": "#120d1a", "bg_secondary": "#1a1226", "bg_tertiary": "#291c3b",
        "fg": "#ffeffb", "fg_secondary": "#c39ad0",
        "accent": "#ff1f8f", "accent_fg": "#120d1a", "accent_hover": "#ff4dab",
        "accent_bc": "#3ad6f5", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#ff86d9", "accent_au": "#b39dff",
        "accent_hh": "#ff5c7f", "accent_cc": "#6be3a6",
        "border": "#3d2b57", "hover": "#342451",
        "selection": "#4d2e6e", "selection_fg": "#ffeffb",
        "btn_bg": "#1e1530", "btn_hover": "#2a1e42", "btn_active": "#362752",
        "progress_bg": "#291c3b", "progress_fill": "#ff7a1f", "zebra": "#150f20",
    },
    # 8. Киберпанк — почти чёрный с кислотно-зелёным терминальным акцентом
    #    и неон-магента/циан бейджами; максимум контраста, стиль «хакерской» темы
    "cyber": {
        "bg": "#070b09", "bg_secondary": "#0c120e", "bg_tertiary": "#14201a",
        "fg": "#d6ffe3", "fg_secondary": "#79a98c",
        "accent": "#00e87b", "accent_fg": "#04150b", "accent_hover": "#3cff9c",
        "accent_bc": "#35e0ff", "accent_yt": "#ff5566", "accent_dz": "#b8ff9e",
        "accent_it": "#ff5fd7", "accent_au": "#8f7bff",
        "accent_hh": "#ff5e82", "accent_cc": "#3cff9c",
        "border": "#1e3327", "hover": "#16271e",
        "selection": "#14402a", "selection_fg": "#d6ffe3",
        "btn_bg": "#0d1711", "btn_hover": "#15241b", "btn_active": "#1d3125",
        "progress_bg": "#14201a", "progress_fill": "#00e87b", "zebra": "#080f0b",
    },
    # ----------------------------------------------------------------------
    # НОВОГОДНИЙ БЛОК (v1.4.11) — не одна тема, а пять разных представлений
    # праздника: гирлянда, палочка-конфета, иней, мандарины и ночь курантов.
    # Все палитры проходят тот же строгий валидатор контраста, что и остальные.
    # ----------------------------------------------------------------------
    # 9. Гирлянда — зимняя ночь и тёплый янтарный свет лампочек; зелёная
    #    «лампочка» в прогресс-баре намекает на разноцветную гирлянду
    "garland": {
        "bg": "#0b0e1d", "bg_secondary": "#121730", "bg_tertiary": "#1b2242",
        "fg": "#f1f3ff", "fg_secondary": "#9aa4c7",
        "accent": "#ffc23e", "accent_fg": "#241a04", "accent_hover": "#ffd166",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#f26284", "accent_cc": "#62c89a",
        "border": "#2b3560", "hover": "#19203c",
        "selection": "#2b3866", "selection_fg": "#f1f3ff",
        "btn_bg": "#141b38", "btn_hover": "#1a2346", "btn_active": "#222c56",
        "progress_bg": "#1b2242", "progress_fill": "#6fe08d", "zebra": "#0e1226",
    },
    # 10. Палочка-конфета — светлая красно-белая полоса с конфетным красным
    "candycane": {
        "bg": "#fbf4f3", "bg_secondary": "#ffffff", "bg_tertiary": "#f3e0de",
        "fg": "#2a171b", "fg_secondary": "#6e555b",
        "accent": "#c8272f", "accent_fg": "#ffffff", "accent_hover": "#d1363d",
        "accent_bc": "#147aa8", "accent_yt": "#cc0000", "accent_dz": "#5a9e1f",
        "accent_it": "#c72486", "accent_au": "#5b3fd6",
        "accent_hh": "#c41e45", "accent_cc": "#237a4e",
        "border": "#e6c8c4", "hover": "#f3e0de",
        "selection": "#f6cdc9", "selection_fg": "#2a171b",
        "btn_bg": "#f7eae8", "btn_hover": "#f1dedb", "btn_active": "#e9cdc9",
        "progress_bg": "#f3e0de", "progress_fill": "#c8272f", "zebra": "#f8f0ee",
    },
    # 11. Снежная — светлый иней: белый с ледяным синим акцентом
    "snow": {
        "bg": "#f1f5fa", "bg_secondary": "#ffffff", "bg_tertiary": "#e2eaf3",
        "fg": "#1b2634", "fg_secondary": "#536272",
        "accent": "#2f6cac", "accent_fg": "#ffffff", "accent_hover": "#3b78b6",
        "accent_bc": "#147aa8", "accent_yt": "#cc0000", "accent_dz": "#5a9e1f",
        "accent_it": "#c72486", "accent_au": "#5b3fd6",
        "accent_hh": "#c41e45", "accent_cc": "#237a4e",
        "border": "#c5d5e4", "hover": "#e2eaf3",
        "selection": "#d3e3f2", "selection_fg": "#1b2634",
        "btn_bg": "#e9f0f7", "btn_hover": "#dee9f3", "btn_active": "#d1e0ec",
        "progress_bg": "#e2eaf3", "progress_fill": "#2f6cac", "zebra": "#f5f8fc",
    },
    # 12. Мандариновая — «кожура и листик» (v1.4.12): тёмный тёплый фон цвета
    #     мандариновой кожуры, акцент — сочная мякоть, зелёный «листик» в
    #     прогресс-баре. Раньше была тёмно-зелёной с оранжевым акцентом и
    #     терялась между «Лесом» и «Гирляндой» — теперь тема читается однозначно.
    "mandarin": {
        "bg": "#1c1207", "bg_secondary": "#271a0e", "bg_tertiary": "#362512",
        "fg": "#fff2df", "fg_secondary": "#d5ae86",
        "accent": "#ff9d2e", "accent_fg": "#2b1603", "accent_hover": "#ffb457",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#f26284", "accent_cc": "#62c89a",
        "border": "#4c3a20", "hover": "#31230f",
        "selection": "#33583d", "selection_fg": "#eef7ee",
        "btn_bg": "#241809", "btn_hover": "#2f2211", "btn_active": "#3c2c17",
        "progress_bg": "#362512", "progress_fill": "#7fc75f", "zebra": "#221609",
    },
    # 13. Новогодняя ночь — глубокий индиго с серебряным акцентом и золотом
    #     курантов в прогресс-баре: бой часов, шары и глянец ёлочных игрушек
    "nynight": {
        "bg": "#090f24", "bg_secondary": "#0e1734", "bg_tertiary": "#182348",
        "fg": "#edf1ff", "fg_secondary": "#8f9ac4",
        "accent": "#d6dfef", "accent_fg": "#0c142c", "accent_hover": "#e4ebf7",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#f26284", "accent_cc": "#62c89a",
        "border": "#293a6b", "hover": "#16224a",
        "selection": "#263466", "selection_fg": "#edf1ff",
        "btn_bg": "#101a3a", "btn_hover": "#16224a", "btn_active": "#1d2b58",
        "progress_bg": "#182348", "progress_fill": "#e2b95c", "zebra": "#0c1230",
    },
}

# Порядок: классика -> цветные -> новогодний блок (в конце, одним куском:
# Ctrl+T листает по кругу, и зимние темы идут друг за другом)
THEME_ORDER = ("dark", "black", "light", "latte", "ocean", "sunset", "forest", "gta6", "cyber",
               "garland", "candycane", "snow", "mandarin", "nynight")

# ---------- «Своя тема» (v1.4.13) ----------
# Палитра пользователя хранится ВНЕ THEMES (реестр встроенных тем и цикл
# Ctrl+T из 14 тем не меняются): ключ "custom" валиден только пока в
# CUSTOM_PALETTE лежит полная палитра. Сохраняется целиком (24 ключа) —
# сервисные бейджи достаются от базовой темы на момент редактирования.
CUSTOM_KEY = "custom"
CUSTOM_PALETTE = {}


def set_custom_palette(palette):
    """Сохраняет палитру «Своей темы». -> (ok, problems).
    Блокирующие проблемы — отсутствие/битый hex обязательных ключей;
    слабый контраст НЕ блокирует (цвета выбирает пользователь), его
    возвращает список problems для показа предупреждения в редакторе."""
    if not isinstance(palette, dict):
        return False, ["палитра не словарь"]
    blocking = []
    for k in REQUIRED_KEYS:
        v = palette.get(k)
        if not isinstance(v, str) or not _HEX.match(v):
            blocking.append(f"{k}: нет или не hex ({v!r})")
    if blocking:
        return False, blocking
    CUSTOM_PALETTE.clear()
    CUSTOM_PALETTE.update({k: str(palette[k]).lower() for k in REQUIRED_KEYS})
    return True, validate_theme(CUSTOM_PALETTE)


def clear_custom_palette():
    CUSTOM_PALETTE.clear()

# Палитра-заглушка карточки/чипа/карточки мастера «Своя», когда пользователь
# ещё ничего не собрал (v1.4.14: переехала из main.py — wizard.py не может
# импортировать main, цикл)
CUSTOM_PLACEHOLDER = {
    "bg": "#20242c", "bg_secondary": "#2a2f3a", "bg_tertiary": "#343b48",
    "fg": "#f1f1f1", "fg_secondary": "#9aa2b1",
    "accent": "#7b61ff", "accent_fg": "#101014", "accent_hover": "#8f76ff",
    "accent_dz": "#b8e986", "accent_bc": "#4fc3f7", "accent_it": "#f78ac1",
    "accent_au": "#a48dff", "accent_hh": "#f26284", "accent_cc": "#62c89a",
    "border": "#3a4150", "hover": "#2e3440",
    "selection": "#3c4356", "selection_fg": "#f1f1f1",
    "btn_bg": "#2a2f3a", "btn_hover": "#343b48", "btn_active": "#3e4656",
    "progress_bg": "#2a2f3a", "progress_fill": "#7b61ff", "zebra": "#242936",
}

# ---------- «Своя тема» за три цвета (v1.4.18) ----------
# Жалоба пользователя: «хули так трудно делать свою тему?» — 24 ручных
# свотча это работа дизайнера, а не настройка плеера. Простой режим берёт
# ТРИ решения (фон, текст, акцент) и выводит остальные 21 тон сам: панели
# и границы — смешением фона с текстом, наведение — осветлением акцента,
# текст на акценте — чёрный или белый, что контрастнее. Сервисные бейджи
# берутся из ближайшей по светлоте встроенной темы: на светлом фоне нужны
# затемнённые фирменные цвета (лаймовый Deezer на белом нечитаем).
def mix_hex(c1, c2, k):
    """Смешение hex-цветов: k=0 -> c1, k=1 -> c2 (k вне [0,1] клампится)."""
    def _rgb(h):
        h = str(h).lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    a, b = _rgb(c1), _rgb(c2)
    k = max(0.0, min(1.0, float(k)))
    return "#%02x%02x%02x" % tuple(
        max(0, min(255, round(a[i] + (b[i] - a[i]) * k))) for i in range(3))


def _auto_text_on(hex_color):
    """Чёрный или белый — что контрастнее на данном цвете (текст на акценте)."""
    return "#111111" if contrast_ratio("#111111", hex_color) >= \
        contrast_ratio("#ffffff", hex_color) else "#ffffff"


def _derived_fg_secondary(fg, bg):
    """Приглушённый текст: максимально мягкий тон, который ещё держит
    контраст >= 4.5 на САМОЙ СВЕТЛОЙ из производных поверхностей
    (btn_hover/progress_bg = mix(bg, fg, 0.12) — на ней порог строже,
    чем на чистом фоне). Иначе — чистый fg."""
    worst_surface = mix_hex(bg, fg, 0.12)
    for k in (0.45, 0.38, 0.30, 0.22, 0.15, 0.08):
        c = mix_hex(fg, bg, k)
        if contrast_ratio(c, worst_surface) >= 4.6:
            return c
    return fg


def derive_simple_palette(bg, fg, accent):
    """Три цвета -> полная палитра 24 ключей (простой режим редактора).

    Гарантирует hex всех REQUIRED_KEYS (невалидный аргумент заменяется
    значением Тёмной темы), но НЕ гарантирует пороги контраста для самой
    тройки (фон/текст выбирает пользователь) — предупреждение редактора
    остаётся честным. Возвращает новый dict, аргументы не мутирует."""
    dark = THEMES["dark"]
    src = {"bg": bg, "fg": fg, "accent": accent}
    fixed = {}
    for k, v in src.items():
        fixed[k] = str(v).lower() if isinstance(v, str) and _HEX.match(v) else dark[k]
    bg, fg, accent = fixed["bg"], fixed["fg"], fixed["accent"]
    # бейджи сервисов — из встроенной темы той же светлоты
    brand = THEMES["light"] if _lum(bg) > 0.5 else THEMES["dark"]
    return {
        "bg": bg,
        "bg_secondary": mix_hex(bg, fg, 0.05),
        "bg_tertiary": mix_hex(bg, fg, 0.11),
        "fg": fg,
        "fg_secondary": _derived_fg_secondary(fg, bg),
        "accent": accent,
        "accent_fg": _auto_text_on(accent),
        "accent_hover": mix_hex(accent, "#ffffff" if _lum(accent) < 0.7 else "#000000", 0.18),
        "accent_bc": brand["accent_bc"], "accent_yt": brand["accent_yt"],
        "accent_dz": brand["accent_dz"], "accent_it": brand["accent_it"],
        "accent_au": brand["accent_au"], "accent_hh": brand["accent_hh"],
        "accent_cc": brand["accent_cc"],
        "border": mix_hex(bg, fg, 0.22),
        "hover": mix_hex(bg, fg, 0.10),
        "selection": mix_hex(bg, accent, 0.35),
        "selection_fg": fg,
        "btn_bg": mix_hex(bg, fg, 0.06),
        "btn_hover": mix_hex(bg, fg, 0.12),
        "btn_active": mix_hex(bg, fg, 0.19),
        "progress_bg": mix_hex(bg, fg, 0.12),
        "progress_fill": accent,
        "zebra": mix_hex(bg, fg, 0.025),
    }


# ЕДИНСТВЕННЫЙ источник COLORS для всего плеера (важно!).
# Словарь один на процесс: main.py импортирует ЕГО ЖЕ объект, поэтому apply_theme()
# виден везде мгновенно. В v1.3.14 COLORS лежал в main.py, а apply_theme делал
# "import main" обратно — при запуске "python main.py" скрипт грузится как модуль
# __main__, import main создавал ВТОРОЙ экземпляр с ДРУГИМ словарём, палитра
# применялась не туда, и _setup_styles падал KeyError: 'selection_fg' до отрисовки
# окна. Теперь обратного импорта нет — двойного экземпляра не возникает в принципе.
COLORS = dict(THEMES["dark"])

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def is_valid_theme(key):
    if key == CUSTOM_KEY:
        return bool(CUSTOM_PALETTE)
    return key in THEMES


def apply_theme(key):
    """Мутирует общий COLORS (живой словарь этого модуля) палитрой темы.
    Возвращает True/False."""
    if key == CUSTOM_KEY:
        if not CUSTOM_PALETTE:
            return False
        COLORS.clear()
        COLORS.update(CUSTOM_PALETTE)
        return True
    if not is_valid_theme(key):
        return False
    COLORS.clear()
    COLORS.update(THEMES[key])
    return True


def next_theme(key):
    """Следующая тема по кругу — для кнопки быстрой смены и Ctrl+T."""
    try:
        i = THEME_ORDER.index(key)
    except ValueError:
        return THEME_ORDER[0]
    return THEME_ORDER[(i + 1) % len(THEME_ORDER)]


# ---------- контраст (WCAG-подобный, для тестов читабельности) ----------
def _lum(hex_color):
    h = str(hex_color).lstrip("#")
    if len(h) != 6:
        raise ValueError(f"не hex-цвет: {hex_color!r}")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(c1, c2):
    try:
        l1, l2 = _lum(c1), _lum(c2)
    except (ValueError, TypeError):
        return 0.0  # битый цвет = нулевой контраст, валидатор это поймает
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def validate_theme(theme):
    """Полная проверка темы: все ключи, hex-формат, читабельность. -> список проблем.
    Пороги по референсу unslop (heydamir/unslop, tokens.md):
    muted-текст держит >= 4.5:1 на КАЖДОЙ поверхности, где может лежать
    (включая raised — кнопки/зебру/прогресс), текст на акценте — >= 4.5:1
    (в v1.4.5 у акцентных кнопок тёмный текст на яркой заливке)."""
    problems = []
    for k in REQUIRED_KEYS:
        if k not in theme:
            problems.append(f"нет ключа {k}")
        elif not _HEX.match(str(theme[k])):
            problems.append(f"{k}: не hex-цвет {theme[k]!r}")
    pairs = [("fg", "bg", 4.5), ("fg", "bg_secondary", 4.0),
             ("fg", "bg_tertiary", 4.0), ("fg", "btn_bg", 4.0),
             ("fg_secondary", "bg", 4.5), ("fg_secondary", "bg_secondary", 4.5),
             ("fg_secondary", "bg_tertiary", 4.5), ("fg_secondary", "btn_bg", 4.5),
             ("fg_secondary", "btn_hover", 4.5), ("fg_secondary", "zebra", 4.5),
             ("fg_secondary", "progress_bg", 4.5),
             ("selection_fg", "selection", 4.5),
             ("accent_fg", "accent", 4.5), ("accent_fg", "accent_hover", 4.5)]
    for f, b, min_r in pairs:
        if f in theme and b in theme:
            r = contrast_ratio(theme[f], theme[b])
            if r < min_r:
                problems.append(f"контраст {f}/{b} = {r:.2f} < {min_r}")
    return problems
