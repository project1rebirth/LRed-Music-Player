# -*- coding: utf-8 -*-
"""v1.4.12: разовая механическая замена кортежей font=(family, N[, weight])
на общие именованные шрифты ui_font(N[, weight]) — основа живой смены
шрифта интерфейса. После замены: py_compile + проверка, что старых
паттернов не осталось."""
import os
import py_compile
import re
import sys

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")

# (файл, [(паттерн, замена)], ожидаемое число замен)
TUPLE_RE = re.compile(r'font=\((?:self\.)?ui_family,\s*(\d+)\s*(,\s*"bold")?\)')
ITALIC_RE = re.compile(r'font=\(self\._family,\s*9,\s*"italic"\)')

jobs = [
    ("main.py", [
        (TUPLE_RE, lambda m: 'font=ui_font(%s%s)' % (m.group(1), m.group(2) or "")),
    ], 135),
    ("wizard.py", [
        (TUPLE_RE, lambda m: 'font=ui_font(%s%s)' % (m.group(1), m.group(2) or "")),
    ], 25),
    ("lyrics.py", [
        (TUPLE_RE, lambda m: 'font=ui_font(%s%s)' % (m.group(1), m.group(2) or "")),
        (ITALIC_RE, lambda m: 'font=ui_font(9, slant="italic")'),
    ], 10),
]

total = 0
for name, rules, expected in jobs:
    path = os.path.join(BASE, name)
    src = open(path, encoding="utf-8").read()
    n = 0
    for pat, repl in rules:
        src, k = pat.subn(repl, src)
        n += k
    # точечные замены tkfont.Font в lyrics._fonts() -> общие именованные шрифты
    if name == "lyrics.py":
        pairs = [
            ('tkfont.Font(family=self._family, size=11)', 'ui_font(11)'),
            ('tkfont.Font(family=self._family, size=13, weight="bold")', 'ui_font(13, "bold")'),
        ]
        for old, new in pairs:
            c = src.count(old)
            if c == 1:
                src = src.replace(old, new)
                n += c
            else:
                # уже заменено прошлым прогоном — осталось проверить отсутствие
                assert new in src or old not in src, "lyrics: %r" % old
    open(path, "w", encoding="utf-8").write(src)
    print("%s: %d замен (ожидалось %d)" % (name, n, expected))
    # идемпотентность: 0 замен допустимо, если старых паттернов уже нет
    if n == 0:
        leftovers = sum(p.search(src) is not None for p, _ in rules)
        if name == "lyrics.py":
            leftovers += sum(src.count(o) for o, _ in pairs) if False else 0
        if name != "lyrics.py":
            assert leftovers == 0, "%s: 0 замен, но %d старых паттернов осталось" % (name, leftovers)
    else:
        assert n == expected, "%s: %d != %d" % (name, n, expected)
    total += n

# остатков быть не должно
for name in ("main.py", "wizard.py", "lyrics.py"):
    src = open(os.path.join(BASE, name), encoding="utf-8").read()
    for bad in ("font=(self.ui_family", "font=(ui_family", "font=(self._family",
                "tkfont.Font(family=self._family"):
        assert bad not in src, "%s: остался %r" % (name, bad)

# компиляция
for name in ("main.py", "wizard.py", "lyrics.py", "icons.py"):
    py_compile.compile(os.path.join(BASE, name), doraise=True)
print("py_compile OK; всего замен:", total)
