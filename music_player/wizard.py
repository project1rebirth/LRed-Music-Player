"""
Мастер первого запуска (v1.3.20) — вид «как установщик Windows».

Слева тёмная боковая панель с шагами (как в старых добрых инсталляторах),
справа содержимое шага, снизу кнопки «Назад / Далее / Готово».

Шаги (v1.4.18: язык перенесён ПЕРВЫМ — им пользователь читает
остальные шаги; тема вторым):
  1. Язык      — две большие карточки Русский/English, тексты мастера
                 переключаются на лету;
  2. Тема      — галерея 3×3 карточек с ЖИВЫМ предпросмотром (палитра
                 применяется мгновенно ко всему окну мастера);
  3. Дополнительно — эмодзи-иконки, лимит кэша, хранить ли аудио-кэш
                 между запусками; примечание про источники.

Показывается РОВНО один раз: главный main() вызывает мастера, когда в
config.json нет флага setup_done. По завершении (или отказе — «Отмена»)
флаг в любом случае ставится: плеер не должен nag-ить при каждом старте.
Тесты/kiosk: MP_SETUP=0 в main() пропускает мастера целиком.

Мастер самодостаточен: НИКАКИХ импортов из main.py (main импортирует
wizard — обратный импорт дал бы цикл). Свои строки I18N, своя схема
регистрации виджетов под живую перекраску (тот же паттерн, что у плеера).
"""
import tkinter as tk

from utils import load_config, save_config, log_info, log_error
from themes import (THEMES, THEME_ORDER, apply_theme, is_valid_theme, COLORS,
                    CUSTOM_KEY, CUSTOM_PALETTE, CUSTOM_PLACEHOLDER)
from cache_manager import cache_manager
import wallpaper as WP
from icons import load_font, ui_family, ui_font

# Версия в подвале мастера: подставляется вызывающей стороной (main.py знает
# свой VERSION). Константа-дефолт осталась для прямого запуска wizard.py —
# раньше она жёстко держала версию на момент релиза мастера и протухала.
WIZ_VERSION = "1.3.29"

# Шаги мастера: (ключ, RU, EN) — боковая панель.
# v1.4.18: ЯЗЫК идёт первым — пользователь выбирает, на каком языке читать
# дальнейшие шаги; тема вторым (раньше тема была первой, и названия тем
# приходилось искать в чужом языке, если дефолт не угадал).
STEPS = (
    ("lang", "Язык интерфейса", "Language"),
    ("theme", "Тема оформления", "Appearance"),
    ("extra", "Дополнительно", "Extras"),
)

WIZ = {
    "ru": {
        "title": "LRed — Первая настройка",
        "app": "LRed",
        "subtitle": "Настройка за три шага",
        "step_of": "Шаг {} из {}",
        "back": "← Назад",
        "next": "Далее →",
        "finish": "Готово ✓",
        "cancel": "Отмена",
        "t1_head": "Выберите тему оформления",
        "t1_hint": "Клик по карточке — живой предпросмотр всего плеера.\nЛистание — колёсиком мыши. Сменить потом: кнопка 🎨 или Ctrl+T.",
        "t1_cust_btn": "✎ Настроить свою тему и фон…",
        "t2_head": "Выберите язык интерфейса",
        "t2_hint": "Язык применяется сразу ко всему плееру.\nСменить позже: флажки в правом верхнем углу.",
        "lang_ru_sub": "Продолжить на русском",
        "lang_en_sub": "Continue in English",
        "t3_head": "Последние штрихи",
        "t3_icons": "Эмодзи-иконки (выкл. — простые символы)",
        "t3_cache": "Лимит кэша (МБ):",
        "t3_keep": "Хранить аудио-кэш между запусками (быстрый повтор треков)",
        "t3_summary": "Ваш выбор: тема «{}», язык {}.",
        "t3_note": "Все 8 источников музыки (SoundCloud, Bandcamp, YouTube,\nDeezer, iTunes, Audius, HearThis, ccMixter) работают без\nключей. Если SoundCloud когда-нибудь попросит client_id —\nон вставляется в ⚙ настройках. Приятного прослушивания!",
    },
    "en": {
        "title": "LRed — First-time Setup",
        "app": "LRed",
        "subtitle": "Set up in three steps",
        "step_of": "Step {} of {}",
        "back": "← Back",
        "next": "Next →",
        "finish": "Finish ✓",
        "cancel": "Cancel",
        "t1_head": "Pick an interface theme",
        "t1_hint": "Click a card for a live preview of the whole player.\nScroll with the mouse wheel. Change later anytime: 🎨 button or Ctrl+T.",
        "t1_cust_btn": "✎ Customize theme & background…",
        "t2_head": "Choose interface language",
        "t2_hint": "The language applies instantly to the whole player.\nChange later: the flag buttons in the top-right corner.",
        "lang_ru_sub": "Продолжить на русском",
        "lang_en_sub": "Continue in English",
        "t3_head": "Final touches",
        "t3_icons": "Emoji icons (off — plain symbols)",
        "t3_cache": "Cache limit (MB):",
        "t3_keep": "Keep audio cache between launches (instant replays)",
        "t3_summary": "Your choice: {} theme, {} language.",
        "t3_note": "All 8 music sources (SoundCloud, Bandcamp, YouTube,\nDeezer, iTunes, Audius, HearThis, ccMixter) work without\nAPI keys. If SoundCloud ever asks for a client_id — paste\nit in ⚙ settings. Enjoy the music!",
    },
}


