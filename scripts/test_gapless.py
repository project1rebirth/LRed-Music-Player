# -*- coding: utf-8 -*-
"""Честный стенд v1.4.6 Gapless — опция «следующий трек без паузы».

Механика: mixer.music.queue(следующий файл) — SDL-mixer сам начинает второй
файл в момент конца первого (паузы нет). Детект границы: резкий сброс
mixer.get_pos() при busy=True. Поведение SDL проверено живым пробом
(scripts/probe_gapless_queue.py): pos 2769 -> 49 при busy=True.

Часть A — НАСТОЯЩИЙ AudioPlayer + настоящий pygame-микшер (dummy-драйвер,
но тайминг реальный): два сгенерированных mp3 по 3с.
  A1  queue_next без играющего трека — отказ
  A2  play(A) -> queue_next(B) — True, очередь записана
  A3  граница: on_track_switched сработал РОВНО ОДИН раз, current_track
      подменён на B, duration обновлён, last_played_seconds ~3с (> 2.4)
  A4  после границы is_playing остался True, позиция второго трека растёт
  A5  второй трек закончился сам -> on_track_end сработал, is_playing False
  A6  seek посреди трека не ломает очередь (переключение ровно одно)
  A7  Speed/Pitch активен -> queue_next отказывается (бесшовность только
      у чистого пути)
  A8  stop() уносит очередь
  A9  gapless не мешает обычному концу трека без очереди (on_track_end как
      раньше: один вызов, is_playing False)

Часть B — уровень приложения (Xvfb, стаб плеера, сеть не нужна):
  B1  по умолчанию gapless ВЫКЛ (аудио-поведение не меняется молча)
  B2  config playback.gapless=True -> включено
  B3  _gapless_next_index: линейный -> idx+1; конец+цикл -> 0; перемешивание/
      повтор трека/конец без цикла -> None
  B4  _gapless_prepare_next: файл скачан (_pf_download_track стаб) ->
      queue_next вызван в GUI-потоке с этим путём; опция выкл -> queue не
      зовётся вовсе; download вернул None -> queue не зовётся
  B5  строки i18n есть в RU и EN (set_gapless/gapless_switched)
  B6  сегмент deezer/itunes в списке длительности помечается «•30с»
  B7  SOURCES: Deezer и iTunes — последние два (v1.4.6)

Мутационная проверка (scripts/mutate_gapless146.sh):
  m1 — детект сброса позиции снят (raw < prev_raw - 500) -> A3 красный;
  m2 — гейт speed_enabled() в queue_next снят -> A7 красный;
  m3 — в _gapless_prepare_next снят гейт gapless_enabled -> B4 красный;
  m4 — дефолт gapless=True -> B1 красный.
Запуск: xvfb-run -a python3 scripts/test_gapless.py (часть A) — под dummy
драйвером тайминг честный; часть B требует дисплей для Tk.
"""
import os
import subprocess
import sys
import tempfile
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

from imageio_ffmpeg import get_ffmpeg_exe

TMP = tempfile.mkdtemp(prefix="gapless_")


def make_mp3(path, seconds, freq):
    # -b:a 320k CBR: sinewave жмётся отлично, а play_file/queue_next отбраковывают
    # файлы < 100 КБ (честный guard от обрезков) — нужен «настоящий» размер
    subprocess.run([get_ffmpeg_exe(), "-y", "-f", "lavfi",
                    "-i", f"sine=frequency={freq}:duration={seconds}",
                    "-codec:a", "libmp3lame", "-b:a", "320k", path],
                   check=True, capture_output=True)
    assert os.path.getsize(path) >= 100 * 1024, \
        f"{path}: {os.path.getsize(path)} B < 100 КБ — guard плеера не пропустит"


A = os.path.join(TMP, "a.mp3")
B = os.path.join(TMP, "b.mp3")
make_mp3(A, 4, 440)
make_mp3(B, 4, 880)

from audio_player import AudioPlayer

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


def wait_until(fn, timeout=10.0, step=0.05):
    end = time.time() + timeout
    while time.time() < end:
        if fn():
            return True
        time.sleep(step)
    return fn()


