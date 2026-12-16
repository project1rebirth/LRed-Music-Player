"""ЧЕСТНЫЙ тест lyrics-синхронизации — без подмен плеера и без подгонок.

Чем он отличается от предыдущих стендов (это принципиально):
  * ПОЗИЦИЯ РЕАЛЬНАЯ: настоящий AudioPlayer играет настоящий MP3 (SDL dummy
    driver тикает в реальном времени — проверено probe_real_clock.py);
    никакой manual_pos, позиция читается только через player.get_position().
  * ПЕРЕМОТКА РЕАЛЬНАЯ: player.seek() — SDL_mixer реально переставляет
    декодер (проверено по фактическому PCM через disk-драйвер).
  * ТЕКСТ РЕАЛЬНЫЙ: сайдкар .lrc рядом с файлом, неровные тайминги
    (инструментал-пауза 18 с, финальный бурст строк по 1.3 с), никакого
    фейкового фетчера; сеть не нужна, но загрузчик — настоящий.
  * ПУТЬ ПОЛЬЗОВАТЕЛЯ РЕАЛЬНЫЙ: панель открывается горячей клавишей Ctrl+L
    (событие Tk), перемотки — через seek, клик по строке — событие мыши.
  * ОЖИДАНИЯ ЧЕСТНЫЕ: контракт «подсвечена строка, которая звучит сейчас»
    с допуском 0.8 с (опережение + тик UI), а точное равенство — когда позиция
    дальше 1.2 с от границ строк. Никаких констант из недр lyrics.py.

Сценарии (пользовательский баг v1.3.38: «включение текста НЕ в начале песни,
а в середине/конце — текст не синхронизирован»):
  T1 контроль: открытие в НАЧАЛЕ песни — работает (эталон юзера).
  T2 БАГ: перемотка в СЕРЕДИНУ (инструментал-зона), затем открытие панели
     (кэш-путь, set_result мгновенно) — подсветка обязана встать на строку,
     звучащую сейчас, и ВИД обязан быть на ней, не дожидаясь смены строки.
  T3 БАГ: перемотка в КОНЕЦ (бурст коротких строк), открытие через настоящий
     фетч (сброс _lyrics_state) — то же требование + смена строк по 1.3 с.
  T4 перемотка при ОТКРЫТОЙ панели: назад/вперед/в инструментал-паузу —
     подсветка прыгает и стоит на месте в паузе между строками.
  T5 клик по строке = перемотка (реальный seek плеера).
  T6 пауза + открытие в середине — подсветка на замороженной позиции.
"""
import bisect
import math
import os
import struct
import subprocess
import sys
import time
import wave
import array

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

MEDIA_DIR = "/tmp/lred_honest"
MP3 = os.path.join(MEDIA_DIR, "Честный Артист - Песня Проверка Синхрон.mp3")
SR, SEG = 8000, 5.0
SONG_LEN = 165.0

# ---- неровный, как у живых людей, тайминг строк -------------------------
TIMES = [1.8, 5.2, 9.9, 14.3, 18.1, 22.6, 27.4, 33.2, 38.9, 44.1, 49.6,
         55.3, 61.8, 66.4,                      # куплет 1
         84.6, 88.9, 93.4, 97.2, 101.8, 107.5, 112.3, 117.9, 123.6, 129.1,
         134.8, 140.2,                          # после инструментала (пауза 18.2 c)
         144.0, 145.3, 146.6, 147.9, 149.2, 150.5, 151.8, 153.1]  # бурст 1.3 c
LINES = [(t, f"Строка {i + 1:02d}: здесь звучит куплет и проверяется подсветка")
         for i, t in enumerate(TIMES)]
ARTIST, TITLE = "Честный Артист", "Песня Проверка Синхрон"


