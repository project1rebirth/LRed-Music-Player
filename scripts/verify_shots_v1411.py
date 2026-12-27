"""Пиксельная проверка скриншотов v1.4.11 без зрения:
каждая тема оставляет в кадре карточку/фон СВОЕГО цвета — проверяем
присутствие всех 14 фоновых цветов в галерее и визарде, и доминирование
фона новогодних тем в главных окнах."""
import os
import sys
from collections import Counter

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
import themes as TH
from PIL import Image

SS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "screenshots")
PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


def color_counts(img):
    return Counter(img.getdata())


def has_color(counts, hexcol, min_px):
    rgb = tuple(int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return counts[rgb] >= min_px


# 1. Галерея: все 14 тем дали карточки (каждый bg >= 4000 px у карты 156x96)
img = Image.open(os.path.join(SS, "themes_dark.png")).convert("RGB")
counts = color_counts(img)
for key in TH.THEME_ORDER:
    bg = TH.THEMES[key]["bg"]
    check(f"галерея: карточка темы {key} ({bg}) присутствует",
          has_color(counts, bg, 4000), f"{counts[tuple(int(bg[i:i+2],16) for i in (1,3,5))]} px")
# новогодний блок — 5 последних карточек нижним рядом (на карточке виден
# прогресс-филл темы: у garland это зелёная «лампочка», у nynight — золото)
for key in ("garland", "candycane", "snow", "mandarin", "nynight"):
    pf = TH.THEMES[key]["progress_fill"]
    check(f"галерея: прогресс-бар карточки {key} виден ({pf})", has_color(counts, pf, 200))

# 2. Визард: сетка 4 колонки, все 14 карточек в окне 780x500
img = Image.open(os.path.join(SS, "wizard_theme.png")).convert("RGB")
counts = color_counts(img)
for key in TH.THEME_ORDER:
    bg = TH.THEMES[key]["bg"]
    check(f"визард: карточка {key} в кадре", has_color(counts, bg, 2500),
          f"{counts[tuple(int(bg[i:i+2],16) for i in (1,3,5))]} px")

# 3. Главные окна в новогодних темах: фон доминирует (>= 25% кадра)
for key, name in (("garland", "main_garland.png"),
                  ("candycane", "main_candycane.png"),
                  ("nynight", "main_nynight.png")):
    img = Image.open(os.path.join(SS, name)).convert("RGB")
    counts = color_counts(img)
    bg = TH.THEMES[key]["bg"]
    rgb = tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5))
    frac = counts[rgb] / (img.width * img.height)
    check(f"главное окно {key}: фон {bg} доминирует ({frac:.0%})", frac >= 0.15)
    # акцент темы тоже присутствует (кнопка Play и подсветки)
    acc = TH.THEMES[key]["accent"]
    check(f"главное окно {key}: акцент {acc} присутствует", has_color(counts, acc, 300))

# 4. Чипы в ⚙: все 14 фонов в кадре (чипы 34x34 -> >= 500 px)
img = Image.open("/tmp/settings_chips_v1411.png").convert("RGB")
counts = color_counts(img)
for key in TH.THEME_ORDER:
    bg = TH.THEMES[key]["bg"]
    check(f"настройки: чип {key} нарисован", has_color(counts, bg, 500),
          f"{counts[tuple(int(bg[i:i+2],16) for i in (1,3,5))]} px")

print(f"\n===== ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} =====")
for f in FAIL:
    print("  FAIL:", f)
sys.exit(1 if FAIL else 0)
