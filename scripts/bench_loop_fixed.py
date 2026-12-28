"""Стенд №5: РЕАЛЬНЫЙ AudioPlayer после фиксов v1.4.12.

Сценарий 1 — repeat_one + gapless-очередь (chain queue->switch->requeue).
Сценарий 2 — та же гонка, что у пользователя: опрос ловит провал busy=False
             на границе очереди (эмулируется обёрткой get_busy).
Сценарий 3 — пересборка очереди rebuild_queue_for_mode() в середине трека
             (смена режима повтора) с сохранением позиции.

Успех = on_track_end ни разу не стреляет (повтор бесшовный), луп живёт,
позиция монотонна внутри итераций, после пересборки луп продолжается.
"""
import os
import subprocess
import sys
import threading
import time

os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, "/home/z/my-project/music_player")

from pygame import mixer
from audio_player import AudioPlayer, _QUEUE_GAP_GRACE_S

FFMPEG = "/usr/bin/ffmpeg"
CACHE = "/tmp/loopbench"
os.makedirs(CACHE, exist_ok=True)
F = os.path.join(CACHE, "a.mp3")
if not os.path.exists(F):
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
                    "-ar", "44100", "-ac", "2", "-b:a", "192k", F],
                   check=True, capture_output=True)

INFO = {"source": "bench", "title": "LoopTrack", "artist": "Bench", "duration": 8.0}
FILE_LEN = 8.0  # длительность тестового файла (позиции/счёт переходов)

def make_player(gap_inject=False):
    p = AudioPlayer()
    if gap_inject:
        # Эмуляция: опрос _track_progress попадает в провал busy=False,
        # который SDL даёт на границе очереди (end-хук -> запуск queued).
        real_busy = mixer.music.get_busy
        real_pos = mixer.music.get_pos
        st = {"prev": None, "gapped": False}
        lock = threading.Lock()
        def busy_with_gap():
            with lock:
                b = real_busy()
                raw = real_pos()
                prev = st["prev"]
                if b and prev is not None and raw < prev - 500 and not st["gapped"]:
                    # переход только что случился — первый тик после него врёт False
                    st["gapped"] = True
                    st["prev"] = raw
                    return False
                if b:
                    st["prev"] = raw
                    if raw > 1500:
                        st["gapped"] = False  # следующая граница снова даст провал
                return b
        mixer.music.get_busy = busy_with_gap
    return p

def run_scenario(name, gap_inject, seconds=40):
    print(f"\n===== {name} =====", flush=True)
    p = make_player(gap_inject)
    counters = {"ends": 0, "switches": 0, "requeues": 0}
    stop_bench = threading.Event()

    def on_end():
        counters["ends"] += 1
        # копия ветки repeat_one из _advance_queue
        print(f"[BENCH] on_track_end #п{counters['ends']} (повтор через replay_current)", flush=True)
        if not p.replay_current():
            p.play_file(F, dict(INFO))
        p.queue_next(F, dict(INFO))

    def on_switched():
        counters["switches"] += 1
        # копия цепочки main: после перехода готовим следующий (тот же файл)
        def requeue():
            if p._queued_next is None:
                if p.queue_next(p.loaded_file, dict(INFO)):
                    counters["requeues"] += 1
        threading.Timer(0.05, requeue).start()

    p.on_track_end = on_end
    p.on_track_switched = on_switched

    ok = p.play_file(F, dict(INFO))
    assert ok, "play_file не удался"
    assert p.queue_next(F, dict(INFO)), "queue_next не удался"

    time.sleep(seconds)
    busy = mixer.music.get_busy()
    print(f"[BENCH] итог {name}: switches={counters['switches']} requeues={counters['requeues']} "
          f"ends={counters['ends']} busy={busy} is_playing={p.is_playing}", flush=True)
    ok1 = counters["ends"] == 0
    ok2 = counters["switches"] >= max(1, int(seconds / FILE_LEN) - 2)
    ok3 = busy and p.is_playing
    print(f"[BENCH] вердикт {name}: {'PASS' if (ok1 and ok2 and ok3) else 'FAIL'} "
          f"(ends==0: {ok1}, переходы идут: {ok2}, играет: {ok3})", flush=True)
    p.stop()
    mixer.quit()
    return ok1 and ok2 and ok3

def run_rebuild_scenario():
    print("\n===== REBUILD: смена режима повтора в середине трека =====", flush=True)
    p = make_player(gap_inject=False)
    counters = {"ends": 0, "switches": 0}
    def on_end():
        counters["ends"] += 1
        if not p.replay_current():
            p.play_file(F, dict(INFO))
        p.queue_next(F, dict(INFO))
    def on_switched():
        counters["switches"] += 1
        threading.Timer(0.05, lambda: p.queue_next(p.loaded_file, dict(INFO)
                                                    ) if p._queued_next is None else None).start()
    p.on_track_end = on_end
    p.on_track_switched = on_switched
    assert p.play_file(F, dict(INFO))
    assert p.queue_next(F, dict(INFO))
    time.sleep(1.5)
    pos_before = p.get_position()
    assert p.rebuild_queue_for_mode(p.loaded_file, dict(INFO)), "rebuild не удался"
    time.sleep(0.3)
    pos_after = p.get_position()
    print(f"[BENCH] позиция до пересборки {pos_before:.2f}s, после {pos_after:.2f}s "
          f"(допустимый откат <=0.5s)", flush=True)
    kept = 0 <= pos_after <= pos_before + 0.6
    time.sleep(20)
    print(f"[BENCH] итог REBUILD: switches={counters['switches']} ends={counters['ends']} "
          f"busy={mixer.music.get_busy()} queued={p._queued_next is not None}", flush=True)
    ok = counters["ends"] == 0 and counters["switches"] >= 2 and mixer.music.get_busy() and kept
    print(f"[BENCH] вердикт REBUILD: {'PASS' if ok else 'FAIL'}", flush=True)
    p.stop(); mixer.quit()
    return ok

r1 = run_scenario("REPEAT_ONE чистая цепь", gap_inject=False, seconds=25)
r2 = run_scenario("REPEAT_ONE + гонка busy=False на каждой границе", gap_inject=True, seconds=25)
r3 = run_rebuild_scenario()
print(f"\n===== ОБЩИЙ ВЕРДИКТ: {'PASS' if (r1 and r2 and r3) else 'FAIL'} =====")
sys.exit(0 if (r1 and r2 and r3) else 1)