def make_media():
    """Настоящий MP3 (тон-линейка: частота кодирует время) + сайдкар .lrc."""
    os.makedirs(MEDIA_DIR, exist_ok=True)
    wav = os.path.join(MEDIA_DIR, "tone_ruler.wav")
    n_total = int(SONG_LEN * SR)
    a = array.array("h", bytes(2 * n_total))
    for i in range(n_total):
        seg = int(i / SR / SEG)
        f = 200 + 20 * min(seg, 32)
        a[i] = int(11000 * math.sin(2 * math.pi * f * (i % int(SEG * SR)) / SR))
    w = wave.open(wav, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(a.tobytes()); w.close()
    from imageio_ffmpeg import get_ffmpeg_exe
    ff = get_ffmpeg_exe()
    r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", wav,
                        "-codec:a", "libmp3lame", "-b:a", "128k", MP3],
                       capture_output=True, text=True)
    if r.returncode != 0 or os.path.getsize(MP3) < 100 * 1024:
        raise RuntimeError(f"ffmpeg mp3 failed: {r.stderr[-300:]}")
    def stamp(t):
        return f"[{int(t // 60):02d}:{t % 60:05.2f}]"
    lrc = "[ar:%s]\n[ti:%s]\n" % (ARTIST, TITLE) + \
          "\n".join(f"{stamp(t)} {txt}" for t, txt in LINES) + "\n"
    for side in (MP3 + ".lrc", MP3[:-4] + ".lrc"):
        with open(side, "w", encoding="utf-8") as f:
            f.write(lrc)


def build_stand():
    """Приложение НАСТОЯЩЕЕ; фейкуются только сетевые поисковики (сеть вне скоупа)."""
    import tkinter as tk
    import main as M
    from lyrics import LyricsFetcher

    class _Empty:  # общий пустой поисковик
        client_id = None

        def search(self, q, limit=20): return []
        def get_related(self, tid, limit=5): return []
        def get_stream_url(self, tid): return "http://f/"
        def download_cover(self, url): return None

    class FakeYT:
        def search(self, q, limit=15): return []
        def download_track(self, url, p, **k): return None

    class FakeFav:
        def add(self, tr): return True
        def remove(self, i): return True
        def remove_by_track(self, tr): return True
        def get_all(self): return []
        def is_favorite(self, tr): return False

    class FakeMeta:
        def fetch(self, *a, **k): return {}

    M.SoundCloudAPI = _Empty; M.BandcampAPI = _Empty; M.YouTubeAPI = FakeYT
    M.DeezerAPI = _Empty; M.iTunesAPI = _Empty; M.AudiusAPI = _Empty
    M.FavoritesManager = FakeFav; M.MetadataFetcher = FakeMeta
    # LyricsFetcher и AudioPlayer — НАСТОЯЩИЕ (не подменяем!)

    root = tk.Tk()
    root.geometry("1000x700")
    mp = M.LRed(root)
    if mp._lyrics_open:
        mp._hide_lyrics_panel()
    mp.current_results = [{"source": "soundcloud", "id": "1",
                           "artist": ARTIST, "title": TITLE,
                           "duration": int(SONG_LEN * 1000), "url": "http://x"}]
    mp.current_track_idx = 0
    mp._lyrics_shift_ms = 0
    return root, mp


fails = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" | {extra}" if (extra and not cond) else ""))
    if not cond:
        fails.append(name)


# -------------------------- честные проверки -------------------------------

def check_one(p, pos, exact=True):
    """Контракт юзера: подсвечена строка, которая звучит СЕЙЧАС.
    Допуск 0.8 c (опережение 0.15 + тик UI 0.25 + латентность)."""
    times, cur = p._times, p._cur
    n = len(times)
    if n < 2:
        return False, "нет строк в панели"
    if cur < 0:
        return (True, "") if pos < times[0] - 0.5 else \
            (False, f"нет подсвеченной строки при pos={pos:.2f}")
    t_cur = times[cur]
    t_next = times[cur + 1] if cur + 1 < n else 1e9
    if t_cur > pos + 0.8:
        return False, f"подсветка ИЗ БУДУЩЕГО: строка {cur} (t={t_cur:.2f}) при pos={pos:.2f}"
    if t_next <= pos - 0.8:
        return False, (f"подсветка ОТСТАЛА: строка {cur} (t={t_cur:.2f}), "
                       f"а строка {cur + 1} звучит с t={t_next:.2f}, pos={pos:.2f}")
    if exact:
        exp = bisect.bisect_right(times, pos) - 1
        lo = times[exp] if exp >= 0 else -9.0
        hi = times[exp + 1] if exp + 1 < n else 1e9
        if cur != exp and (pos - lo) > 1.2 and (hi - pos) > 1.2:
            return False, (f"подсвечена строка {cur} (t={t_cur:.2f}), "
                           f"а звучит строка {exp} (t={times[exp]:.2f}), pos={pos:.2f}")
    return True, ""


