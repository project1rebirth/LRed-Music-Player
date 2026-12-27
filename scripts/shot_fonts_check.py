# -*- coding: utf-8 -*-
"""Скриншот-проверка выбора шрифта (v1.4.12), /tmp:
  settings_fonts_auto.png  — ⚙ с комбобоксом шрифта на «Авто»
  settings_fonts_nimbus.png — тот же ⚙ после живого выбора другого семейства
  main_font_switched.png   — главное окно с выбранным шрифтом (живая смена)
Запуск: DISPLAY=:77 SDL_AUDIODRIVER=dummy python3 scripts/shot_fonts_check.py
"""
import json
import os
import sys
import time

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
os.chdir(MUSIC)
os.environ["SDL_AUDIODRIVER"] = "dummy"

CFG = os.path.join(MUSIC, "config.json")
bak = open(CFG, "rb").read() if os.path.exists(CFG) else None
with open(CFG, "w", encoding="utf-8") as f:
    json.dump({"lang": "ru", "ui": {"theme": "dark", "icon_mode": "plain"},
               "volume": 72, "cache_limit_mb": 500, "setup_done": True,
               "metadata": {"source": "off"}}, f)

import icons
icons._UI_FAMILY = "Nimbus Sans L"

import tkinter as tk
from tkinter import ttk
import main as M

root = tk.Tk()
root.geometry("960x820+20+20")
mp = M.LRed(root)
root.update()


def pump(sec=0.5):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def grab(widget, path):
    pump(0.5)
    from PIL import ImageGrab
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    w, h = widget.winfo_width(), widget.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h),
                         xdisplay=os.environ.get("DISPLAY", ":77"))
    img.save(path)
    print("saved", path, img.size)


def open_settings():
    mp._open_settings()
    root.update()

    def desc(w):
        out = []
        for c in w.winfo_children():
            out.append(c)
            out.extend(desc(c))
        return out

    auto_lbl = mp.t("set_font_auto")
    best = None
    for w in root.winfo_children():
        if isinstance(w, tk.Toplevel):
            kids = desc(w)
            cmbs = [c for c in kids if isinstance(c, ttk.Combobox)
                    and auto_lbl in list(c.cget("values"))]
            if cmbs:
                best = (w, cmbs[0])
    assert best
    return best


win, font_cmb = open_settings()
root.update()
# прокрутить канву к низу, чтобы секция «Интерфейс» была в кадре
try:
    win.winfo_children()  # body
    canvas = None
    for w in win.winfo_children():
        for c in w.winfo_children():
            if isinstance(c, tk.Canvas):
                canvas = c
    if canvas is not None:
        canvas.yview_moveto(1.0)
        root.update()
except Exception as e:
    print("scroll skip:", e)
grab(win, "/tmp/settings_fonts_auto.png")

# живой выбор другого семейства прямо в предпросмотре
fams = list(font_cmb.cget("values"))
alt = next(f for f in fams if f != mp.t("set_font_auto"))
font_cmb.set(alt)
font_cmb.event_generate("<<ComboboxSelected>>")
root.update()
grab(win, "/tmp/settings_fonts_nimbus.png")

save = None

def desc2(w):
    out = []
    for c in w.winfo_children():
        out.append(c)
        out.extend(desc2(c))
    return out

for b in desc2(win):
    if isinstance(b, tk.Button) and str(b.cget("text")) == mp.t("set_save"):
        save = b
save.invoke()
root.update()
grab(root, "/tmp/main_font_switched.png")

root.destroy()
if bak is not None:
    open(CFG, "wb").write(bak)
print("DONE")
