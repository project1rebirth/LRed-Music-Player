#!/usr/bin/env python3
"""Дочерние процессы плеера: сколько ядра жгут ffmpeg (EQ/скорость) и yt-dlp.

Основной процесс плеера лёгок (profile_cpu.py: <=1.5% ядра). Но при
включённом EQ/скорости плеер гоняет трек через ffmpeg (дочерний процесс),
а скачивание — это yt-dlp (тоже дочерний). Вот их честная цена.
"""

import os
import subprocess
import sys
import threading
import time

PROJ = "/home/z/my-project"
MP = os.path.join(PROJ, "music_player")
sys.path.insert(0, MP)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import psutil  # noqa: E402

PROC = psutil.Process(os.getpid())
MP3 = "/tmp/profile_sine.mp3"
ROWS = []


def child_cpu_total():
    total = 0.0
    for ch in PROC.children(recursive=True):
        try:
            for t in ch.cpu_times():
                total += t
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return total


def run(label, fn, seconds_cap=90):
    """fn() блокирует; параллельно раз в 0.5с снимаем CPU детей."""
    samples = []
    stop = threading.Event()

    def sampler():
        prev = child_cpu_total()
        while not stop.is_set():
            time.sleep(0.5)
            cur = child_cpu_total()
            samples.append((cur - prev) / 0.5 * 100)  # % одного ядра
            prev = cur

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    t0 = time.monotonic()
    out = fn()
    wall = time.monotonic() - t0
    stop.set()
    th.join(timeout=2)
    avg = sum(samples) / len(samples) if samples else 0.0
    mx = max(samples) if samples else 0.0
    ROWS.append((label, avg, mx, wall, out))
    print(f"[{label}] дети CPU avg={avg:.0f}% max={mx:.0f}% ядра, "
          f"длительность {wall:.1f}с -> {str(out)[:70]}", flush=True)


def main():
    # 1. EQ: реальный apply_eq из плеера (ffmpeg equalizer + alimiter, 192k)
    from audio_player import AudioPlayer

    def eq_work():
        ap = AudioPlayer()
        ap.eq_enabled = True
        ap.eq_bass_gain, ap.eq_mid_gain, ap.eq_treble_gain = 4, 2, 3
        out = ap.apply_eq(MP3)
        ap.cleanup_all()
        return out

    run("EQ (ffmpeg): 6-мин трек, бас+4/середина+2/верх+3", eq_work)

    # 2. yt-dlp: прямая ссылка (реалистичный прокси YouTube-качалки:
    # у реального YouTube extract ещё дороже — это НИЖНЯЯ граница)
    def ytdlp_work():
        out = "/tmp/prof_ytdlp.%(ext)s"
        p = subprocess.run(
            ["yt-dlp", "-x", "--audio-format", "mp3", "--audio-quality", "192",
             "-o", out, "--no-warnings",
             "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"],
            capture_output=True, timeout=seconds)
        return f"rc={p.returncode}"

    seconds = 90
    run("yt-dlp скачивание (дочерний процесс)", ytdlp_work)

    # 3. ffmpeg-конверт как при alt-бэкенде (m4a -> mp3 192k)
    def conv_work():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", MP3,
                        "-vn", "-codec:a", "libmp3lame", "-b:a", "192k",
                        "/tmp/prof_conv.mp3"], check=True, timeout=90)
        return "/tmp/prof_conv.mp3"

    run("ffmpeg перекодировка mp3 192k (6-мин трек)", conv_work)

    print("\nИТОГ (100% = одно ядро целиком):")
    for label, avg, mx, wall, _ in ROWS:
        verdict = "ЖРЁТ ЯДРО" if mx > 70 else ("заметно" if mx > 30 else "лёгкий всплеск")
        print(f"  {label:<55} avg {avg:>5.0f}%  max {mx:>5.0f}%  {wall:>5.1f}с  [{verdict}]")


if __name__ == "__main__":
    main()
