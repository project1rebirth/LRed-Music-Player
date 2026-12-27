"""Пиксельная проверка скриншотов v1.4.12:
1) мандариновая тема «кожура и листик» — фон и акцент в главном окне,
   новая карточка в галерее/визарде/чипах;
2) фикс мастера — окно теперь ТЁМНОЕ при построении (баг v1.3.20–1.4.11:
   серый дефолт Tk до первого клика), фон темы #0f0f0f доминирует в кадре;
3) все 14 карточек тем присутствуют в галерее, визарде и чипах ⚙.
Запуск после scripts/shot_v1412.py (и наличия /tmp/settings_chips_v1412.png).
"""
import os
import sys
from collections import Counter

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
import themes as TH
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SS = os.path.join(ROOT, "docs", "screenshots")
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


def counts_of(path):
    return Counter(Image.open(path).convert("RGB").getdata())


def px(counts, hexcol):
    return counts[tuple(int(hexcol[i:i + 2], 16) for i in (1, 3, 5))]


# 1. Главное окно в «Мандариновой»: фон-кожура доминирует, акцент-мякоть есть,
#    «листик» прогресса виден
img = os.path.join(SS, "main_mandarin.png")
c = counts_of(img)
total = Image.open(img).width * Image.open(img).height
frac = px(c, TH.THEMES["mandarin"]["bg"]) / total
check(f"main mandarin: фон-кожура {TH.THEMES['mandarin']['bg']} доминирует ({frac:.0%})",
      frac >= 0.15)
check("main mandarin: акцент-мякоть присутствует",
      px(c, TH.THEMES["mandarin"]["accent"]) >= 300,
      f"{px(c, TH.THEMES['mandarin']['accent'])} px")
check("main mandarin: «листик» прогресса присутствует",
      px(c, TH.THEMES["mandarin"]["progress_fill"]) >= 100,
      f"{px(c, TH.THEMES['mandarin']['progress_fill'])} px")

# 2. Фикс мастера: тёмный фон доминирует (раньше кадр был серым Tk-дефолтом)
c = counts_of(os.path.join(SS, "wizard_theme.png"))
dark_bg = px(c, TH.THEMES["dark"]["bg"])
total = 780 * 500
check(f"фикс мастера: фон темы {TH.THEMES['dark']['bg']} доминирует "
      f"({dark_bg / total:.0%}, раньше — серый Tk)", dark_bg / total >= 0.10)
for key in TH.THEME_ORDER:
    check(f"визард: карточка {key} в кадре", px(c, TH.THEMES[key]["bg"]) >= 2500,
          f"{px(c, TH.THEMES[key]['bg'])} px")
check("визард: «✓» на выбранной теме (акцент dark присутствует на подписи)",
      px(c, TH.THEMES["dark"]["accent"]) >= 200, f"{px(c, TH.THEMES['dark']['accent'])} px")

# 3. Галерея: все 14 фонов + прогресс-филлы новогоднего блока
c = counts_of(os.path.join(SS, "themes_dark.png"))
for key in TH.THEME_ORDER:
    check(f"галерея: карточка {key} присутствует", px(c, TH.THEMES[key]["bg"]) >= 4000,
          f"{px(c, TH.THEMES[key]['bg'])} px")
for key in ("garland", "candycane", "snow", "mandarin", "nynight"):
    check(f"галерея: прогресс-филл {key} виден",
          px(c, TH.THEMES[key]["progress_fill"]) >= 200,
          f"{px(c, TH.THEMES[key]['progress_fill'])} px")

# 4. Чипы ⚙: все 14 фонов
c = counts_of("/tmp/settings_chips_v1412.png")
for key in TH.THEME_ORDER:
    check(f"настройки: чип {key} нарисован", px(c, TH.THEMES[key]["bg"]) >= 500,
          f"{px(c, TH.THEMES[key]['bg'])} px")

print(f"\n===== ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} =====")
for f in FAIL:
    print("  FAIL:", f)
sys.exit(1 if FAIL else 0)