def view_frac(p):
    """Где центр текущей строки внутри видимой части: 0=верх, 0.4=цель."""
    vh = p.canvas.winfo_height()
    if vh <= 1:
        return None
    try:
        sr = p.canvas.tk.splitlist(p.canvas.cget("scrollregion"))
        total = float(sr[3]) if len(sr) >= 4 else 0.0
    except Exception:
        return None
    if total <= 0 or p._cur < 0:
        return None
    target = None
    for (_, cid, role) in p._chunks:
        if role != "dim":
            continue
        tags = p.canvas.gettags(cid)
        if tags and tags[0] == "line" and tags[1] == str(p._cur):
            b = p.canvas.bbox(cid)
            if b:
                target = (b[1] + b[3]) / 2.0
            break
    if target is None:
        return None
    top, _ = p.canvas.yview()
    return (target / total - top) / min(1.0, vh / total)


def poll(cond, timeout):
    end = time.time() + timeout
    while time.time() < end:
        try:
            root.update()
            if cond():
                return True
        except Exception:
            pass
        time.sleep(0.05)
    return False


def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def open_panel(tag, reset_state=False, deadline=2.5):
    """Открыть панель ЧЕРЕЗ Ctrl+L (как юзер), дождаться синхронной подсветки."""
    if reset_state:
        mp._lyrics_state = None
    t0 = time.time()
    root.event_generate("<Control-l>")
    if not poll(lambda: mp._lyrics_open and mp.lyrics_panel is not None, 1.5):
        check(f"{tag}: панель открылась по Ctrl+L", False, "не открылась")
        return None
    synced = poll(
        lambda: mp.lyrics_panel is not None
        and mp.lyrics_panel._kind == "synced"
        and mp.lyrics_panel._cur >= 0
        and check_one(mp.lyrics_panel, mp.player.get_position())[0]
        and view_frac(mp.lyrics_panel) is not None
        and 0.02 <= view_frac(mp.lyrics_panel) <= 0.85,
        deadline)
    dt = time.time() - t0
    if not synced:
        p = mp.lyrics_panel
        pos = mp.player.get_position()
        ok, det = check_one(p, pos)
        check(f"{tag}: панель синхронизировалась за {deadline:.1f} c", False,
              f"за {dt:.2f} c не sync: kind={p._kind} cur={p._cur} pos={pos:.2f} "
              f"frac={view_frac(p)} | {det}")
        return p
    print(f"     ({tag}: до синхрона {dt:.2f} c)")
    check(f"{tag}: панель синхронизировалась за {deadline:.1f} c", dt <= deadline,
          f"до синхрона {dt:.2f} c")
    check(f"{tag}: источник текста = локальный сайдкар", mp.lyrics_panel._source == "local",
          f"source={mp.lyrics_panel._source}")
    return mp.lyrics_panel


def close_panel(tag):
    root.event_generate("<Control-l>")
    ok = poll(lambda: not mp._lyrics_open and mp.lyrics_panel is None, 1.5)
    check(f"{tag}: панель закрылась по Ctrl+L", bool(ok))