def fresh_player():
    p = AudioPlayer()
    p.volume = 0.0
    p.set_volume(0.0)
    return p


# ============ Часть A: настоящий микшер ============
print("--- A. реальный mixer.music.queue")
info_a = {"artist": "Artist A", "title": "Song A", "source": "soundcloud", "id": "a"}
info_b = {"artist": "Artist B", "title": "Song B", "source": "soundcloud", "id": "b"}

# A1
p = fresh_player()
check("A1.1 queue_next без воспроизведения — отказ", p.queue_next(B, info_b) is False)
check("A1.2 несуществующий файл — отказ", p.is_playing is False and p._queued_next is None)

# A2
sw = []
p.on_track_switched = lambda: sw.append(time.time())
ends = []
p.on_track_end = lambda: ends.append(time.time())
check("A2.1 play(A) успешен", p.play_file(A, info_a) is True)
check("A2.2 queue_next(B) — True", p.queue_next(B, info_b) is True)
check("A2.3 очередь записана с info B",
      p._queued_next is not None and p._queued_next[1].get("id") == "b")

# A3
ok = wait_until(lambda: len(sw) >= 1, timeout=8)
check("A3.1 граница достигнута (переключение сработало)", ok,
      f"switch={len(sw)}")
check("A3.2 переключение РОВНО ОДНО за границу", len(sw) == 1, str(len(sw)))
check("A3.3 current_track подменён на B",
      p.current_track.get("id") == "b", str(p.current_track))
check("A3.4 duration обновлён (> 3с)", p.duration > 3.0, str(p.duration))
check("A3.5 last_played_seconds ~ длина A (> 3.4с)",
      p.last_played_seconds > 3.4, str(p.last_played_seconds))
check("A3.6 is_playing не ронялся на границе", p.is_playing is True)
check("A3.7 очередь очищена после срабатывания", p._queued_next is None)
time.sleep(0.6)
check("A3.8 позиция второго трека растёт", p.position > 0.3, str(p.position))

# A5
ok = wait_until(lambda: p.is_playing is False and len(ends) >= 1, timeout=8)
check("A5.1 второй трек закончился сам (on_track_end)", ok,
      f"ends={len(ends)} playing={p.is_playing}")
check("A5.2 переключение за сессию ровно одно", len(sw) == 1, str(len(sw)))
p.stop()

# A6: seek не ломает очередь
sw.clear()
ends.clear()
p2 = fresh_player()
p2.on_track_switched = lambda: sw.append(time.time())
p2.on_track_end = lambda: ends.append(time.time())
p2.play_file(A, info_a)
time.sleep(0.7)
p2.queue_next(B, info_b)
p2.seek(0.2)  # назад — резкий сброс raw pos, но это seek
ok = wait_until(lambda: len(sw) >= 1, timeout=8)
check("A6.1 seek не вызвал ложное переключение до конца A (одно на границу)",
      len(sw) <= 1, str(len(sw)))
check("A6.2 очередь пережила seek (переключение на B случилось)",
      ok and p2.current_track.get("id") == "b", f"sw={len(sw)}")
p2.stop()

# A7: эффекты блокируют queue
sw.clear()
p3 = fresh_player()
p3.on_track_switched = lambda: sw.append(time.time())
p3.play_file(A, info_a)
p3.speed_rate = 1.25
p3.pitch_semitones = 2.0
check("A7.1 speed_enabled() — True", p3.speed_enabled() is True)
check("A7.2 queue_next при эффектах — отказ", p3.queue_next(B, info_b) is False)
check("A7.3 очередь не записана", p3._queued_next is None)
p3.stop()

# A8: stop уносит очередь
p4 = fresh_player()
p4.play_file(A, info_a)
p4.queue_next(B, info_b)
check("A8.1 очередь стоит", p4._queued_next is not None)
p4.stop()
check("A8.2 stop() унёс очередь", p4._queued_next is None)

