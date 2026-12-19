#!/usr/bin/env python3
"""Empirical probe: does pygame.mixer.music.queue() reset get_pos()?

Two tiny mp3 files, SDL dummy driver: play A, queue B, watch get_pos /
get_busy over time. The boundary-detection strategy for gapless depends
on this behavior.
"""
import os
import subprocess
import time

os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"

FFMPEG = None
try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception as e:
    print("no ffmpeg:", e)
    raise SystemExit(1)

os.makedirs("/tmp/gapless_probe", exist_ok=True)
A = "/tmp/gapless_probe/a.mp3"
B = "/tmp/gapless_probe/b.mp3"
# 3 s sine tone each, different frequencies
for path, freq in ((A, 440), (B, 880)):
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=3",
                    "-codec:a", "libmp3lame", "-q:a", "9", path], check=True,
                   capture_output=True)
    print(path, os.path.getsize(path), "bytes")

import pygame
from pygame import mixer
mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
mixer.music.load(A)
mixer.music.play()
mixer.music.queue(B)
print("queued B right after play(A)")
t0 = time.time()
events = []
while time.time() - t0 < 8.0:
    busy = mixer.music.get_busy()
    pos = mixer.music.get_pos()
    events.append((round(time.time() - t0, 2), busy, pos))
    time.sleep(0.25)

# print a compact timeline: detect resets (pos decreased while busy)
prev_pos = None
print("\ntimeline (t, busy, pos_ms):")
for t, busy, pos in events:
    reset = ""
    if prev_pos is not None and busy and pos < prev_pos - 50:
        reset = "  <-- POS RESET (queue switched)"
    print(f"  {t:5.2f}  busy={busy}  pos={pos}{reset}")
    prev_pos = pos if busy else prev_pos

busy_states = {b for _, b, _ in events}
print("\nbusy ever False in 8s:", False in busy_states)
