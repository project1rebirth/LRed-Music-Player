"""Замер ОЗУ реального приложения v1.4.2 (база до оптимизаций RAM-задачи).
1) RSS после import main (без создания UI);
2) RSS после полного запуска UI (LRed(root)) + оседание 6 c;
3) вклад отдельных импортов: imageio_ffmpeg (в процессе уже или нет);
4) топ-20 модулей по размеру (sys.modules + deep size через getsizeof грубо).
Запуск: DISPLAY=:98 SDL_AUDIODRIVER=dummy python3 scripts/probe_rss_v142.py
"""
import os
import sys
import time

MUSIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, MUSIC)
os.chdir(MUSIC)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def rss_mb():
    with open("/proc/self/status") as f:
        for line in f:
            if line.startswith("VmRSS"):
                return int(line.split()[1]) / 1024
    return 0.0


base = rss_mb()
print(f"[1] bare python: {base:.1f} MB")

import main  # noqa: E402
m1 = rss_mb()
print(f"[2] import main: {m1:.1f} MB (дельта {m1 - base:.1f})")
print(f"    imageio_ffmpeg в процессе: {'imageio_ffmpeg' in sys.modules}")
print(f"    PIL в процессе: {'PIL' in sys.modules}")
print(f"    pygame в процессе: {'pygame' in sys.modules}")

# Полный запуск UI
root = main.tk.Tk()
app = main.LRed(root)
root.update_idletasks()
time.sleep(6)
root.update()
m2 = rss_mb()
print(f"[3] полный запуск UI: {m2:.1f} MB (дельта от import main: {m2 - m1:.1f})")

# Каков вклад imageio_ffmpeg (если вдруг не импортирован)
if "imageio_ffmpeg" not in sys.modules:
    from imageio_ffmpeg import get_ffmpeg_exe  # noqa: F401
    m3 = rss_mb()
    print(f"[4] +imageio_ffmpeg: {m3:.1f} MB (дельта {m3 - m2:.1f})")

# Топ-модули по RSS-вкладу грубо: замерим через sys.getsizeof поверх модулей
import gc  # noqa: E402
gc.collect()
m4 = rss_mb()
print(f"[5] после gc.collect(): {m4:.1f} MB (собрано {m2 - m4:.1f})")

# Пара циклов смены темы (перегенерация иконок) — растёт ли?
hooks = app._theme_ui_hooks
theme_names = list(main.THEME_ORDER)[:5]
for t in theme_names:
    try:
        main.apply_theme(t)
        for h in hooks:
            try:
                h()
            except Exception:
                pass
        root.update_idletasks()
    except Exception as e:
        print(f"    theme {t}: {e}")
m5 = rss_mb()
print(f"[6] после 5 смен темы: {m5:.1f} MB (дельта {m5 - m4:.1f})")
print(f"    vector cache entries: {len(__import__("icons")._VEC_CACHE) if hasattr(main.icons, '_VEC_CACHE') else 'n/a'}")

try:
    root.destroy()
except Exception:
    pass
print("OK")
