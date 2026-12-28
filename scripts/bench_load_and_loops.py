"""Стенд №4: два решающих поведения SDL_mixer.
A) mixer.music.load(другой файл) + play: переживает ли старая pending-очередь?
   (гипотеза «скип»: клик по треку X, а через X играет старый queued Y)
B) play(loops=-1): как ведёт себя get_pos() на границах лупа — сброс или счёт дальше?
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
FA = os.path.join(CACHE, "a.mp3")  # 3 c, 440 Гц
FB = os.path.join(CACHE, "b.mp3")  # 3 c, 880 Гц
for p, freq in ((FA, 440), (FB, 880)):
    if not os.path.exists(p):
        subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=3",
                        "-ar", "44100", "-ac", "2", "-b:a", "192k", p],
                       check=True, capture_output=True)

case = sys.argv[1]
T0 = time.time()
def log(m): print(f"[{time.time()-T0:6.2f}s] {m}", flush=True)

mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)

def watch(seconds, note_reset=True):
    prev_raw = None
    t_end = time.time() + seconds
    while time.time() < t_end:
        time.sleep(0.05)
        busy = mixer.music.get_busy()
        raw = mixer.music.get_pos()
        if busy:
            if note_reset and prev_raw is not None and raw < prev_raw - 500:
                log(f"  raw reset: {prev_raw} -> {raw} (перешли на другой файл/луп)")
            prev_raw = raw
        elif prev_raw is not None:
            log(f"  busy=False (конец)")
            prev_raw = None

if case == "A":
    # играет A, очередь = B; клик по другому треку: load(A2=FB)+play
    mixer.music.load(FA); mixer.music.play(); mixer.music.queue(FB)
    log("A играет, очередь=B")
    time.sleep(1.0)
    log("клик по новому треку: load(B)+play (очередь B ещё pending)")
    mixer.music.load(FB); mixer.music.play()
    watch(8)

elif case == "B":
    mixer.music.load(FA)
    mixer.music.play(loops=-1)
    log("play(loops=-1), файл 3 c — смотрим get_pos() 10 c")
    prev_raw = None
    t_end = time.time() + 10
    while time.time() < t_end:
        time.sleep(0.1)
        busy = mixer.music.get_busy()
        raw = mixer.music.get_pos()
        if prev_raw is not None and raw < prev_raw - 500:
            log(f"  raw СБРОС: {prev_raw} -> {raw}")
        prev_raw = raw
    log(f"итог busy={mixer.music.get_busy()}")

mixer.music.stop(); mixer.quit()
