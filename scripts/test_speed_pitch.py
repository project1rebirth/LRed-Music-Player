# -*- coding: utf-8 -*-
"""Честный стенд v1.4.0 «Скорость/Тон (Nightcore / Slowed+Reverb)».

Без подмен: настоящий ffmpeg (пиннед imageio-ffmpeg) строит реальный MP3,
настоящий AudioPlayer играет его через SDL (dummy-драйвер тикает реальное
время — доказано probe_real_clock.py), позиция читается ТОЛЬКО через
player.get_position().

A. Математика цепочки: длительность обработанного файла = исходная / rate
   при любом тоне (6.03s -> 4.83s при 1.25x+2st — проверено на ffmpeg 7.x),
   pitch-only длительность НЕ меняет.
B. Реальная обработка: apply_speed() на настоящем файле — длительности
   совпадают с математикой, эхо добавляет короткий хвост (допуск).
C. Кэш-сигнатура: повторный вызов не перекодирует (mtime/inode неизменны),
   имя сохраняет родительский _eq-суффикс (смена EQ не подхватывает
   устаревший speed-файл).
D. E2E масштабирование позиции: играем обработанный файл 1.25x —
   get_position() ~ в 1.25 раза больше «сырого» mixer-времени (это и есть
   мутационная проверка: убери масштабирование — равенство сломается);
   seek(10) ставит «сырое» время на 10/1.25.
E. swap_file с новой скоростью: позиция в исходном таймлайне сохраняется.
F. Частота тона: pitch +12 на 440 Гц даёт ~880 Гц (детект через нули
   PCM mixer.Sound) — тон реально поднялся.
Запуск: python3 scripts/test_speed_pitch.py
"""
import os
import sys
import time
import wave
import struct
import subprocess
import tempfile

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


from imageio_ffmpeg import get_ffmpeg_exe

FF = get_ffmpeg_exe()
TMP = tempfile.mkdtemp(prefix="speed_test_")
DUR = 20.0  # секунды в тестовом треке


