"""Стенд №3: mixer.music.play() при pending-очереди queue() (гонка replay_current).

Проверяем, что делает SDL, когда play() зовётся:
  A) за 0.3 с до конца файла (очередь ещё жива, музыка играет);
  B) сразу после конца (busy=False, очередь не потреблена);
  C) как B, но play() зовём ДВАЖДЫ с интервалом (двойной on_track_end).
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
F = os.path.join(CACHE, "a.mp3")
if not os.path.exists(F):
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
                    "-ar", "44100", "-ac", "2", "-b:a", "192k", F],
                   check=True, capture_output=True)

case = sys.argv[1]
T0 = time.time()
def log(m):
    print(f"[{time.time()-T0:6.2f}s] {m}", flush=True)

mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)

def watch(seconds):
    prev_raw = None
    t_end = time.time() + seconds
    while time.time() < t_end:
        time.sleep(0.05)
        busy = mixer.music.get_busy()
        raw = mixer.music.get_pos()
        if busy and prev_raw is not None and raw < prev_raw - 500:
            log(f"  переход очереди: raw {prev_raw} -> {raw}")
        if busy:
            prev_raw = raw
        elif prev_raw is not None:
            log(f"  конец: busy=False raw={raw}")
            prev_raw = None
        if not busy:
            prev_raw = None

if case == "A":
    mixer.music.load(F); mixer.music.play(); mixer.music.queue(F)
    log("старт + очередь")
    time.sleep(2.7)          # до конца файла 0.3 с
    log("play() при живой очереди и игре")
    mixer.music.play()
    watch(10)

elif case == "B":
    mixer.music.load(F); mixer.music.play(); mixer.music.queue(F)
    log("старт + очередь")
    time.sleep(3.4)          # файл кончился ~3.0s; очередь ещё не потреблена? нет — потреблена
    log(f"play() после конца (busy={mixer.music.get_busy()})")
    mixer.music.play()
    watch(10)

elif case == "C":
    mixer.music.load(F); mixer.music.play(); mixer.music.queue(F)
    log("старт + очередь")
    time.sleep(3.4)
    log("play() #1")
    mixer.music.play()
    log("play() #2 (дубль через 0.6с)")
    time.sleep(0.6)
    mixer.music.play()
    watch(12)

mixer.music.stop(); mixer.quit()
