"""ПРОБА: даёт ли SDL dummy-драйвер настоящее РЕАЛЬНОЕ ВРЕМЯ для mixer.music?

Это фундамент честного теста lyrics: если get_pos() тикает в реальном времени,
тест может проверять синхронизацию подсветки по НАСТОЯЩЕМУ воспроизведению,
а не по ручной позиции.
"""
import os, sys, time, wave, array, math

SDL_AUDIODRIVER = "dummy"
os.environ["SDL_AUDIODRIVER"] = SDL_AUDIODRIVER

WAV = "/tmp/probe_song.wav"
SR = 8000
DUR = 165.0

def make_wav(path, dur):
    if os.path.exists(path) and abs(os.path.getsize(path) - int(dur) * SR * 2 - 44) < 1024:
        return os.path.getsize(path)
    a = array.array("h", bytes(int(dur) * SR * 2))
    for i in range(len(a)):
        t = i / SR
        # меняющаяся частота: слышно "движение" времени
        f = 300 + 200 * math.sin(2 * math.pi * t / 11.0)
        a[i] = int(9000 * math.sin(2 * math.pi * f * t))
    w = wave.open(path, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(a.tobytes())
    w.close()
    return os.path.getsize(path)

size = make_wav(WAV, DUR)
print(f"wav: {size} bytes ({size/1024:.0f} KB, need >=100 KB) -> {'OK' if size >= 100*1024 else 'TOO SMALL'}")

import pygame.mixer as mixer
mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
print("mixer OK:", mixer.get_init())

import mutagen
m = mutagen.File(WAV)
print("mutagen duration:", round(m.info.length, 2), "sec")

mixer.music.load(WAV)
mixer.music.play()
time.sleep(0.3)
print("busy after play:", mixer.music.get_busy())

p0 = mixer.music.get_pos()
t0 = time.time()
time.sleep(1.5)
p1 = mixer.music.get_pos()
t1 = time.time()
adv = (p1 - p0) / 1000.0
wall = t1 - t0
print(f"pos advanced {adv:.3f}s in {wall:.3f}s wall -> real-time: {abs(adv - wall) < 0.25}")

mixer.music.set_pos(72.0)
time.sleep(0.35)
pA = mixer.music.get_pos()
tA = time.time()
time.sleep(1.0)
pB = mixer.music.get_pos()
print(f"after seek(72): pos={pA/1000:.3f} (want ~72), "
      f"adv {(pB-pA)/1000:.3f}s in 1.0s wall -> seek+clock OK: {72 <= pA/1000 <= 73 and abs((pB-pA)/1000 - 1.0) < 0.25}")

mixer.music.stop(); mixer.music.unload(); mixer.quit()
print("PROBE DONE")