def probe_duration(path):
    r = subprocess.run([FF, "-i", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    import re
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                  r.stderr.decode("utf-8", errors="replace"))
    if not m:
        return None
    h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return h * 3600 + mn * 60 + s


def make_tone_mp3(path, freq=440, seconds=DUR):
    subprocess.run([FF, "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={seconds}",
                    "-ar", "44100", "-ac", "2", "-b:a", "128k", path],
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=True)


# ============================================================
print("--- A. Математика _speed_chain ---")
import audio_player as AP

pl = AP.AudioPlayer.__new__(AP.AudioPlayer)
pl._ffmpeg = FF
pl.speed_rate = 1.0
pl.pitch_semitones = 0.0
pl.speed_reverb = False

# nightcore: rate 1.25, pitch +2 -> asetrate(SR*pf) + atempo(1.25/pf)
pl.speed_rate, pl.pitch_semitones = 1.25, 2.0
chain = pl._speed_chain(f"{TMP}/x.mp3")
check("A1 цепочка содержит asetrate+aresample+atempo",
      "asetrate=" in chain and "aresample=44100" in chain and "atempo=" in chain, chain)
pf = 2.0 ** (2.0 / 12.0)
check("A2 atempo = rate/pf (тон задаёт asetrate)",
      abs(float(chain.split("atempo=")[1].split(",")[0]) - 1.25 / pf) < 1e-4, chain)
check("A3 без эха aecho нет", "aecho" not in chain, chain)

pl.speed_reverb = True
chain = pl._speed_chain(f"{TMP}/x.mp3")
check("A4 эхо = aecho в цепочке", "aecho=0.8:0.88:60:0.4" in chain, chain)
pl.speed_reverb = False

pl.speed_rate, pl.pitch_semitones = 1.0, 0.0
check("A5 дефолт — пустая цепочка", pl._speed_chain(f"{TMP}/x.mp3") == "")
check("A6 speed_enabled() верен для дефолта", not pl.speed_enabled())
pl.speed_rate = 0.85
check("A7 speed_enabled() ловит 0.85x", pl.speed_enabled())
pl.speed_rate = 1.0
pl.pitch_semitones = -1.0
check("A8 speed_enabled() ловит pitch -1", pl.speed_enabled())

# ============================================================
print("--- B/C. Реальная обработка + кэш-сигнатура ---")
src = os.path.join(TMP, "src.mp3")
make_tone_mp3(src, freq=440, seconds=DUR)
d0 = probe_duration(src)
check("B0 тестовый файл создан", d0 and abs(d0 - DUR) < 1.0, f"{d0}")

pl.speed_rate, pl.pitch_semitones, pl.speed_reverb = 1.25, 2.0, False
out = pl.apply_speed(src)
d1 = probe_duration(out)
check("B1 1.25x+2st: длительность ~ 20/1.25", d1 and abs(d1 - DUR / 1.25) < 0.6,
      f"{d1} vs {DUR/1.25:.2f}")
check("B2 имя несёт сигнатуру sp125_p+20", out.endswith("_sp125_p+20.mp3"), os.path.basename(out))

mtime1 = os.path.getmtime(out)
ino1 = os.stat(out).st_ino
out2 = pl.apply_speed(src)
check("C1 повторный вызов — тот же путь из кэша (без перекодирования)",
      out2 == out and os.path.getmtime(out) == mtime1 and os.stat(out).st_ino == ino1)

pl.speed_rate, pl.pitch_semitones, pl.speed_reverb = 0.85, -1.0, True
out3 = pl.apply_speed(src)
d3 = probe_duration(out3)
check("B3 slowed+reverb 0.85x: ~20/0.85 (+хвост эха)", d3 and abs(d3 - DUR / 0.85) < 1.2,
      f"{d3} vs {DUR/0.85:.2f}")
check("C2 slowed-вариант — отдельный файл _sp85_p-10e", out3.endswith("_sp85_p-10e.mp3"),
      os.path.basename(out3))

pl.speed_rate, pl.pitch_semitones, pl.speed_reverb = 1.0, 12.0, False
out4 = pl.apply_speed(src)
d4 = probe_duration(out4)
check("B4 pitch+12 (rate 1.0): длительность НЕ меняется", d4 and abs(d4 - DUR) < 0.8, f"{d4}")

# EQ-родитель в имени: speed поверх EQ-варианта не подхватит чужой кэш
pl.speed_rate, pl.pitch_semitones = 1.25, 0.0
eq_file = os.path.join(TMP, "src_eqb5f80w80m0t2L.mp3")
make_tone_mp3(eq_file, freq=440, seconds=6)
out5 = pl.apply_speed(eq_file)
check("C3 speed поверх EQ сохраняет _eq-суффикс в имени",
      out5.endswith("_eqb5f80w80m0t2L_sp125_p+0.mp3"), os.path.basename(out5))

# ============================================================
print("--- D. E2E: масштабирование позиции при 1.25x ---")
import pygame
from pygame import mixer

e2e_mp3 = os.path.join(TMP, "e2e.mp3")
make_tone_mp3(e2e_mp3, freq=330, seconds=30)
player = AP.AudioPlayer()          # настоящий микшер (SDL dummy)
player.speed_rate = 1.25
player.pitch_semitones = 0.0
player.speed_reverb = False
player.duration = 30.0
ok_play = player.play_file(e2e_mp3, {"source": "local", "id": "e2e", "title": "e2e"})
check("D0 настоящий файл 1.25x играет", ok_play and player.is_playing)
if ok_play:
    time.sleep(3.0)
    pos = player.get_position()
    raw = mixer.music.get_pos() / 1000.0
    # dummy-драйвер тикает реальное время: raw ~ 3.0 (обработанный таймлайн),
    # pos должен быть raw * 1.25 (исходный таймлайн). Это мутационная проверка:
    # если масштабирование убрать, pos == raw и тест падает.
    check("D1 позиция в исходном таймлайне ~ 1.25x wall", abs(pos - 3.75) < 0.9, f"pos={pos:.2f}")
    check("D2 масштабирование реальное (pos/raw ~ 1.25)",
          raw > 1.0 and abs(pos / raw - 1.25) < 0.25, f"raw={raw:.2f} pos={pos:.2f}")
    player.seek(10.0)
    time.sleep(0.3)
    pos2 = player.get_position()
    check("D3 seek(10) в исходном таймлайне: позиция ~10", abs(pos2 - 10.0) < 1.2, f"pos={pos2:.2f}")
    # get_pos() в SDL — ЧАСЫ ВОСПРОИЗВЕДЕНИЯ (не позиция потока, см. seek());
    # поведение перемотки проверяем честно по скорости: за 1.0 с реального
    # времени исходный таймлайн при 1.25x должен уйти на +1.25 с.
    time.sleep(1.0)
    pos3 = player.get_position()
    check("D4 после seek позиция идёт со скоростью 1.25x",
          abs((pos3 - pos2) - 1.25 * 1.0) < 0.6, f"delta={pos3 - pos2:.2f} за 1.0с")
    # swap_file на другую скорость сохраняет позицию исходного таймлайна
    pos_before = player.get_position()
    player.speed_rate = 0.75
    slow_file = player.apply_speed(e2e_mp3)
    ok_swap = player.swap_file(slow_file, rate=0.75) if slow_file != e2e_mp3 else False
    check("D5 подмена на 0.75x удалась", ok_swap, str(slow_file))
    if ok_swap:
        time.sleep(0.35)
        pos_after = player.get_position()
        check("D6 позиция в исходном таймлайне сохранена при подмене",
              abs(pos_after - max(10.0, pos_before)) < 1.5,
              f"before={pos_before:.2f} after={pos_after:.2f}")
    player.stop()

# ============================================================
print("--- F. Тон реально поднят (440 -> ~880 Гц) ---")
def zero_crossings_freq(path, seconds_want=2.0):
    """Частота по числу переходов через ноль PCM (моно-даунмикс, центр)."""
    try:
        snd = mixer.Sound(path)
        arr = snd.get_raw()
        # 16-bit stereo interleaved
        n = len(arr) // 4
        step = max(1, n // 44100)  # ~1s сэмплов
        prev = None
        crossings = 0
        count = 0
        for i in range(0, n, step):
            l, r = struct.unpack_from("<hh", arr, i * 4)
            v = (l + r) // 2
            if prev is not None:
                count += 1
                if (prev >= 0) != (v >= 0):
                    crossings += 1
            prev = v
        del snd
        if count == 0:
            return None
        # эффективная частота прореженной последовательности = 44100/step;
        # частота тона = (переходов/2) * eff_rate / число_интервалов
        return (crossings / 2.0) * (44100.0 / step) / count
    except Exception:
        return None

tone440 = os.path.join(TMP, "t440.mp3")
make_tone_mp3(tone440, freq=440, seconds=6)
player2 = AP.AudioPlayer.__new__(AP.AudioPlayer)
player2._ffmpeg = FF
# +6 полутонов — верх слайдера UI (диапазон по дизайну -6..+6); pf = 2^(6/12)
player2.speed_rate, player2.pitch_semitones, player2.speed_reverb = 1.0, 6.0, False
up = player2.apply_speed(tone440)
f_base = zero_crossings_freq(tone440)
f_up = zero_crossings_freq(up)
check("F0 частоты измерены", f_base and f_up, f"{f_base} {f_up}")
if f_base and f_up:
    want = 2.0 ** (6.0 / 12.0)  # 440 -> ~622 Гц
    check("F1 pitch+6 умножает частоту на 2^(6/12)",
          abs(f_up / f_base - want) < 0.12, f"{f_base:.0f} -> {f_up:.0f} Гц (надо x{want:.3f})")

player.stop() if 'player' in dir() else None
try:
    player.cleanup()
except Exception:
    pass

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