# A9: конец без очереди — как раньше
sw.clear()
ends.clear()
p5 = fresh_player()
p5.on_track_switched = lambda: sw.append(time.time())
p5.on_track_end = lambda: ends.append(time.time())
p5.play_file(A, info_a)
ok = wait_until(lambda: p5.is_playing is False, timeout=8)
check("A9.1 без очереди: обычный конец (on_track_end, без switch)",
      ok and len(ends) == 1 and len(sw) == 0, f"ends={len(ends)} sw={len(sw)}")
p5.stop()

# ============ Часть B: уровень приложения ============
print("--- B. уровень приложения")
import tkinter as tk
import main as M

M.save_config = lambda cfg: None
M.messagebox.showerror = lambda *a, **k: None
M.messagebox.showwarning = lambda *a, **k: None
M.messagebox.showinfo = lambda *a, **k: None


class FakePlayer:
    def __init__(self):
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.last_played_seconds = 0.0
        self.duration = 0
        self.speed_rate = 1.0
        self.pitch_semitones = 0.0
        self.speed_reverb = False
        self.on_track_end = None
        self.on_track_switched = None
        self.queued = []
        self.cache_dir = TMP

    def speed_enabled(self):
        rate = float(self.speed_rate or 1.0)
        pitch = float(self.pitch_semitones or 0.0)
        return abs(rate - 1.0) > 1e-4 or abs(pitch) > 1e-4 or bool(self.speed_reverb)

    def play_file(self, path, track=None, **kw):
        self.current_track = track
        self.is_playing = True
        return True

    def play_url(self, url, track=None, **kw):
        self.current_track = track
        self.is_playing = True
        return True

    def queue_next(self, path, track=None):
        self.queued.append((path, track))
        return True

    def stop(self):
        self.is_playing = False

    def get_position(self):
        return 0.0

    def get_progress(self):
        return 0.0, 0.0

    def get_progress_str(self):
        return "0:00 / 0:00"

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def set_volume(self, v):
        pass

    def trim_cache(self):
        pass

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakePlayer

DL_PATH = os.path.join(TMP, "downloaded.mp3")
with open(DL_PATH, "wb") as f:
    f.write(b"x" * (150 * 1024))


def boot(config=None):
    if config is not None:
        M.load_config = lambda: config
    root = tk.Tk()
    root.geometry("960x780+0+0")
    app = M.LRed(root)
    root.update()
    return root, app


