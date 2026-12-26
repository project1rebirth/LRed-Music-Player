#!/usr/bin/env python3
"""Профиль CPU плеера LRed v1.4.10 — реальные состояния под Xvfb.

Пользователь жалуется: «плеер забирает слишком много ядра, FPS в GTA IV
проседает». Проверяем честно, без догадок:

  база-1  голый tkinter + такой же 250 мс тик (без логики плеера)
  база-2  pygame.mixer играет mp3 БЕЗ всякого UI
  S1      полный плеер, запуск, тишина
  S2      играет локальный mp3 (6 мин, 192k)
  S3      пауза
  S4      играет + окно свёрнуто (withdraw — аналог минимизации)
  S5      играет + открыта панель текста с синхролирикой
  S6      играет + идёт реальное скачивание (requests-стрим + ffmpeg)

На каждое состояние: avg/max CPU % процесса (1 ядро = 100%), плюс
дельта CPU-времени по потокам — кто именно жгёт, если жгёт.

Запуск: DISPLAY=:99 python3 scripts/profile_cpu.py
"""

import json
import os
import subprocess
import sys
import threading
import time

PROJ = "/home/z/my-project"
MP = os.path.join(PROJ, "music_player")
sys.path.insert(0, MP)

# песочница без аудио-устройства: SDL dummy — декод/микш честные, вывод в никуда
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import psutil  # noqa: E402

SAMPLES = {}          # state -> [cpu% per second]
THREAD_DELTA = {}     # state -> (total_thread_cpu_s, top_threads)
PROC = psutil.Process(os.getpid())
_measure_state = [None]
_stop = threading.Event()


def _meas_loop():
    PROC.cpu_percent(interval=None)  # сброс
    while not _stop.is_set():
        st = _measure_state[0]
        if st:
            cpu = PROC.cpu_percent(interval=None)  # за последнюю секунду
            SAMPLES.setdefault(st, []).append(cpu)
        time.sleep(1.0)


def thread_cpu_total():
    """Суммарное CPU-время всех потоков (сек) и топ-3 по имени."""
    total = 0.0
    per = []
    for t in PROC.threads():
        total += t.user_time + t.system_time
        per.append((t.user_time + t.system_time, t.id))
    per.sort(reverse=True)
    # имя потока из /proc (Linux)
    named = []
    for cpu, tid in per[:3]:
        try:
            with open(f"/proc/{os.getpid()}/task/{tid}/comm") as f:
                nm = f.read().strip()
        except OSError:
            nm = "?"
        named.append((nm, round(cpu, 2)))
    return total, named


def gen_mp3(path, minutes=6):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i",
                    "sine=frequency=220:duration=%d" % (minutes * 60),
                    "-ar", "44100", "-b:a", "192k", path], check=True, timeout=120)


def baseline_tkinter(seconds=12):
    import tkinter as tk
    root = tk.Tk()
    root.geometry("900x600")
    lbl = tk.Label(root, text="baseline")
    lbl.pack()
    n = [0]

    def tick():
        n[0] += 1
        lbl.configure(text=f"tick {n[0]}")
        root.after(250, tick)

    tick()
    _measure_state[0] = "база-1 tkinter 250мс тик"
    root.after(seconds * 1000, root.destroy)
    root.mainloop()
    _measure_state[0] = None
    root.quit()


def baseline_pygame(mp3, seconds=12):
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
    pygame.mixer.music.load(mp3)
    pygame.mixer.music.play()
    _measure_state[0] = "база-2 pygame без UI"
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds:
        time.sleep(0.5)
    _measure_state[0] = None
    pygame.mixer.music.stop()
    pygame.mixer.quit()