def sample(dur, tag, exact=True, settle=0.0):
    """Непрерывный контроль контракта каждые 0.12 c: нарушение ПОСЛЕ окна
    оседания = провал.

    settle — честный допуск ПОСЛЕ перемотки, по времени работы системы, а не
    «на расслабленную проверку»: тик UI 250 мс + анимация прокрутки ~160 мс —
    до ~0.6 c полёта вида к новой строке (замерено: последние нарушения на
    0.5 c, к 0.6 c контракт уже держится). Персистентный рассинхрон v1.3.38
    («висит до смены строки» — десятки секунд) этим окном НЕ перекрывается:
    он гарантированно ловится фазой строгого контроля после 1.0 c."""
    end = time.time() + dur
    t0 = time.time()
    n = 0
    bad = []
    while time.time() < end:
        p = mp.lyrics_panel
        if p is None:
            break
        pos = mp.player.get_position()
        ok, det = check_one(p, pos, exact=exact)
        vf = view_frac(p)
        el = time.time() - t0
        n += 1
        if el < settle:
            pass  # окно оседания после перемотки: тик UI + анимация вида
        elif not ok:
            bad.append(f"[{el:.1f}s] {det}")
        elif vf is None or not (0.10 <= vf <= 0.70):
            bad.append(f"[{el:.1f}s] строка вне окна: frac={None if vf is None else round(vf, 2)} pos={pos:.1f}")
        root.update()
        time.sleep(0.12)
    tail = "; ".join(bad[:8])
    check(f"{tag}: контракт держится непрерывно ({n} проб за {dur:.1f} c)",
          not bad, f"нарушений {len(bad)}: {tail}")


def wait_seek(target, tag, tol=1.3):
    ok = poll(lambda: target - 0.2 <= mp.player.get_position() <= target + tol, 2.5)
    check(f"{tag}: seek({target:.0f}) реально прыгнул (pos={mp.player.get_position():.2f})", bool(ok))


# ============================ ЗАПУСК =======================================

make_media()
root, mp = build_stand()

# ---- честность среды: часы реальные, файл настоящий ----
mp.player.play_file(MP3, {"artist": ARTIST, "title": TITLE})
check("среда: play_file запустил настоящий микшер", mp.player.is_playing and mp.player.duration > 160,
      f"is_playing={mp.player.is_playing} duration={mp.player.duration}")
p0 = mp.player.get_position()
pump(1.2)
p1 = mp.player.get_position()
check("среда: позиция тикает в реальном времени", p1 - p0 >= 1.0,
      f"за 1.2 c позиция ушла на {p1 - p0:.2f} c")

# ---- T1: контроль — открытие в начале (эталон юзера) ----
poll(lambda: mp.player.get_position() >= 2.6, 4.0)  # чтобы строка 0 уже была активна
p = open_panel("T1-начало")
if p:
    # settle=1.0: set_result запускает тот же полёт вида, что и перемотка
    # (тик 250 мс + анимация ~160 мс, до ~0.6 c; под нагрузкой CI-раннера
    # first сэмплы ловят середину полёта — frac доезжает до окна позже).
    # Персистентный рассинхрон этим окном НЕ перекрывается: он нарушает
    # контракт непрерывно ПОСЛЕ оседания (проверено мутационно в v1.3.38).
    sample(3.0, "T1-начало", settle=1.0)
close_panel("T1-начало")

# ---- T2: БАГ ЮЗЕРА — открытие в СЕРЕДИНЕ (кэш-путь) ----
mp.player.seek(86.0)          # инструментал-зона только что кончилась, строка 15
wait_seek(86.0, "T2")
p = open_panel("T2-середина-кэш")
if p:
    check("T2: подсвечена строка, звучащая сейчас",
          check_one(p, mp.player.get_position())[0],
          check_one(p, mp.player.get_position())[1])
    sample(3.0, "T2-середина-кэш", settle=1.0)   # полёт вида после set_result — как у перемотки
close_panel("T2-середина-кэш")

