"""Стенд: поведение SDL-микшера на границе mixer.music.queue() — repeat_one.

Проверяем три гипотезы бага «loop песни скипается через несколько повторений»:
  1. get_busy() кратко падает в False в момент перехода на файл из queue()
     → _track_progress считает это «естественным концом» → on_track_end.
  2. get_pos() сбрасывается на переходе (на этом построен детект v1.4.6).
  3. mixer.music.play() (replay_current) при живой очереди queue():
     очередь выживает или затирается.
"""
import os
import subprocess
import sys
import time

os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import mixer

FFMPEG = "/usr/bin/ffmpeg"
CACHE = "/tmp/loopbench"
os.makedirs(CACHE, exist_ok=True)

# Тестовые файлы: 3-секундный mp3 и ogg (разные декодеры SDL)
for name, codec in (("a.mp3", ["-b:a", "192k"]), ("a.ogg", ["-q:a", "5"])):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        subprocess.run(
            [FFMPEG, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
             "-ar", "44100", "-ac", "2", *codec, p],
            check=True, capture_output=True)

f = sys.argv[1] if len(sys.argv) > 1 else os.path.join(CACHE, "a.mp3")
MODE = sys.argv[2] if len(sys.argv) > 2 else "queue"  # queue | play_race | loops

mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
print(f"file={f}  mode={MODE}")

mixer.music.load(f)
mixer.music.play()
start = time.time()

notbusy_hits = []      # (t, raw) моменты, когда get_busy()==False
transitions = []       # (t, raw_prev, raw_new) детект «raw сбросился»
prev_raw = None
prev_busy = True

if MODE == "loops":
    # режим loops=-1: mixer.music.play(loops=-1) сразу
    mixer.music.play(loops=-1)
else:
    mixer.music.queue(f)  # queue | play_race: очередь из того же файла

DURATION = 30  # секунд наблюдения (≈10 повторов 3-сек файла)
while time.time() - start < DURATION:
    time.sleep(0.02)  # опрос чаще, чем 0.5с в проде, — ловим каждый чих
    busy = mixer.music.get_busy()
    raw = mixer.music.get_pos()
    if not busy:
        notbusy_hits.append((round(time.time() - start, 3), raw))
    else:
        if prev_raw is not None and raw < prev_raw - 500:
            transitions.append((round(time.time() - start, 3), prev_raw, raw))
        prev_raw = raw
    prev_busy_t = busy

print(f"\nпереходов (raw reset): {len(transitions)}")
for t, pr, nw in transitions[:12]:
    print(f"  t={t}s  raw {pr} -> {nw}")
print(f"get_busy()==False: {len(notbusy_hits)} раз")
for t, raw in notbusy_hits[:12]:
    print(f"  t={t}s  raw={raw}")
mixer.music.stop()
mixer.quit()