def run_app_states(mp3):
    import tkinter as tk
    import main as m

    root = tk.Tk()
    root.geometry("1000x680")
    app = m.LRed(root)

    SOUNDHELIX = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"

    def wait(ms, fn):
        root.after(ms, fn)

    def state(name, secs, enter, exit_=None, then=None):
        def _enter():
            enter()
            _measure_state[0] = name
            t0, thr0 = thread_cpu_total()
            def _exit():
                _measure_state[0] = None
                t1, thr1 = thread_cpu_total()
                THREAD_DELTA[name] = (t1 - t0, thr1)
                if exit_:
                    exit_()
                if then:
                    then()
                else:
                    root.after(300, root.destroy)
            wait(secs * 1000, _exit)
        _enter()

    # S6: скачивание в потоке (реальный стрим + ffmpeg) поверх игры
    def do_download(done):
        import youtube_api
        import yt_alt_api as alt

        def work():
            try:
                api = youtube_api.YouTubeAPI()
                api.alt_backend = "invidious"
                api.alt_base = ""
                orig = alt.resolve_audio
                alt.resolve_audio = lambda *a, **kw: (".mp3", SOUNDHELIX)
                try:
                    api._try_alt_download(
                        "https://youtu.be/jNQXAC9IVRw",
                        "/tmp/profile_dl_track",
                        progress_callback=lambda d, t: None)
                finally:
                    alt.resolve_audio = orig
            except Exception as e:
                print("dl err:", e)
            finally:
                root.after(0, done)
        threading.Thread(target=work, daemon=True).start()

    def s1():
        state("S1 полный плеер, тишина", 12,
              lambda: None, None,
              then=s2)

    def s2():
        ok = None

        def enter():
            nonlocal ok
            ok = app.player.play_file(mp3, {
                "title": "CPU Profile Sine", "artist": "profiler",
                "duration": 360})
        state("S2 играет mp3", 20, enter, None, then=s3)

    def s3():
        state("S3 пауза", 10,
              lambda: app.player.pause(), None, then=s4)

    def s4():
        def enter():
            if app.player.is_paused:
                app.player.pause()          # тумблер: снимаем паузу с S3
            app.root.withdraw()             # аналог свёрнутого окна
        state("S4 играет, окно свёрнуто", 15, enter,
              lambda: app.root.deiconify(),
              then=s5)

    def s5():
        def enter():
            try:
                # открываем панель и вкладываем синхролирику — 120 строк
                if not app._lyrics_open:
                    app._toggle_lyrics()
                lines = [(i * 3.0, f"строка синхролирики номер {i:03d}") for i in range(120)]
                app.lyrics_panel.set_result({"kind": "synced", "lines": lines,
                                             "plain": None,
                                             "source": "profile", "url": "-"})
                app.lyrics_panel._follow = True
            except Exception as e:
                print("lyrics setup err:", e)
        state("S5 играет + синхролирика", 15, enter, None, then=s6)

    def s6():
        def enter():
            def done():
                pass
            do_download(done)
        state("S6 играет + реальное скачивание", 25, enter, None,
              then=lambda: root.after(2000, root.destroy))

    root.after(2500, s1)
    root.mainloop()


def report():
    rows = []
    for st, vals in SAMPLES.items():
        if not vals:
            continue
        avg = sum(vals) / len(vals)
        mx = max(vals)
        thr = THREAD_DELTA.get(st)
        thr_info = ""
        if thr:
            total, top = thr
            thr_info = f"потоки ΔCPU={total:.1f}с, топ: " + \
                       ", ".join(f"{n} {c}с" for n, c in top)
        rows.append((st, avg, mx, thr_info))

    print("\n" + "=" * 100)
    print(f"{'Состояние':<38} {'CPU avg':>8} {'CPU max':>8}   Горячие потоки (Δ за состояние)")
    print("-" * 100)
    for st, avg, mx, thr_info in rows:
        flag = "  <<< ЯДРО!" if mx > 60 else ""
        print(f"{st:<38} {avg:>7.1f}% {mx:>7.1f}%   {thr_info}{flag}")
    print("=" * 100)
    ncpu = psutil.cpu_count()
    print(f"Ядер в песочнице: {ncpu} (100% = одно ядро). "
          f"Песочница без GPU-композитинга (Xvfb): на Windows/GDI редравы дороже.")

    out = os.path.join(PROJ, "download", "cpu_profile_v1.4.10.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"samples": SAMPLES, "threads": {k: v for k, v in THREAD_DELTA.items()}},
                  f, ensure_ascii=False, indent=1)
    print("JSON:", out)


if __name__ == "__main__":
    mp3 = "/tmp/profile_sine.mp3"
    if not os.path.exists(mp3):
        gen_mp3(mp3)

    th = threading.Thread(target=_meas_loop, daemon=True)
    th.start()

    print("— база-1: голый tkinter —", flush=True)
    baseline_tkinter()
    print("— база-2: pygame без UI —", flush=True)
    baseline_pygame(mp3)
    print("— полный плеер —", flush=True)
    run_app_states(mp3)

    _stop.set()
    time.sleep(1.2)
    report()