# ---- T3: БАГ ЮЗЕРА — открытие в КОНЦЕ (бурст, настоящий фетч) ----
mp.player.seek(146.9)         # бурст: строки по 1.3 c
wait_seek(146.9, "T3")
p = open_panel("T3-конец-фетч", reset_state=True)
if p:
    # settle=1.0 (как у T4-перемоток): фетч применился, вид ДОЕЗЖАЕТ к строке
    # те же ~0.6 c; под нагрузкой CI-раннера open_panel возвращается на
    # mid-flight (frac=0.79 в первые 0.1 c — живой случай 18.12.2026),
    # после оседания контракт контролируется строго. В бурсте строки по 1.3 c —
    # 2.6 c строгого контроля ловят персистентный рассинхрон гарантированно.
    sample(3.6, "T3-конец-фетч", exact=False, settle=1.0)
close_panel("T3-конец-фетч")

# ---- T4: перемотки при ОТКРЫТОЙ панели ----
p = open_panel("T4-старт", reset_state=False)
if p:
    mp.player.seek(16.0)      # назад, в куплет
    wait_seek(16.0, "T4-назад")
    sample(2.2, "T4-назад", settle=1.0)
    mp.player.seek(76.0)      # в инструментал-паузу (66.4..84.6 — строк нет)
    wait_seek(76.0, "T4-инструментал")
    cur_before_gap = mp.lyrics_panel._cur
    sample(2.4, "T4-инструментал", settle=1.0)
    check("T4: в инструментале подсветка стоит на строке перед паузой",
          mp.lyrics_panel._cur == bisect.bisect_right(TIMES, 76.0) - 1,
          f"cur={mp.lyrics_panel._cur}, ожидалась {bisect.bisect_right(TIMES, 76.0) - 1}")
    mp.player.seek(150.0)     # снова бурст
    wait_seek(150.0, "T4-бурст")
    sample(2.6, "T4-бурст", exact=False, settle=1.0)

# ---- T5: клик по строке = перемотка ----
if mp.lyrics_panel is not None:
    p = mp.lyrics_panel
    k = min(p._cur + 2, len(p._lines) - 1)
    tgt = None
    for (_, cid, role) in p._chunks:
        if role != "dim":
            continue
        tags = p.canvas.gettags(cid)
        if tags and tags[0] == "line" and tags[1] == str(k):
            tgt = p.canvas.bbox(cid)
            break
    if tgt:
        cx = (tgt[0] + tgt[2]) / 2.0
        cy = (tgt[1] + tgt[3]) / 2.0
        ex = int(cx - p.canvas.canvasx(0))
        ey = int(cy - p.canvas.canvasy(0))
        p.canvas.event_generate("<Button-1>", x=ex, y=ey)
        pump(0.5)
        pos = mp.player.get_position()
        check(f"T5: клик по строке {k} перемотал на t={TIMES[k]:.1f} c",
              TIMES[k] - 0.3 <= pos <= TIMES[k] + 1.4, f"pos={pos:.2f}")
        pump(0.6)
        ok, det = check_one(p, mp.player.get_position())
        check("T5: после клика подсветка синхронна", ok, det)
    else:
        check("T5: строка для клика найдена", False, "чанк не найден")
close_panel("T5-конец")

# ---- T6: пауза + открытие в середине ----
mp.player.seek(40.5)
wait_seek(40.5, "T6")
pump(0.4)
mp.player.pause()
P = mp.player.get_position()
p = open_panel("T6-пауза")
if p:
    exp = bisect.bisect_right(TIMES, P) - 1
    check(f"T6: на паузе подсвечена строка {exp} (замороженная позиция {P:.1f} c)",
          p._cur == exp, f"cur={p._cur}")
    pump(0.8)  # даём анимации прокрутки доиграть до цели (frac=0.4)
    vf = view_frac(p)
    check("T6: строка видна в окне", vf is not None and 0.10 <= vf <= 0.70,
          f"frac={None if vf is None else round(vf, 2)}")
    mp.player.pause()  # resume
    pump(0.8)
    check("T6: после снятия паузы позиция пошла",
          mp.player.get_position() > P + 0.5, f"pos={mp.player.get_position():.2f}")
close_panel("T6-конец")

root.destroy()
print("\n===== LYRICS HONEST:", ("FAIL " + str(fails)) if fails else "ALL OK", "=====")
sys.exit(1 if fails else 0)
