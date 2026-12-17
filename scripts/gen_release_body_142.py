#!/usr/bin/env python3
"""Генератор patch_release_body_142.py из 141: версия, интро, «Что нового», English."""
import re

s = open("scripts/patch_release_body_141.py", encoding="utf-8").read()
s = s.replace('TOKEN = open("/tmp/.ghtoken").read().strip()',
              'TOKEN = __import__("os").environ.get("GH_TOKEN") or open("/tmp/.ghtoken").read().strip()')
s = s.replace('V = "1.4.1"', 'V = "1.4.2"')
s = s.replace('"""PATCH тела релиза v1.4.1', '"""PATCH тела релиза v1.4.2')

# 1) интро-строка (первое вхождение жирного v{V} в BODY)
m = re.search(r"\*\*v\{V\}: [^\n]+\n", s)
assert m, "intro line not found"
new_intro = ("**v{V}: нормальные иконки + отдельное окно «Эквалайзер и скорость»** — "
             "векторные иконки вместо юникод-глифов (тофу-«□» невозможен на любой системе) "
             "и один пункт «Звук» в пульте: эквалайзер и Nightcore/Slowed+Reverb в одном окне. "
             "32 проверки + мутационная проверка на v1.4.1.\n")
s = s[:m.start()] + new_intro + s[m.end():]

# 2) раздел «Что нового»: вставка пунктов v1.4.2 (+компактно v1.4.1) в начало
anchor = "## Что нового\n"
assert anchor in s
addition = (
    "- **v{V} — нормальные иконки (векторный набор)**: все кнопки интерфейса, вкладки и "
    "заголовки таблиц рисуются PIL'ом на 24-сетке с 4x-суперсэмплингом — единый стиль и "
    "толщина, чёткость на любом DPI, перекраска под тему на лету. Иконка не зависит от "
    "шрифтов системы: «квадратик-тофу» из v1.4.1 физически невозможен.\n"
    "- **v{V} — окно «Эквалайзер и скорость»**: одна кнопка с иконкой ползунков в пульте "
    "открывает отдельное окно — EQ (пресеты Выкл/Басы/Вокал/Рок/Электро/V-форма/Свои + "
    "НЧ/частота/ширина/СЧ/ВЧ в нормальном размере) и скорость/тон (0.75x–1.5x, −6..+6 "
    "полутонов, эхо slowed+reverb, пресеты Найткор/Slowed+Reverb/Сбросить). Параметры "
    "живут при закрытом окне; кнопка подсвечена, пока звук изменён; inline-ползунки из "
    "пульта убраны — транспорт стал чистым.\n"
    "- **v1.4.1 — поиск без дублей**: вбиваешь артиста (emoslut666) — каждая песня ровно "
    "один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).\n")
s = s.replace(anchor, anchor + addition, 1)

# 3) English-хвост (строка заканчивается терминатором f-string — сохраняем его)
m2 = re.search(r"\*English:\* [^\n]+", s)
assert m2, "english tail not found"
tail = m2.group(0)
trailing = '"""' if tail.rstrip().endswith('"""') else ""
new_en = ("*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). "
          "**v{V}: proper icons + separate EQ & Speed window** — all buttons, tabs and table "
          "headers use vector PIL icons (one style, recolored per theme, no more tofu boxes); "
          "one toolbar button opens a dedicated window with the equalizer and "
          "Nightcore/Slowed+Reverb controls (settings live even when the window is closed). "
          "Verified by a 32-check honest stand plus a mutation check against v1.4.1. "
          "**Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. "
          "macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."
          + trailing)
s = s[:m2.start()] + new_en + s[m2.end():]

open("scripts/patch_release_body_142.py", "w", encoding="utf-8").write(s)
print("patch_release_body_142.py written OK")
