# -*- coding: utf-8 -*-
"""Живой замер ОЗУ плеера по этапам: старт / обложки / играющий трек / профиль."""
import os, sys, time, gc, threading
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ.setdefault("DISPLAY", ":98")
os.environ["MP_SETUP"] = "0"
sys.path.insert(0, "/home/z/my-project/music_player")

import psutil
PROC = psutil.Process()

def rss():
    return PROC.memory_info().rss / 1024 / 1024

def mark(label, prev=[None]):
    cur = rss()
    diff = "" if prev[0] is None else f"  ({cur - prev[0]:+6.1f} МБ от пред. шага)"
    print(f"{label:38s} RSS = {cur:7.1f} МБ{diff}")
    prev[0] = cur

mark("до импортов (python+psutil)")
t0 = time.time()
import main as M
import utils as U
mark("после импортов tkinter+pygame+PIL")
print(f"   импорты заняли {time.time()-t0:.1f} c")

app = M.LRed.__new__(M.LRed)
# Минимальная инициализация как в main(): root, API, менеджеры
import tkinter as tk
app.root = tk.Tk()
app.root.withdraw()
try:
    app._load_config_or_defaults = None
except Exception:
    pass
M.LRed.__init__(app) if False else None

mark("TK root создан (без полного __init__)")

# Полный запуск как в проде: основной класс целиком
app.root.destroy()
del app
gc.collect()

t1 = time.time()
full = M.LRed(tk.Tk())
mark("полный __init__ (старт плеера)")
print(f"   полный init занял {time.time()-t1:.1f} c")

# Поиск + обложки
try:
    res = full.search_manager.search("daft punk", limit=25) if hasattr(full, "search_manager") else []
except Exception as e:
    # ищем метод поиска у себя
    res = []
    for name in ("_do_search", "do_search", "_search"):
        if hasattr(full, name):
            try:
                getattr(full, name)("daft punk")
                break
            except Exception:
                pass
print("   поиск выполнен, результатов:", len(res))
time.sleep(2)
gc.collect()
mark("после поиска (8 источников, JSON)")

# Проигрывание трека (SC preview из выдачи — поищем playable)
played = False
tracks = getattr(full, "current_results", None) or res or []
for tr in tracks:
    try:
        src = tr.get("source")
        if src in ("soundcloud", "audius", "hearthis"):
            full.play_track(tr)
            played = True
            print("   играем:", tr.get("title", "?")[:40], "|", src)
            break
    except Exception as e:
        continue
time.sleep(6)
gc.collect()
mark("через 6с воспроизведения (если сработало: " + ("да" if played else "нет") + ")")

# Топ объектов по типам — что реально лежит в памяти
sizes = {}
for obj in gc.get_objects():
    k = type(obj).__name__
    if k in ("Track", "dict", "list", "str", "PhotoImage", "Image", "bytes", "tuple", "set", "Task", "Thread"):
        sizes[k] = sizes.get(k, 0) + 1
top = sorted(sizes.items(), key=lambda x: -x[1])[:10]
print("   топ типов объектов в куче:", ", ".join(f"{k}:{v}" for k, v in top))

threads = threading.enumerate()
print("   потоков живых:", len(threads), "-", ", ".join(t.name for t in threads)[:120])

try:
    full.root.destroy()
except Exception:
    pass
mark("после destroy (хвост)")
