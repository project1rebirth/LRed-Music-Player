"""Подбор палитр новогодних тем v1.4.11: прогон кандидатов через
validate_theme из themes.py (все пары контраста), вывод проблем."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "music_player"))
import themes as TH

# Кандидаты: 5 новогодних тем («не одна тема — у каждого много представлений»)
CANDIDATES = {
    # 1. Гирлянда: зимняя ночь + янтарный свет лампочек, зелёная лампа в прогрессе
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
    # 2. Палочка-конфета: красно-белая полосата, светлая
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
    # 3. Снежная: светлый иней, ледяной синий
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
    # 4. Мандариновая: хвоя + мандарины (тёплая новогодняя)
    "mandarin": {
        "bg": "#0d1f18", "bg_secondary": "#142b21", "bg_tertiary": "#1d3a2c",
        "fg": "#eef7f0", "fg_secondary": "#92b7a2",
        "accent": "#ff9a2e", "accent_fg": "#261503", "accent_hover": "#ffae4f",
        "accent_bc": "#4fc3f7", "accent_yt": "#ff6b6b", "accent_dz": "#b8e986",
        "accent_it": "#f78ac1", "accent_au": "#a48dff",
        "accent_hh": "#f26284", "accent_cc": "#62c89a",
        "border": "#2f5342", "hover": "#1a3226",
        "selection": "#2f5a45", "selection_fg": "#eef7f0",
        "btn_bg": "#16291f", "btn_hover": "#1c362a", "btn_active": "#234434",
        "progress_bg": "#1d3a2c", "progress_fill": "#ff9a2e", "zebra": "#112619",
    },
    # 5. Новогодняя ночь: глубокий индиго + серебро, золото курантов в прогрессе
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

bad = 0
for key, pal in CANDIDATES.items():
    problems = TH.validate_theme(pal)
    if problems:
        bad += 1
        print(f"[FAIL] {key}:")
        for p in problems:
            print(f"   - {p}")
    else:
        # покажем запас по самым жёстким парам
        r = TH.contrast_ratio
        print(f"[OK]   {key}  accent_fg/accent={r(pal['accent_fg'], pal['accent']):.2f}  "
              f"accent_fg/hover={r(pal['accent_fg'], pal['accent_hover']):.2f}  "
              f"fg2/progress_bg={r(pal['fg_secondary'], pal['progress_bg']):.2f}")
sys.exit(1 if bad else 0)
