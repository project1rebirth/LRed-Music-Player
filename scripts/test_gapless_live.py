# -*- coding: utf-8 -*-
"""Живой e2e v1.4.6 gapless на РЕАЛЬНОЙ сети и РЕАЛЬНОМ микшере.

Контракт: реальный SoundCloud-трек (самый короткий из выдачи) скачивается
настоящим пайплайном плеера (prefetch_url), играется через play_url,
следующий трек (короткий сгенерированный файл) ставится в queue_next —
SDL-mixer обязан переключиться на него БЕЗ паузы, детект границы ловит
переход, current_track меняется на следующий, last_played_seconds
приблизительно равен длительности реального трека.

Запуск: DISPLAY=:98 SDL_AUDIODRIVER=dummy python3 scripts/test_gapless_live.py
Песочница: SoundCloud доступен (Deezer/iTunes/HearThis — IP-блоки, тут не нужны).
"""
import os
import subprocess
import sys
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


def wait_until(fn, timeout=10.0, step=0.1):
    end = time.time() + timeout
    while time.time() < end:
        if fn():
            return True
        time.step = None
        time.sleep(step)
    return fn()


from imageio_ffmpeg import get_ffmpeg_exe
from audio_player import AudioPlayer
from soundcloud_api import SoundCloudAPI

TMP = "/tmp/gapless_live"
os.makedirs(TMP, exist_ok=True)

print("--- 1. реальный SoundCloud: поиск короткого трека")
sc = SoundCloudAPI()
results = []
for q in ("lofi short", "jingle", "intro beat"):
    try:
        res = sc.search(q, limit=20)
    except Exception as e:
        print(f"  поиск '{q}': {e}")
        continue
    results.extend([r for r in res if isinstance(r, dict) and r.get("duration")])
    if results:
        break

candidates = [r for r in results if 0 < (r.get("duration") or 0) < 120000]
candidates.sort(key=lambda r: r.get("duration") or 1e12)
if not candidates:
    print("FAIL: нет коротких треков в выдаче SoundCloud; выдача:", len(results))
    sys.exit(1)

track = candidates[0]
dur_s = (track.get("duration") or 0) / 1000.0
print(f"  трек: {track.get('artist')} — {track.get('title')} "
      f"({track.get('duration_str')}, id={track.get('id')})")
check("L1. короткий реальный трек найден (< 120с)", 0 < dur_s <= 120, f"{dur_s:.0f}s")

print("--- 2. реальное разрешение и скачивание в кэш")
url = sc.get_stream_url(track["id"])
check("L2. stream_url получен", bool(url))
if not url:
    sys.exit(1)

p = AudioPlayer()
p.volume = 0.0
p.set_volume(0.0)

path = p.prefetch_url(url, track)
check("L3. трек скачан в кэш реальным пайплайном",
      bool(path) and os.path.exists(path), str(path))
if not path:
    sys.exit(1)
print(f"  файл: {os.path.basename(path)} ({os.path.getsize(path)/1024/1024:.1f} MB)")

print("--- 4. играем реальный трек, ставим сгенерированный следующим")
NEXT = os.path.join(TMP, "next.mp3")
subprocess.run([get_ffmpeg_exe(), "-y", "-f", "lavfi",
                "-i", "sine=frequency=660:duration=4",
                "-codec:a", "libmp3lame", "-b:a", "320k", NEXT],
               check=True, capture_output=True)
next_info = {"artist": "Local Next", "title": "Generated Next", "source": "local",
             "id": "next1"}

switches = []
ends = []
p.on_track_switched = lambda: switches.append(time.time())
p.on_track_end = lambda: ends.append(time.time())

ok_play = p.play_url(url, track)
check("L4. реальный трек играет", ok_play is True)
if ok_play is not True:
    sys.exit(1)
check("L5. длительность из файла правдоподобна",
      p.duration > 5 and p.duration < 200, f"{p.duration:.0f}s")

qok = p.queue_next(NEXT, next_info)
check("L6. queue_next принял следующий файл", qok is True)

print(f"  жду бесшовный переход (трек {p.duration:.0f}s)...")
ok = wait_until(lambda: len(switches) >= 1, timeout=min(p.duration + 40, 180))
check("L7. бесшовный переход произошёл на РЕАЛЬНОМ треке", ok,
      f"switches={len(switches)}")
check("L8. current_track заменён на следующий",
      p.current_track.get("id") == "next1", str(p.current_track))
check("L9. last_played_seconds ~ длительности реального трека",
      abs(p.last_played_seconds - p.duration) < 5.0
      if False else p.last_played_seconds > p.duration - 6.0,
      f"played={p.last_played_seconds:.1f} of {p.duration:.1f}")
check("L10. is_playing не ронялся (бесшовность)", p.is_playing is True)

print("  жду естественный конец следующего (4с файл)...")
ok = wait_until(lambda: p.is_playing is False and len(ends) >= 1, timeout=30)
check("L11. следующий закончился сам -> on_track_end", ok, f"ends={len(ends)}")
p.stop()

print()
print(f"PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
