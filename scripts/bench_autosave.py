"""Замер реальной стоимости автосейва «что играет» (v1.4.16+) на низких
тах: полный конвейер save_config (json.dump + copy2 .bak + os.replace)
с реалистичным payload: очередь 50 треков + 200 записей позиций + все
секции конфига. Печатает время одной записи, байты на диск и проценты.
"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "music_player"))
os.chdir(os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "music_player"))

import utils as U

SBOX = tempfile.mkdtemp()
U.CONFIG_FILE = Path(SBOX) / "config.json"

# --- реалистичный «тяжёлый» конфиг: очередь 50 + позиции 200 ---
queue = [{"source": "local", "title": f"Very Long Track Name Number {i} "
          "(Remastered 2027 Edition)", "artist": "Some Artist Name Here",
          "url": f"/home/user/Music/Album/very_long_file_name_{i}.mp3",
          "duration": 200 + i} for i in range(50)]
positions = {f"key{i}|artist|title": round(60 + i * 1.7, 1) for i in range(200)}
cfg = {
    "volume": 0.7, "cache_limit_mb": 500, "setup_done": True,
    "playback": {"resume": True, "gapless": False, "restore_queue": True,
                 "remember_positions": True, "positions": positions,
                 "last": {"track": queue[0], "position": 1234.5,
                          "queue": queue, "idx": 7}},
    "ui": {"theme": "dark", "layout": "default"},
    "queue": {"loop": True, "prefetch_sec": 18},
}
for k, v in cfg["playback"]["positions"].items():
    cfg["playback"]["positions"][k] = v

U.save_config(cfg)
size = os.path.getsize(str(U.CONFIG_FILE))
print(f"config.json на диске: {size / 1024:.1f} KB (очередь 50 + позиции 200)")

# --- прогрев кэша страницы ---
for _ in range(3):
    U.save_config(cfg)

# --- замер времени (200 записей) ---
N = 200
t0 = time.perf_counter()
for _ in range(N):
    U.save_config(cfg)
dt = (time.perf_counter() - t0) / N * 1000

# --- байты на диск за одну запись (tmp + bak + replace) ---
written = 0
for fn in os.listdir(SBOX):
    p = os.path.join(SBOX, fn)
    written += os.path.getsize(p)

print(f"время одной записи save_config: {dt:.2f} мс (json.dump + .bak copy + replace)")
print(f"файлов в каталоге: {len(os.listdir(SBOX))}")

# --- доля CPU при автосейве раз в 30 с ---
print()
for interval, label in ((30, "бакет 30 с (v1.4.17)"), (10, "бакет 10 с (v1.4.16)")):
    saves_per_hour = 3600 / interval
    cpu_pct = dt / 1000 / interval * 100
    disk_mb_h = size * 2 * saves_per_hour / 1048576  # tmp + bak
    print(f"{label}: {saves_per_hour:.0f} записей/час | "
          f"CPU {cpu_pct:.3f}% одного ядра | диск ~{disk_mb_h:.2f} MB/час")

# --- SSD-износ за год слушания по 4 часа в день ---
per_day = size * 2 * (3600 / 30) * 4
per_year = per_day * 365 / 1048576
print(f"SSD-износ (4 ч/день, 30 с бакет): ~{per_year / 1024:.3f} GB/год "
      f"(ресурс типового SSD 256 GB TLC ≈ 150 TBW)")

shutil.rmtree(SBOX, ignore_errors=True)
