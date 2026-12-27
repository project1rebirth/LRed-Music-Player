"""
Юнит-тесты системы тем LRed (с v1.3.17):
1) в каждой теме есть ВСЕ обязательные ключи и корректные hex-цвета
2) читабельность: контраст fg/bg по WCAG-подобной формуле
3) apply_theme мутирует COLORS, next_theme ходит по кругу
4) бренд-цвета сервисов не зависят от темы
5) валидатор validate_theme не пропускает битые палитры
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player"))

import themes as TH

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))

# 1. Полнота палитр
check("14 тем в реестре (9 классических + 5 новогодних v1.4.11)", len(TH.THEMES) == 14, str(list(TH.THEMES.keys())))
check("THEME_ORDER совпадает с THEMES", set(TH.THEME_ORDER) == set(TH.THEMES.keys()))
check("THEME_ORDER без дублей", len(TH.THEME_ORDER) == len(set(TH.THEME_ORDER)))
for key, pal in TH.THEMES.items():
    problems = TH.validate_theme(pal)
    check(f"тема {key}: валидна", not problems, "; ".join(problems))

# 2. Контраст основных пар выше порога (уже в validate_theme, но проверим пороги явно)
for key, pal in TH.THEMES.items():
    r = TH.contrast_ratio(pal["fg"], pal["bg"])
    check(f"{key}: контраст fg/bg >= 4.5", r >= 4.5, f"{r:.2f}")
    r2 = TH.contrast_ratio(pal["fg_secondary"], pal["bg_secondary"])
    check(f"{key}: контраст fg2/bg2 >= 3.0", r2 >= 3.0, f"{r2:.2f}")

# 3. Зебра: цвет строго другой и виден глазу (1.02+), но не кричит (<=1.4)
for key, pal in TH.THEMES.items():
    zr = TH.contrast_ratio(pal["zebra"], pal["bg_secondary"])
    check(f"{key}: зебра отличима от фона списка", pal["zebra"].lower() != pal["bg_secondary"].lower())
    check(f"{key}: зебра мягкая (1.02..1.4)", 1.02 <= zr <= 1.4, f"{zr:.3f}")

# 4. apply_theme мутирует COLORS main.py
import main as M
check("apply_theme(light) -> COLORS.bg", TH.apply_theme("light") and M.COLORS["bg"] == TH.THEMES["light"]["bg"])
check("apply_theme(bogus) -> False", TH.apply_theme("нет такой") is False)
check("COLORS после фейка не изменился", M.COLORS["bg"] == TH.THEMES["light"]["bg"])

# 5. next_theme по кругу
check("next(light)=latte", TH.next_theme("light") == "latte")
check("next(latte)=ocean", TH.next_theme("latte") == "ocean")
check("next(forest)=gta6", TH.next_theme("forest") == "gta6")
check("next(gta6)=cyber", TH.next_theme("gta6") == "cyber")
check("next(cyber)=garland (новогодний блок)", TH.next_theme("cyber") == "garland")
check("next(garland)=candycane", TH.next_theme("garland") == "candycane")
check("next(candycane)=snow", TH.next_theme("candycane") == "snow")
check("next(snow)=mandarin", TH.next_theme("snow") == "mandarin")
check("next(mandarin)=nynight", TH.next_theme("mandarin") == "nynight")
check("next(nynight)=dark (замыкание круга)", TH.next_theme("nynight") == "dark")
check("next(bogus)=dark (безопасно)", TH.next_theme("bogus") == "dark")

# 5а. Новогодний блок (v1.4.11): 5 тем одним куском в конце круга
check("новогодний блок: 5 тем подряд в конце THEME_ORDER",
      TH.THEME_ORDER[-5:] == ("garland", "candycane", "snow", "mandarin", "nynight"))
check("новогодний блок: разные акценты (5 представлений праздника)",
      len({TH.THEMES[k]["accent"].lower() for k in ("garland", "candycane", "snow", "mandarin", "nynight")}) == 5)
check("среди новогодних есть и тёмные, и светлые",
      len({TH._lum(TH.THEMES[k]["bg"]) > 0.4
          for k in ("garland", "candycane", "snow", "mandarin", "nynight")}) == 2)

# 6. Бренд-цвета не зависят от темы: 8 сервисов (v1.3.20 + HearThis/ccMixter), все hex
check("BRAND_COLORS: 8 сервисов", len(TH.BRAND_COLORS) == 8)
check("бренды hex", all(str(v).startswith("#") for v in TH.BRAND_COLORS.values()))

# 7. src_badges() в main.py: бейджи берут адаптированные варианты сервисных
#    цветов ТЕКУЩЕЙ темы (в dark/light accent = фирменный SoundCloud-оранжевый)
import importlib
importlib.reload(M)
_palette_before = dict(TH.COLORS)
check("src_badges(): 8 бейджей", len(M.src_badges()) == 8)
TH.apply_theme("light")
check("SC бейдж (light) = бренд-оранжевый",
      M.src_badges()["soundcloud"][1] == TH.BRAND_COLORS["soundcloud"])
TH.apply_theme("ocean")
_ocean_badge = M.src_badges()["soundcloud"][1]
check("SC бейдж на ocean = акцент темы (живая перекраска)",
      _ocean_badge == TH.COLORS["accent"] and _ocean_badge != TH.BRAND_COLORS["soundcloud"])
TH.COLORS.clear(); TH.COLORS.update(_palette_before)  # вернуть состояние скрипта
check("src_badges(): возврат к прежней палитре",
      M.src_badges()["soundcloud"][1] == _palette_before["accent"])

# 8. Валидатор ловит битые палитры
bad = dict(TH.THEMES["dark"])
del bad["accent"]
check("validate: ловит отсутствие ключа", any("accent" in p for p in TH.validate_theme(bad)))
bad2 = dict(TH.THEMES["dark"])
bad2["fg"] = "#gggggg"
check("validate: ловит не-hex", any("не hex" in p for p in TH.validate_theme(bad2)))
bad3 = dict(TH.THEMES["dark"])
bad3["fg"] = "#101010"  # почти как фон — нечитабельно
check("validate: ловит низкий контраст", any("контраст" in p for p in TH.validate_theme(bad3)))

# 9. Новые темы v1.3.17: латте — светлая, киберпанк — тёмная; не путаются местами
check("latte: светлая (bg светлее fg)",
      TH.contrast_ratio(TH.THEMES["latte"]["fg"], TH.THEMES["latte"]["bg"]) > 7)
check("cyber: тёмная с кислотным акцентом",
      TH.THEMES["cyber"]["bg"] in ("#070b09",)
      and TH.THEMES["cyber"]["accent"].lower() == "#00e87b")
check("14 тем дают 14 разных bg (сетка галереи не имеет повторов)",
      len({pal["bg"].lower() for pal in TH.THEMES.values()}) == 14)

# 10. v1.4.5 unslop-бар (референс heydamir/unslop, tokens.md):
#     muted-текст >= 4.5:1 на каждой поверхности; текст на акценте >= 4.5:1
for key, pal in TH.THEMES.items():
    for surf in ("bg", "bg_secondary", "bg_tertiary", "btn_bg", "btn_hover", "zebra", "progress_bg"):
        r = TH.contrast_ratio(pal["fg_secondary"], pal[surf])
        check(f"{key}: muted на {surf} >= 4.5 (unslop)", r >= 4.5, f"{r:.2f}")
    ra = TH.contrast_ratio(pal["accent_fg"], pal["accent"])
    check(f"{key}: текст на акценте >= 4.5 (unslop)", ra >= 4.5, f"{ra:.2f}")
    rh = TH.contrast_ratio(pal["accent_fg"], pal["accent_hover"])
    check(f"{key}: текст на акцент-hover >= 4.5 (unslop)", rh >= 4.5, f"{rh:.2f}")
# валидатор отвергает просадку ниже unslop-бара (защита от отката)
bad_acc = dict(TH.THEMES["dark"])
bad_acc["accent_fg"] = "#ffffff"  # белое на оранжевом = 3.21 < 4.5
check("validate: ловит текст на акценте ниже unslop-бара",
      any("accent_fg/accent" in p for p in TH.validate_theme(bad_acc)),
      str(TH.validate_theme(bad_acc)))
bad_mut = dict(TH.THEMES["ocean"])
bad_mut["fg_secondary"] = "#5a6270"  # светлый muted на тёмном ocean < 4.5
check("validate: ловит muted ниже unslop-бара на raised-поверхности",
      any("fg_secondary" in p for p in TH.validate_theme(bad_mut)),
      str(TH.validate_theme(bad_mut)))

# 11. Новогодние темы v1.4.11: локализованы в ru И en (иначе _theme_name упадёт)
_ny = ("garland", "candycane", "snow", "mandarin", "nynight")
check("I18N ru: все 5 новогодних тем подписаны",
      all(f"theme_{k}" in M.I18N["ru"] for k in _ny))
check("I18N en: все 5 новогодних тем подписаны",
      all(f"theme_{k}" in M.I18N["en"] for k in _ny))
check("подписи новогодних тем не совпадают с ключами (не 'garland')",
      all(M.I18N["ru"][f"theme_{k}"].lower() != k for k in _ny))

print(f"\n===== ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} =====")
for f in FAIL:
    print("  FAIL:", f)
sys.exit(1 if FAIL else 0)