# ============================================================
# Редактор «Своя тема и фон» из МАСТЕРА (v1.4.14): редактор — общий метод
# LRed._open_custom_theme_editor (main.py), он работает через узкий набор
# хост-методов. _EditorHost подставляет мастеру свои окно/конфиг/перекраску:
# окно редактора строится поверх мастера, предпросмотр красит мастер,
# сохранение пишет конфиг мастера (его запишет «Готово»). Строки редактора
# дублируются здесь — wizard самодостаточен (импорт main дал бы цикл).
# ============================================================
EDITOR_STRINGS = {
    "ru": {
        "cust_title": "Своя тема и фон",
        "cust_base": "База:",
        "cust_take_base": "Взять за основу",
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
        "cust_saved": "Своя тема сохранена",
        "set_save": "Сохранить",
        "set_cancel": "Отмена",
    },
    "en": {
        "cust_title": "Custom theme & wallpaper",
        "cust_base": "Base:",
        "cust_take_base": "Use as base",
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
        "cust_saved": "Custom theme saved",
        "set_save": "Save",
        "set_cancel": "Cancel",
    },
}


class _EditorHost:
    """Хост-адаптер: редактор «Своей темы» строит своё окно на root мастера,
    предпросмотр красит мастер (apply_theme + _repaint), сохранение пишет
    конфиг мастера. Обои в мастере не рендерятся (нет страниц вкладок) —
    путь/режим/затемнение сохраняются и картинка включится в плеере после
    «Готово»."""

    def __init__(self, wizard):
        self._w = wizard
        self.root = wizard.root
        self.config = wizard.cfg           # тот же dict — «Готово» запишет на диск
        _wpc = (wizard.cfg.get("ui", {}) or {}).get("wallpaper") or {}
        self._wp = {
            "path": str(_wpc.get("path") or ""),
            "mode": _wpc.get("mode") if _wpc.get("mode") in WP.MODES else "cover",
            "dim": WP.clamp_dim(_wpc.get("dim", 40)),
            "tint": WP.clamp_tint(_wpc.get("tint", 0)),
        }
        self._cust_win = None
        self._cust_edit_pal = {}
        self._dialog_themed = []

    @property
    def theme_key(self):
        """Редактор читает текущую тему хоста (возврат при «Отмене»)."""
        return self._w.theme_key

    def t(self, key, *args):
        s = EDITOR_STRINGS.get(self._w.lang, EDITOR_STRINGS["ru"]).get(key, key)
        return s.format(*args) if args else s

    def _theme_name(self, key):
        return self._w._theme_label(key)

    def _set_theme(self, key, save=True):
        if not is_valid_theme(key):
            key = "dark"
        self._w.theme_key = key
        apply_theme(key)
        self._w._repaint()
        if save:
            self.config.setdefault("ui", {})["theme"] = key
            save_config(self.config)

    def _ui_set_status(self, msg):
        log_info("[WIZARD] {}".format(msg))


