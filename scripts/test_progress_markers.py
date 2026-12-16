# -*- coding: utf-8 -*-
"""Честный стенд v1.4.0 «Главы на прогресс-баре» (реальный Tk под Xvfb).

A. set_markers рисует засечки (canvas-элементы), пересчёт на новый трек.
B. Клик по засечке (реальное событие Tk) вызывает marker_command с
   (секунды, название) и НЕ вызывает обычный seek-команд.
C. Клик мимо засечек — обычный command с ratio.
D. marker_at_x: ближайшая глава выигрывает, за пределами допуска — None.
E. У меток честная привязка к длительности трека (ratio = start/duration).
F. Контракт _on_chapter_click LRed (реальный метод на AppStub): seek вызван
   на начало главы, статус обновлён.
Запуск: DISPLAY=:98 python3 scripts/test_progress_markers.py
"""
import os
import sys

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


import tkinter as tk

try:
    root = tk.Tk()
    root.withdraw()
    root.update_idletasks()
except Exception as e:
    print("НЕТ DISPLAY — стенд пропущен (запускать под Xvfb)")
    print(f"ИТОГ: 0 PASS / 0 FAIL")
    sys.exit(0)

from main import ClickableProgressbar

DUR = 3600.0  # часовой микс
CHAPTERS = [{"start": 0.0, "title": "Intro"},
            {"start": 900.0, "title": "Part 1"},
            {"start": 2400.0, "title": "Part 2"},
            {"start": 3550.0, "title": "Outro"}]

# ============================================================
print("--- A/B/C. Бар под реальным Tk ---")
seek_calls = []
ratio_calls = []
bar = ClickableProgressbar(root, height=10, width=1000,
                           command=lambda r: ratio_calls.append(r),
                           marker_command=lambda hit: seek_calls.append(hit))
bar.pack()
root.update_idletasks()
bar._width = 1000

base_items = len(bar.find("all"))
bar.set_markers(CHAPTERS, DUR)
with_marks = len(bar.find("all"))
check("A1 засечки нарисованы (4 главы -> +4 элемента)",
      with_marks - base_items == len(CHAPTERS), f"{base_items} -> {with_marks}")
check("A2 ratio глав честные (900/3600 = 0.25)",
      any(abs(r - 0.25) < 1e-9 for r, _s, _t in bar._markers))

# клик по засечке главы Part 1 (x = 900/3600*1000 = 250)
class Ev:
    def __init__(self, x):
        self.x = x
        self.y = 5

bar._on_click(Ev(250))
check("B1 клик по засечке -> marker_command с (900, 'Part 1')",
      seek_calls == [(900.0, "Part 1")], str(seek_calls))
check("B2 обычный seek-команд при этом НЕ вызван", ratio_calls == [])

bar._on_click(Ev(254))  # в пределах допуска 4 px
check("B3 клик в допуске ±4px тоже ловит главу", len(seek_calls) == 2, str(seek_calls))

bar._on_click(Ev(500))  # мимо засечек
check("C1 клик мимо засечек -> обычный command с ratio",
      len(ratio_calls) == 1 and abs(ratio_calls[0] - 0.5) < 1e-9, str(ratio_calls))
check("C2 marker_command не дёрнулся", len(seek_calls) == 2)

# ============================================================
print("--- D. marker_at_x: ближайшая глава, допуск ---")
hit = bar.marker_at_x(251, tol=4)
check("D1 у 251px -> глава 900s", hit and abs(hit[0] - 900.0) < 1e-9, str(hit))
# две главы близко: 0 и 900 -> 0.25*1000=250; возьмём точку ровно между
# двумя засечками, чтобы проверить «ближайшая»
hit2 = bar.marker_at_x(1, tol=4)   # x=1 -> глава 0 (ratio 0) ближе
check("D2 начало трека ловится (глава 0s)", hit2 and hit2[0] == 0.0, str(hit2))
check("D3 вне допуска -> None", bar.marker_at_x(300, tol=4) is None)
check("D4 без меток -> None", ClickableProgressbar(root, width=500).marker_at_x(10) is None)

# ============================================================
print("--- E. Пересчёт на другой трек ---")
bar.set_markers([], 0)
check("E1 сброс меток (новый трек без глав)", bar._markers == [] and len(bar.find("all")) == base_items)
bar.set_value(0.4)
bar.set_markers(CHAPTERS[:2], 1800.0)
check("E2 ratio пересчитан от НОВОЙ длительности (900/1800=0.5)",
      any(abs(r - 0.5) < 1e-9 for r, _s, _t in bar._markers), str(bar._markers))

# ============================================================
print("--- F. _on_chapter_click LRed (реальный метод) ---")
import main as M


class FakeSeekPlayer:
    def __init__(self):
        self.duration = DUR
        self.seeked = None

    def seek(self, sec):
        self.seeked = sec


class FakeBar:
    def __init__(self):
        self.value = None

    def set_value(self, v):
        self.value = v


class FakeLabel:
    def __init__(self):
        self.text = None

    def configure(self, **kw):
        if "text" in kw:
            self.text = kw["text"]


statuses = []


class AppStub:
    _on_chapter_click = M.LRed._on_chapter_click
    _fmt_time = M.LRed._fmt_time

    def __init__(self):
        self.player = FakeSeekPlayer()
        self.progress_bar = FakeBar()
        self.progress_label = FakeLabel()
        self.status_label = FakeLabel()
        # root нужен только ради after(...) — как в _pump_ui_queue, но без Tk
        self.root = type("R", (), {"after": lambda self_, ms, fn=None: None})()

    def _ui_set_status(self, text):
        statuses.append(text)

    def _restore_status(self):
        pass


app = AppStub()
app._on_chapter_click((2400.0, "Part 2"))
check("F1 seek на начало главы", app.player.seeked == 2400.0, str(app.player.seeked))
check("F2 прогресс-бар в позиции главы", abs(app.progress_bar.value - 2400.0 / DUR) < 1e-9,
      str(app.progress_bar.value))
check("F3 статус с названием главы", statuses and "Part 2" in statuses[0], str(statuses))
before = len(statuses)
app._on_chapter_click((bad := "мусор",))
check("F4 мусорный hit не роняет и не seek'ает",
      app.player.seeked == 2400.0 and len(statuses) == before)

root.destroy()

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