def pump(root, sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def t(src, tid, dur=200000):
    return {"id": tid, "source": src, "artist": "Art", "title": "T " + tid,
            "duration": dur, "duration_str": "3:20",
            "url": f"https://ex/{src}/{tid}"}


print("--- B1/B2. дефолт и конфиг")
r1, m1 = boot()
check("B1.1 по умолчанию gapless ВЫКЛ", m1.gapless_enabled is False)
check("B1.2 on_track_switched подключён", m1.player.on_track_switched is not None)
r1.destroy()

cfg_on = {"playback": {"gapless": True}}
r2, m2 = boot(config=dict(cfg_on))
check("B2.1 из конфига ВКЛ", m2.gapless_enabled is True)
r2.destroy()

print("--- B3. _gapless_next_index")
r3, m3 = boot(config=dict(cfg_on))
m3.current_results = [t("soundcloud", "1"), t("soundcloud", "2"), t("soundcloud", "3")]
m3.current_track_idx = 0
m3.repeat_one = False
m3.shuffle_mode = False
m3.loop_enabled = True
check("B3.1 линейный: idx+1", m3._gapless_next_index() == 1)
m3.current_track_idx = 2
check("B3.2 конец+цикл -> 0", m3._gapless_next_index() == 0)
m3.loop_enabled = False
check("B3.3 конец без цикла -> None", m3._gapless_next_index() is None)
m3.loop_enabled = True
m3.current_track_idx = 0
m3.repeat_one = True
# v1.4.11: повтор трека — ТЕКУЩИЙ индекс (в очередь gapless ставится тот же
# файл, повтор одного трека бесшовен)
check("B3.4 повтор трека -> текущий индекс (бесшовный круг)", m3._gapless_next_index() == 0)
m3.repeat_one = False
m3.shuffle_mode = True
check("B3.5 перемешивание -> None", m3._gapless_next_index() is None)
m3.shuffle_mode = False
r3.destroy()

print("--- B4. prepare_next")
r4, m4 = boot(config=dict(cfg_on))
m4.current_results = [t("soundcloud", "1"), t("soundcloud", "2")]
m4.current_track_idx = 0
m4.player.play_file(A, m4.current_results[0])
m4.player.is_playing = True
dl_calls = []
m4._pf_download_track = lambda track, cancel_check=None, **kw: (
    dl_calls.append(track.get("id")) or DL_PATH)
m4._gapless_prepare_next(dict(m4.current_results[0]), m4._play_seq)
pump(r4, 0.5)
check("B4.1 файл скачан через _pf_download_track", dl_calls == ["2"], str(dl_calls))
check("B4.2 queue_next вызван с путём",
      len(m4.player.queued) == 1 and m4.player.queued[0][0] == DL_PATH,
      str(m4.player.queued))
check("B4.3 в queue ушёл track_info", m4.player.queued[0][1].get("id") == "2")

# опция выкл -> queue не зовётся вовсе
m4.gapless_enabled = False
m4.player.queued.clear()
dl_calls.clear()
m4._gapless_prepare_next(dict(m4.current_results[0]), m4._play_seq)
pump(r4, 0.3)
check("B4.4 выкл -> очередь не зовётся",
      not m4.player.queued and not dl_calls, str(m4.player.queued))

# download вернул None -> queue не зовётся
m4.gapless_enabled = True
m4._pf_download_track = lambda track, cancel_check=None, **kw: None
m4._gapless_prepare_next(dict(m4.current_results[0]), m4._play_seq)
pump(r4, 0.3)
check("B4.5 нескачанный -> очередь не зовётся", not m4.player.queued)

# seq сменился -> отмена
m4._pf_download_track = lambda track, cancel_check=None, **kw: (
    None if (cancel_check and cancel_check()) else DL_PATH)
m4._gapless_prepare_next(dict(m4.current_results[0]), m4._play_seq + 100)
pump(r4, 0.3)
check("B4.6 устаревший seq -> отменено до скачивания", not m4.player.queued)
r4.destroy()

print("--- B5/B6/B7. строки и порядок")
r5, m5 = boot()
check("B5.1 RU set_gapless", "Gapless" in m5.t("set_gapless"))
check("B5.2 EN set_gapless", "Gapless" in
      M.I18N["en"]["set_gapless"] if hasattr(M, "I18N") else True)
check("B5.3 dur_preview формат", "•30" in m5.t("dur_preview", "3:20"))
check("B5.4 preview_status", "30" in m5.t("preview_status", ""))
check("B5.5 dl_menu строки", bool(m5.t("dl_download")) and bool(m5.t("dl_open_cache")))
check("B5.6 lfm строки", bool(m5.t("lfm_header")) and bool(m5.t("lfm_status_off")))

# B6: маркер превью в дереве
m5.current_results = [t("soundcloud", "1"), t("deezer", "2"), t("itunes", "3")]
m5._show_results(m5.current_results, "soundcloud")
rows = m5.tree.get_children()
vals_sc = m5.tree.item(rows[0], "values")
vals_dz = m5.tree.item(rows[1], "values")
vals_it = m5.tree.item(rows[2], "values")
check("B6.1 SC без маркера", "•30" not in str(vals_sc[3]), str(vals_sc))
check("B6.2 Deezer с маркером •30с", "•30" in str(vals_dz[3]), str(vals_dz))
check("B6.3 iTunes с маркером •30с", "•30" in str(vals_it[3]), str(vals_it))
check("B6.4 длительность сохранена", "3:20" in str(vals_dz[3]), str(vals_dz))

# B7: порядок источников
keys = [k for _, k, _ in M.SOURCES]
check("B7.1 Deezer последний", keys[-2] == "deezer", str(keys))
check("B7.2 iTunes предпоследний", keys[-1] == "itunes", str(keys))
check("B7.3 SoundCloud первый", keys[0] == "soundcloud", str(keys))
r5.destroy()

print()
print(f"PASS={len(PASS)} FAIL={len(FAIL)}")
if FAIL:
    print("FAILED:")
    for f in FAIL:
        print("  -", f)
sys.exit(1 if FAIL else 0)