class SetupWizard:
    """Окно первого запуска: 3 шага, живой предпросмотр темы, выбор языка."""

    def __init__(self, root, app_version=None, editor_cb=None):
        self.root = root
        self.cfg = load_config()
        self._app_version = app_version   # подпись версии в боковой панели
        self._editor_cb = editor_cb       # открывашка редактора из main.py (v1.4.14)

        # Выбор по умолчанию: из конфига (или дефолты)
        t = self.cfg.get("ui", {}).get("theme") or self.cfg.get("theme") or "dark"
        self.theme_key = t if is_valid_theme(t) else "dark"
        self.lang = self.cfg.get("lang", "ru") if self.cfg.get("lang") in ("ru", "en") else "ru"
        self.icon_mode = self.cfg.get("ui", {}).get("icon_mode", "emoji")
        if self.icon_mode not in ("emoji", "plain"):
            self.icon_mode = "emoji"
        self.cache_limit = cache_manager.limit_mb
        self.keep_audio = bool(self.cfg.get("cache", {}).get("keep_audio_on_exit", True))
        self.step = 0            # индекс текущего шага
        self.finished = False    # «Готово» vs «Отмена/крестик»
        self._theme_ui_hooks = []  # рамки карточек тем (перекраска на предпросмотре)
        self._hover_key = None   # карточка темы под курсором (v1.4.12)
        self._hover_lang = None  # языковая карточка под курсором (v1.4.12)

        apply_theme(self.theme_key)
        self._themed = []        # [(widget, {опция: роль})] — живая перекраска

        def _dereg(w, **spec):
            # v1.4.12: красим СРАЗУ при регистрации. Раньше lambda только
            # регистрировала виджет, и до первого клика по карточке темы
            # (запускающего _repaint) всё окно оставалось в дефолтных серых
            # цветах Tk — «серый мастер с чёрными плашками» на первом запуске
            # (ср. docs/screenshots/wizard_theme.png до и после v1.4.12).
            try:
                w.configure(**{k: COLORS[v] for k, v in spec.items()})
            except tk.TclError:
                pass
            self._themed.append((w, spec))
            return w

        self._dereg = _dereg

        self.ui_family = ui_family(root)
        self.flag_font = load_font(root, size=26, emoji=True)

        self._build()
        self._show_step(0)
        self._update_texts()
        # Маркер для subprocess-теста первого запуска (test_wizard.py):
        # «окно мастера реально построилось»
        log_info("[WIZARD] shown (step 1/3)")

    # ------------------------------------------------------------
    # Строки
    # ------------------------------------------------------------
    def L(self, key):
        return WIZ.get(self.lang, WIZ["ru"]).get(key, key)

    # ------------------------------------------------------------
    # Каркас окна: сайдбар / контент / нижняя панель
    # ------------------------------------------------------------
    def _build(self):
        r = self.root
        r.title(self.L("title"))
        r.geometry("780x500")
        r.resizable(False, False)
        # v1.4.12: центрируем окно на экране (Tk по умолчанию оставляет
        # позицию на усмотрение WM — окно часто рождается в углу)
        try:
            r.update_idletasks()
            _sw, _sh = r.winfo_screenwidth(), r.winfo_screenheight()
            r.geometry(f"780x500+{max(0, (_sw - 780) // 2)}+{max(0, (_sh - 500) // 2 - 24)}")
        except Exception:
            pass
        try:
            r.attributes("-topmost", True)
            r.lift()
        except Exception:
            pass
        r.configure(bg=COLORS["bg"])
        self._dereg(r, bg="bg")

        # Боковая панель «как у установщика»
        side = self._dereg(tk.Frame(r, width=210, padx=16, pady=18), bg="bg_secondary")
        side.pack(side=tk.LEFT, fill=tk.Y)
        side.pack_propagate(False)

        self.side_note = self._dereg(tk.Label(side, text="♪", bg=COLORS["bg_secondary"],
                                      fg=COLORS["accent"], font=ui_font(30, "bold")),
                                     bg="bg_secondary", fg="accent")
        self.side_note.pack(anchor="w")
        self.side_app = self._dereg(tk.Label(side, text=self.L("app"), bg=COLORS["bg_secondary"],
                                     fg=COLORS["fg"], font=ui_font(13, "bold")),
                                    bg="bg_secondary", fg="fg")
        self.side_app.pack(anchor="w")
        self.side_sub = self._dereg(tk.Label(side, text=self.L("subtitle"), bg=COLORS["bg_secondary"],
                                     fg=COLORS["fg_secondary"], font=ui_font(8)),
                                    bg="bg_secondary", fg="fg_secondary")
        self.side_sub.pack(anchor="w", pady=(0, 10))
        self._dereg(tk.Frame(side, bg=COLORS["border"], height=1), bg="border").pack(fill="x", pady=(0, 12))

        # Список шагов: ① Язык ② Тема ③ Дополнительно
        self.step_rows = []
        for i, (_key, ru, en) in enumerate(STEPS):
            row = self._dereg(tk.Frame(side, bg=COLORS["bg_secondary"]), bg="bg_secondary")
            row.pack(fill="x", pady=6)
            num = self._dereg(tk.Label(row, text=str(i + 1), width=2, bg=COLORS["bg_secondary"],
                               fg=COLORS["fg_secondary"], font=ui_font(11, "bold")),
                              bg="bg_secondary", fg="fg_secondary")
            num.pack(side=tk.LEFT, padx=(0, 8))
            lbl = self._dereg(tk.Label(row, text=ru if self.lang == "ru" else en,
                               bg=COLORS["bg_secondary"], fg=COLORS["fg_secondary"],
                               font=ui_font(10)),
                              bg="bg_secondary", fg="fg_secondary")
            lbl.pack(side=tk.LEFT)
            self.step_rows.append((num, lbl))

        self.side_ver = self._dereg(tk.Label(side, text=f"v{self._app_version or WIZ_VERSION}", bg=COLORS["bg_secondary"],
                                     fg=COLORS["fg_secondary"], font=ui_font(8)),
                                    bg="bg_secondary", fg="fg_secondary")
        self.side_ver.pack(side=tk.BOTTOM, anchor="w")

        # Нижняя панель кнопок — упаковывается ДО контента: pack отдаёт
        # expand-виджету всё оставшееся место, низ обязан занять свою полосу
        # раньше, чем контент заберёт остаток (иначе панель схлопывалась).
        bottom = self._dereg(tk.Frame(r, pady=10, padx=16), bg="bg")
        bottom.pack(side=tk.BOTTOM, fill=tk.X)
        self.step_lbl = self._dereg(tk.Label(bottom, text="", bg=COLORS["bg"],
                                    fg=COLORS["fg_secondary"], font=ui_font(9)),
                                    bg="bg", fg="fg_secondary")
        self.step_lbl.pack(side=tk.LEFT)
        self.btn_cancel = self._dereg(tk.Button(bottom, command=self._cancel, cursor="hand2",
                                     relief=tk.FLAT, padx=12, pady=4, font=ui_font(9)),
                                      bg="btn_bg", fg="fg")
        self.btn_back = self._dereg(tk.Button(bottom, command=self._back, cursor="hand2",
                                    relief=tk.FLAT, padx=12, pady=4, font=ui_font(9)),
                                    bg="btn_bg", fg="fg")
        self.btn_next = self._dereg(tk.Button(bottom, command=self._next, cursor="hand2",
                                    relief=tk.FLAT, padx=14, pady=4,
                                    font=ui_font(9, "bold")),
                                    bg="accent", fg="accent_fg")
        self.btn_cancel.pack(side=tk.RIGHT)
        self.btn_next.pack(side=tk.RIGHT, padx=(10, 0))
        self.btn_back.pack(side=tk.RIGHT, padx=(0, 8))

        # Контент шагов: все три в ОДНОЙ ячейке grid — сверху виден только
        # поднятый tkraise'ом (pack складывал их столбиком, шаг 2 показывал
        # сетку тем снизу)
        self.content = self._dereg(tk.Frame(r, padx=20, pady=16), bg="bg")
        self.content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # v1.4.18: язык — первый шаг, тема — второй (порядок в STEPS)
        self.frames = [self._build_step_lang(), self._build_step_theme(), self._build_step_extra()]
        for f in self.frames:
            f.grid(row=0, column=0, sticky="nsew")

        r.protocol("WM_DELETE_WINDOW", self._cancel)
        r.bind("<Escape>", lambda _e: self._cancel())
        # v1.4.12: клавиатура — Enter/→ = «Далее/Готово», ← = «Назад»
        r.bind("<Return>", lambda _e: self._next())
        r.bind("<KP_Enter>", lambda _e: self._next())
        r.bind("<Right>", lambda _e: self._next())
        r.bind("<Left>", lambda _e: self._back())

        self._hover(self.btn_back, "btn_bg", "btn_hover")
        self._hover(self.btn_cancel, "btn_bg", "btn_hover")
        self._hover(self.btn_next, "accent", "accent_hover")

    def _hover(self, btn, base_role, hover_role):
        btn.bind("<Enter>", lambda _e: btn.configure(bg=COLORS[hover_role]))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=COLORS[base_role]))

    # ------------------------------------------------------------
    # Шаг 2: тема — карточки в прокручиваемом холсте с живым предпросмотром
    # ------------------------------------------------------------
    def _build_step_theme(self):
        f = self._dereg(tk.Frame(self.content), bg="bg")
        head = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                            font=ui_font(13, "bold"), anchor="w"),
                           bg="bg", fg="fg")
        head.pack(anchor="w", pady=(0, 2))
        hint = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                            font=ui_font(9), anchor="w", justify="left"),
                           bg="bg", fg="fg_secondary")
        hint.pack(anchor="w", pady=(0, 10))
        self._t1_head, self._t1_hint = head, hint

        # v1.4.14: кнопка редактора «Своей темы» — под подсказкой, заметная;
        # холст с карточками занимает всё место между ней и кнопками окна
        self._btn_cust = self._dereg(
            tk.Button(f, text=self.L("t1_cust_btn"), command=self._open_editor,
                      bg=COLORS["accent"], fg=COLORS["accent_fg"], relief=tk.FLAT,
                      cursor="hand2", font=ui_font(9, "bold"), padx=10, pady=4,
                      anchor="w"),
            bg="accent", fg="accent_fg")
        self._btn_cust.pack(side=tk.BOTTOM, anchor="w", pady=(6, 0))

        # v1.4.14: прокручиваемый холст (колёсико + полоса). 15 карточек в
        # фиксированном окне 780x500 были «обрубками»: правый столбец не
        # влезал в ширину рядом с сайдбаром, нижний ряд — в высоту.
        holder = self._dereg(tk.Frame(f), bg="bg")
        holder.pack(fill="both", expand=True)
        canvas = tk.Canvas(holder, bg=COLORS["bg"], highlightthickness=0, bd=0)
        canvas.pack(side=tk.LEFT, fill="both", expand=True)
        sb = self._dereg(tk.Scrollbar(holder, orient="vertical", command=canvas.yview),
                         bg="bg")
        sb.pack(side=tk.RIGHT, fill="y")
        canvas.configure(yscrollcommand=sb.set)
        self._theme_canvas = canvas
        grid = self._dereg(tk.Frame(canvas), bg="bg")
        canvas.create_window((0, 0), window=grid, anchor="nw", tags="inner")
        grid.bind("<Configure>",
                  lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))

        self._theme_cards = {}
        self._theme_name_labels = {}
        # v1.4.14: 3 колонки — 4-я не влезала в ширину контента (530px);
        # высота добирается прокруткой
        _cols = 3

        def _add_card(key, pal):
            i = len(self._theme_cards)
            rr, cc = divmod(i, _cols)
            cell = tk.Frame(grid, bg=COLORS["bg"])
            cell.grid(row=rr, column=cc, padx=6, pady=6)
            card = tk.Frame(cell, bg=pal["bg"], width=128, height=82, cursor="hand2",
                            highlightthickness=2, highlightbackground=pal["border"],
                            highlightcolor=pal["border"])
            card.pack()
            card.pack_propagate(False)
            top = tk.Frame(card, bg=pal["bg"])
            top.pack(fill="x", padx=6, pady=(6, 0))
            tk.Label(top, text="Aa ♪", bg=pal["bg"], fg=pal["fg"],
                     font=ui_font(10, "bold")).pack(side=tk.LEFT)
            badges = tk.Frame(top, bg=pal["bg"])
            badges.pack(side=tk.RIGHT)
            for color in (pal["accent_dz"], pal["accent_bc"], pal["accent_it"]):
                tk.Frame(badges, bg=color, width=12, height=7).pack(side=tk.LEFT, padx=(3, 0))
            pb = tk.Frame(card, bg=pal["progress_bg"], height=6)
            pb.pack(fill="x", padx=6, pady=(5, 0))
            pb.pack_propagate(False)
            tk.Frame(pb, bg=pal["progress_fill"], width=72, height=6).pack(side=tk.LEFT)
            nm = tk.Label(card, text=self._theme_label(key), bg=pal["bg"], fg=pal["fg_secondary"],
                          font=ui_font(8))
            nm.pack(side=tk.BOTTOM, anchor="w", padx=6, pady=(0, 4))
            self._theme_name_labels[key] = nm
            self._theme_cards[key] = card
            card.bind("<Button-1>", self._card_click(key))
            card.bind("<Double-Button-1>", lambda _e, k=key: self._card_dbl(k))
            card.bind("<Enter>", self._card_hover(key))
            card.bind("<Leave>", self._card_hover(None))

        for key in THEME_ORDER:
            _add_card(key, THEMES[key])
        # 15-я карточка «Своя тема» (v1.4.14 — в мастере, как в галерее тем):
        # собранная палитра или заглушка; клик — предпросмотр (или редактор,
        # если пусто), двойной — редактор всегда
        _cust_pal = dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else dict(CUSTOM_PLACEHOLDER)
        _add_card(CUSTOM_KEY, _cust_pal)

        # колёсико: на холст и всех детей (карточки съедают события колеса)
        def _wheel(e):
            delta = getattr(e, "delta", 0) or 0
            if getattr(e, "num", None) == 4 or delta > 0:
                canvas.yview_scroll(-2, "units")
            elif getattr(e, "num", None) == 5 or delta < 0:
                canvas.yview_scroll(2, "units")
            return "break"

        def _bind_wheel(w):
            w.bind("<MouseWheel>", _wheel, add="+")
            w.bind("<Button-4>", _wheel, add="+")
            w.bind("<Button-5>", _wheel, add="+")
            for ch in w.winfo_children():
                _bind_wheel(ch)

        _bind_wheel(grid)
        canvas.bind("<MouseWheel>", _wheel, add="+")
        canvas.bind("<Button-4>", _wheel, add="+")
        canvas.bind("<Button-5>", _wheel, add="+")

        self._theme_ui_hooks.append(self._paint_theme_cards)
        self._paint_theme_cards()
        return f

    def _card_dbl(self, key):
        """Двойной клик по «Своей» — редактор всегда (и когда палитра собрана)."""
        if key == CUSTOM_KEY:
            self._open_editor()

    def _open_editor(self):
        """Редактор «Своя тема и фон» (общий с ⚙) поверх мастера."""
        if self._editor_cb is None:
            log_error("wizard: editor_cb недоступен — «Своя тема» настраивается в ⚙ плеера")
            return
        self._editor_cb(_EditorHost(self))

    def _card_hover(self, key):
        def handler(_e):
            self._hover_key = key
            self._paint_theme_cards()
            return None
        return handler

    def _pal_of(self, key):
        """Палитра карточки: встроенная тема или «Своя» (заглушка, если пусто)."""
        if key in THEMES:
            return THEMES[key]
        return dict(CUSTOM_PALETTE) if CUSTOM_PALETTE else dict(CUSTOM_PLACEHOLDER)

    def _paint_theme_cards(self):
        """Обводки и подписи карточек тем. v1.4.12: выбранная тема — обводка
        СВОИМ акцентом и «✓ Имя» цветом акцента (раньше у всех был одинаковый
        белый ободок COLORS["fg"]), курсор — светлая нейтральная обводка,
        остальные — их border. v1.4.14: карточка «Своя» всегда с акцентной
        обводкой — заметность, как у акцентной кнопки редактора."""
        hover = getattr(self, "_hover_key", None)
        for k, c in self._theme_cards.items():
            pal = self._pal_of(k)
            if k == self.theme_key or k == CUSTOM_KEY:
                ring = pal["accent"]
            elif k == hover:
                ring = pal["fg_secondary"]
            else:
                ring = pal["border"]
            try:
                c.configure(highlightbackground=ring, highlightcolor=ring)
                label = self._theme_label(k)
                self._theme_name_labels[k].configure(
                    text=("✓ " + label) if k == self.theme_key else label,
                    fg=pal["accent"] if k == self.theme_key
                    else pal["fg_secondary"])
            except tk.TclError:
                pass

    def _theme_label(self, key):
        # Названия тем дублируются строками мастера, чтобы не тянуть I18N из main
        names = {
            "ru": {"dark": "Тёмная", "black": "Чёрная (OLED)", "light": "Светлая",
                   "latte": "Латте", "ocean": "Океан", "sunset": "Синтвейв",
                   "forest": "Лес", "gta6": "GTA VI", "cyber": "Киберпанк",
                   "garland": "Гирлянда", "candycane": "Палочка-конфета",
                   "snow": "Снежная", "mandarin": "Мандариновая",
                   "nynight": "Новогодняя ночь", "custom": "Своя тема"},
            "en": {"dark": "Dark", "black": "Black (OLED)", "light": "Light",
                   "latte": "Latte", "ocean": "Ocean", "sunset": "Synthwave",
                   "forest": "Forest", "gta6": "GTA VI", "cyber": "Cyberpunk",
                   "garland": "Garland", "candycane": "Candy Cane",
                   "snow": "Snowy", "mandarin": "Tangerine",
                   "nynight": "New Year Night", "custom": "Custom theme"},
        }
        return names.get(self.lang, names["ru"]).get(key, key)

    def _card_click(self, key):
        def handler(_e):
            if key == CUSTOM_KEY and not CUSTOM_PALETTE:
                self._open_editor()   # ещё не собрана — клик открывает редактор
                return "break"
            self.theme_key = key
            apply_theme(key)          # живой предпросмотр: весь мастер перекрашивается
            self._repaint()
            return "break"
        return handler

    # ------------------------------------------------------------
    # Шаг 1: язык — две карточки
    # ------------------------------------------------------------
    def _build_step_lang(self):
        f = self._dereg(tk.Frame(self.content), bg="bg")
        head = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                            font=ui_font(13, "bold"), anchor="w"),
                           bg="bg", fg="fg")
        head.pack(anchor="w", pady=(0, 2))
        hint = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                            font=ui_font(9), anchor="w", justify="left"),
                           bg="bg", fg="fg_secondary")
        hint.pack(anchor="w", pady=(0, 14))
        self._t2_head, self._t2_hint = head, hint

        row = self._dereg(tk.Frame(f), bg="bg")
        row.pack()
        self._lang_cards = {}
        for key, flag, name, sub in (
            ("ru", "🇷🇺", "Русский", "lang_ru_sub"),
            ("en", "🇺🇸", "English", "lang_en_sub"),
        ):
            card = tk.Frame(row, bg=COLORS["bg_secondary"], width=200, height=130, cursor="hand2",
                            highlightthickness=2, highlightbackground=COLORS["border"],
                            highlightcolor=COLORS["border"])
            card.pack(side=tk.LEFT, padx=(0, 14))
            card.pack_propagate(False)
            tk.Label(card, text=flag, bg=COLORS["bg_secondary"], font=self.flag_font).pack(pady=(16, 2))
            nm = tk.Label(card, text=name, bg=COLORS["bg_secondary"], fg=COLORS["fg"],
                          font=ui_font(12, "bold"))
            nm.pack()
            sb = tk.Label(card, text=self.L(sub), bg=COLORS["bg_secondary"],
                          fg=COLORS["fg_secondary"], font=ui_font(8))
            sb.pack(pady=(2, 0))
            self._lang_cards[key] = (card, nm, sb)
            card.bind("<Button-1>", self._lang_click(key))
            card.bind("<Enter>", self._lang_hover(key))
            card.bind("<Leave>", self._lang_hover(None))

        self._theme_ui_hooks.append(self._paint_lang_cards)
        self._paint_lang_cards()
        return f

    def _lang_hover(self, key):
        def handler(_e):
            self._hover_lang = key
            self._paint_lang_cards()
            return None
        return handler

    def _paint_lang_cards(self):
        """Обводка языковых карточек: выбранная — акцент, курсор — светлый
        нейтральный (v1.4.12), остальные — border."""
        hover = getattr(self, "_hover_lang", None)
        for k, (c, _nm, _sb) in self._lang_cards.items():
            if k == self.lang:
                ring = COLORS["accent"]
            elif k == hover:
                ring = COLORS["fg_secondary"]
            else:
                ring = COLORS["border"]
            try:
                c.configure(highlightbackground=ring, highlightcolor=ring)
            except tk.TclError:
                pass

    def _lang_click(self, key):
        def handler(_e):
            if self.lang != key:
                self.lang = key
                self._update_texts()   # все строки мастера мгновенно на новом языке
            self._repaint()
            return "break"
        return handler

    # ------------------------------------------------------------
    # Шаг 3: дополнительно
    # ------------------------------------------------------------
    def _build_step_extra(self):
        f = self._dereg(tk.Frame(self.content), bg="bg")
        self._t3_head = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                                    font=ui_font(13, "bold"), anchor="w"),
                                    bg="bg", fg="fg")
        self._t3_head.pack(anchor="w", pady=(0, 12))

        self.var_icons = tk.BooleanVar(value=self.icon_mode == "emoji")
        self.chk_icons = self._dereg(tk.Checkbutton(f, variable=self.var_icons, anchor="w",
                                     bg=COLORS["bg"], fg=COLORS["fg"],
                                     selectcolor=COLORS["bg_tertiary"],
                                     activebackground=COLORS["bg"], activeforeground=COLORS["fg"],
                                     highlightthickness=0, font=ui_font(10)),
                                     bg="bg", fg="fg", selectcolor="bg_tertiary",
                                     activebackground="bg", activeforeground="fg")
        self.chk_icons.pack(fill="x", pady=3)

        crow = self._dereg(tk.Frame(f), bg="bg")
        crow.pack(fill="x", pady=(8, 3))
        self._t3_cache = self._dereg(tk.Label(crow, text="", bg=COLORS["bg"], fg=COLORS["fg"],
                                     font=ui_font(10)),
                                     bg="bg", fg="fg")
        self._t3_cache.pack(side=tk.LEFT, padx=(0, 8))
        self.var_cache = tk.IntVar(value=self.cache_limit)
        self.sp_cache = self._dereg(tk.Spinbox(crow, from_=50, to=5000, increment=50,
                                    textvariable=self.var_cache, width=7, relief=tk.FLAT,
                                    bg=COLORS["bg_tertiary"], fg=COLORS["fg"],
                                    buttonbackground=COLORS["bg_tertiary"],
                                    insertbackground=COLORS["fg"], font=ui_font(10)),
                                    bg="bg_tertiary", fg="fg",
                                    buttonbackground="bg_tertiary", insertbackground="fg")
        self.sp_cache.pack(side=tk.LEFT, ipady=3)

        self.var_keep = tk.BooleanVar(value=self.keep_audio)
        self.chk_keep = self._dereg(tk.Checkbutton(f, variable=self.var_keep, anchor="w",
                                    bg=COLORS["bg"], fg=COLORS["fg"],
                                    selectcolor=COLORS["bg_tertiary"],
                                    activebackground=COLORS["bg"], activeforeground=COLORS["fg"],
                                    highlightthickness=0, font=ui_font(10), justify="left"),
                                    bg="bg", fg="fg", selectcolor="bg_tertiary",
                                    activebackground="bg", activeforeground="fg")
        self.chk_keep.pack(fill="x", pady=(6, 3))

        # v1.4.12: строка итога — на последнем шаге видно, что сохранится
        self._t3_summary = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                     font=ui_font(10), anchor="w", justify="left"),
                                     bg="bg", fg="fg_secondary")
        self._t3_summary.pack(anchor="w", pady=(10, 0))

        self._t3_note = self._dereg(tk.Label(f, text="", bg=COLORS["bg"], fg=COLORS["fg_secondary"],
                                    font=ui_font(9), anchor="w", justify="left"),
                                    bg="bg", fg="fg_secondary")
        self._t3_note.pack(anchor="w", pady=(16, 0))
        return f

    # ------------------------------------------------------------
    # Навигация
    # ------------------------------------------------------------
    def _show_step(self, idx):
        self.step = max(0, min(idx, len(self.frames) - 1))
        for i, f in enumerate(self.frames):
            if i == self.step:
                f.tkraise()
        self.step_lbl.configure(text=self.L("step_of").format(self.step + 1, len(self.frames)))
        self.btn_back.configure(state=("normal" if self.step > 0 else "disabled"))
        self.btn_next.configure(text=self.L("finish") if self.step == len(self.frames) - 1
                                else self.L("next"))
        # Подсветка боковой панели: пройденные галочкой-цветом, текущий акцентом
        for i, (num, lbl) in enumerate(self.step_rows):
            if i < self.step:
                num.configure(text="✓", fg=COLORS["accent"], bg=COLORS["bg_secondary"])
                lbl.configure(fg=COLORS["fg_secondary"], bg=COLORS["bg_secondary"])
            elif i == self.step:
                num.configure(text=str(i + 1), fg=COLORS["accent_fg"], bg=COLORS["accent"])
                lbl.configure(fg=COLORS["fg"], bg=COLORS["bg_secondary"])
            else:
                num.configure(text=str(i + 1), fg=COLORS["fg_secondary"], bg=COLORS["bg_secondary"])
                lbl.configure(fg=COLORS["fg_secondary"], bg=COLORS["bg_secondary"])
        self._update_texts()

    def _back(self):
        self._show_step(self.step - 1)

    def _next(self):
        if self.step < len(self.frames) - 1:
            self._show_step(self.step + 1)
        else:
            self._finish()

    # ------------------------------------------------------------
    # Финиш / отмена
    # ------------------------------------------------------------
    def _collect(self):
        """Собирает выбор мастера в конфиг (без записи на диск)."""
        self.cfg["lang"] = self.lang
        self.cfg.setdefault("ui", {})
        self.cfg["ui"]["theme"] = self.theme_key
        self.cfg["ui"]["icon_mode"] = "emoji" if self.var_icons.get() else "plain"
        try:
            self.cfg["cache_limit_mb"] = max(50, min(5000, int(self.var_cache.get())))
        except Exception:
            self.cfg["cache_limit_mb"] = 500
        self.cfg["cache"] = {"keep_audio_on_exit": bool(self.var_keep.get())}
        return self.cfg

    def _finish(self):
        cfg = self._collect()
        cfg["setup_done"] = True
        save_config(cfg)
        cache_manager.set_limit(cfg.get("cache_limit_mb", 500))
        log_info(f"[WIZARD] Готово: theme={self.theme_key} lang={self.lang} "
                 f"icons={cfg['ui']['icon_mode']} cache={cfg.get('cache_limit_mb')}MB "
                 f"keep_audio={cfg['cache']['keep_audio_on_exit']}")
        self.finished = True
        self.root.quit()

    def _cancel(self):
        # Отказ = не nag-ить при каждом старте: setup_done ставится,
        # остальное остаётся как было (дефолты на первом старте).
        try:
            cfg = load_config()
            cfg["setup_done"] = True
            save_config(cfg)
            log_info("[WIZARD] Отменён — setup_done=True, настройки по умолчанию")
        except Exception as e:
            log_error("Wizard cancel", e)
        self.finished = False
        self.root.quit()

    # ------------------------------------------------------------
    # Живая перекраска (предпросмотр темы) и смена языка
    # ------------------------------------------------------------
    def _repaint(self):
        for w, spec in list(self._themed):
            try:
                if w.winfo_exists():
                    w.configure(**{k: COLORS[role] for k, role in spec.items()})
            except tk.TclError:
                pass
            except Exception as e:
                log_error("Wizard repaint", e)
        for hook in list(self._theme_ui_hooks):
            try:
                hook()
            except tk.TclError:
                pass
        self._update_texts()

    def _update_texts(self):
        self.root.title(self.L("title"))
        self.side_app.configure(text=self.L("app"))
        self.side_sub.configure(text=self.L("subtitle"))
        self.step_lbl.configure(text=self.L("step_of").format(self.step + 1, len(self.frames)))
        self.btn_cancel.configure(text=self.L("cancel"))
        self.btn_back.configure(text=self.L("back"))
        self.btn_next.configure(text=self.L("finish") if self.step == len(self.frames) - 1
                                else self.L("next"))
        # Шаг 2 (тема)
        self._t1_head.configure(text=self.L("t1_head"))
        self._t1_hint.configure(text=self.L("t1_hint"))
        if hasattr(self, "_btn_cust"):
            self._btn_cust.configure(text=self.L("t1_cust_btn"))
        # Шаг 1 (язык)
        self._t2_head.configure(text=self.L("t2_head"))
        self._t2_hint.configure(text=self.L("t2_hint"))
        # Шаг 3
        self._t3_head.configure(text=self.L("t3_head"))
        self.chk_icons.configure(text=self.L("t3_icons"))
        self._t3_cache.configure(text=self.L("t3_cache"))
        self.chk_keep.configure(text=self.L("t3_keep"))
        self._t3_note.configure(text=self.L("t3_note"))
        # Названия тем на карточках (под язык) + ✓/обводки выбранной (v1.4.12)
        self._paint_theme_cards()
        self._paint_lang_cards()
        # строка итога на шаге 3 (v1.4.12)
        if hasattr(self, "_t3_summary"):
            self._t3_summary.configure(text=self.L("t3_summary").format(
                self._theme_label(self.theme_key),
                {"ru": {"ru": "русский", "en": "English"},
                 "en": {"ru": "Russian", "en": "English"}}[self.lang][self.lang]))
        # подписи языковых карточек
        for k, (_c, nm, sb) in self._lang_cards.items():
            nm.configure(text="Русский" if k == "ru" else "English")
            sb.configure(text=self.L("lang_ru_sub" if k == "ru" else "lang_en_sub"))
        # боковая панель: названия шагов
        for i, (_key, ru, en) in enumerate(STEPS):
            if i < len(self.step_rows):
                _num, lbl = self.step_rows[i]
                lbl.configure(text=ru if self.lang == "ru" else en)


def needs_setup(cfg):
    """True, если мастеру пора показаться (нет флага setup_done)."""
    return not bool(cfg.get("setup_done"))


def run_wizard(root, app_version=None, editor_cb=None):
    """Показать мастера в данном Tk-корне и вернуть True, если дошёл до «Готово».
    app_version: версия плеера для подписи в подвале (main.py передаёт свой VERSION;
    None — остаётся дефолт WIZ_VERSION, актуальный на момент релиза мастера).
    editor_cb: открывашка редактора «Своей темы» из main.py —
    lambda host: LRed._open_custom_theme_editor(host) (v1.4.14)."""
    w = SetupWizard(root, app_version=app_version, editor_cb=editor_cb)
    root.mainloop()
    return w.finished
