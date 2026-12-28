"""Стенд №2: точная копия прод-логики repeat_one (main.py + audio_player.py).

Воспроизводим связку:
  play_file -> queue_next(тот же файл) -> [детект перехода в _track_progress]
  -> on_track_switched -> re-queue
  а при get_busy()==False (мимо перехода) -> _advance_queue -> replay_current()

Файл 3 секунды, наблюдение 60+ секунд (~20 повторов) — прод-опрос 0.5 с.
Логируем каждое событие: переход, конец, replay, busy=False-промахи.
"""
import os
import subprocess
import threading
import time

os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import mixer

FFMPEG = "/usr/bin/ffmpeg"
CACHE = "/tmp/loopbench"
os.makedirs(CACHE, exist_ok=True)
F = os.path.join(CACHE, "a.mp3")
if not os.path.exists(F):
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
                    "-ar", "44100", "-ac", "2", "-b:a", "192k", F],
                   check=True, capture_output=True)

T0 = time.time()
def log(msg):
    print(f"[{time.time()-T0:7.2f}s] {msg}", flush=True)

mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)

# ГОНКА: опрос ловит провал busy=False на границе очереди (как на реальных
# бэкендах). СТАРАЯ логика объявляет это концом трека -> replay/скип.
if os.environ.get("GAP_RACE") == "1":
    real_busy = mixer.music.get_busy
    real_pos = mixer.music.get_pos
    st = {"prev": None, "gapped": False}
    import threading as _th
    _lk = _th.Lock()
    def busy_with_gap():
        with _lk:
            b = real_busy()
            raw = real_pos()
            prev = st["prev"]
            if b and prev is not None and raw < prev - 500 and not st["gapped"]:
                st["gapped"] = True
                st["prev"] = raw
                return False
            if b:
                st["prev"] = raw
                if raw > 1500:
                    st["gapped"] = False
            return b
    mixer.music.get_busy = busy_with_gap
    print("[RACE] инжект провала busy=False на каждой границе очереди")

class Mini:
    """Копия состояний AudioPlayer, влияющих на луп."""
    def __init__(self):
        self.is_playing = False
        self.is_paused = False
        self._was_busy = False
        self._queued_next = None
        self._seek_guard_until = 0.0
        self._gen = 0
        self._stop = threading.Event()
        self.repeat_one = True
        self.on_track_end = None
        self.on_track_switched = None
        self.position = 0
        self._current_file = None

    def play(self):
        self._gen += 1
        self._queued_next = None
        mixer.music.load(F)
        mixer.music.play()
        self._current_file = F
        self.is_playing = True
        self.is_paused = False
        self._was_busy = False
        self._protect()
        self._start_progress()
        log("[PLAY] play_file")

    def _protect(self):
        pass

    def queue_next(self):
        """Копия queue_next() audio_player."""
        try:
            if self._queued_next is not None:
                log("[QUEUE] отказ: _queued_next уже стоит")
                return False
            if not self.is_playing or self.is_paused:
                log(f"[QUEUE] отказ: is_playing={self.is_playing} paused={self.is_paused}")
                return False
            if not os.path.exists(F):
                return False
            mixer.music.queue(F)
            self._queued_next = (F, {}, 3.0)
            log("[QUEUE] очередь: тот же файл")
            return True
        except Exception as e:
            log(f"[QUEUE] ERROR {e}")
            self._queued_next = None
            return False

    def replay_current(self):
        """Копия replay_current() audio_player."""
        if not self._current_file or not os.path.exists(self._current_file):
            return False
        try:
            self._gen += 1
            self._queued_next = None
            mixer.music.play()
            self.position = 0
            self._was_busy = True
            self.is_playing = True
            self.is_paused = False
            self._start_progress()
            log("[REPLAY] mixer.music.play() того же стрима")
            return True
        except Exception as e:
            log(f"[REPLAY] ERROR {e}")
            return False

    def advance_queue(self):
        """Копия _advance_queue() main.py (ветка repeat_one)."""
        if self.repeat_one:
            if self.replay_current():
                return
            self.play()
            return

    def _start_progress(self):
        self._stop.clear()
        threading.Thread(target=self._track_progress, args=(self._gen,), daemon=True).start()

    def _track_progress(self, gen):
        """Копия _track_progress() audio_player (шаг 0.5 с, как в проде)."""
        self._was_busy = False
        prev_raw = None
        ended_naturally = False
        while not self._stop.is_set() and gen == self._gen:
            if self.is_playing and not self.is_paused:
                if mixer.music.get_busy():
                    self._was_busy = True
                    raw = mixer.music.get_pos()
                    if (self._queued_next is not None and prev_raw is not None
                            and raw < prev_raw - 500
                            and time.time() >= self._seek_guard_until):
                        qpath, qinfo, qdur = self._queued_next
                        self._queued_next = None
                        self._current_file = qpath
                        self.position = raw / 1000.0
                        prev_raw = raw
                        log(f"[SWITCH] миксер перешёл на файл из очереди (raw={raw})")
                        cb = self.on_track_switched
                        if callable(cb):
                            cb()
                        continue
                    prev_raw = raw
                else:
                    if self._was_busy:
                        self.is_playing = False
                        self.is_paused = False
                        if self._queued_next is None:
                            self.position = 0
                        ended_naturally = True
                        log(f"[END] busy=False -> естественный конец (queued={self._queued_next is not None})")
                        break
            time.sleep(0.5)
        if ended_naturally and gen == self._gen and callable(self.on_track_end):
            self.on_track_end()

# ---------- прогон ----------
p = Mini()
p.on_track_end = lambda: log("[CB] on_track_end") or p.advance_queue()
p.on_track_switched = lambda: log("[CB] on_track_switched") or p.queue_next()

p.play()
# как в main._play_track_worker: после старта сразу готовим «следующий»
p.queue_next()

time.sleep(75)
log(f"итог: is_playing={p.is_playing} busy={mixer.music.get_busy()} queued={p._queued_next is not None}")
mixer.music.stop(); mixer.quit()
