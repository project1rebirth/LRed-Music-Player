"""Repro v2: панель текста открыта СЕРЕДИНЫ длинной песни (40 строк).
Проверяем не только _cur, но и РЕАЛЬНЫЙ скролл канваса (yview) + скриншот.

A) фетч мгновенный (кэш) — set_result ДО маппинга канваса;
B) фетч с задержкой 1.2 с (сеть) — set_result ПОСЛЕ маппинга.
"""
import os, sys, time, wave, struct, math, threading

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

import tkinter as tk
import main as M

class FakeSC:
    client_id = None
    def search(self, q, limit=20): return []
    def get_related(self, tid, limit=5): return []
    def get_stream_url(self, tid): return "http://f/" + str(tid)
    def download_cover(self, url): return None
class FakeBC:
    def search(self, q, limit=20): return []
    def get_stream_url(self, url): return "http://f/bc"
    def download_cover(self, url): return None
class FakeYT:
    def search(self, q, limit=15): return []
    def download_track(self, url, p, **k): return None
class FakeDZ:
    def search(self, q, limit=20): return []
    def get_stream_url(self, tid): return "http://f/dz"
    def download_cover(self, url): return None
class FakeIT:
    def search(self, q, limit=20): return []
    def get_stream_url(self, tid): return "http://f/it"
    def download_cover(self, url): return None
class FakeAU:
    def search(self, q, limit=20): return []
    def get_stream_url(self, tid): return "http://f/au"
    def download_cover(self, url): return None
class FakeFav:
    def add(self, tr): return True
    def remove(self, i): return True
    def remove_by_track(self, tr): return True
    def get_all(self): return []
    def is_favorite(self, tr): return False
class FakeMeta:
    def fetch(self, *a, **k): return {}

M.SoundCloudAPI = FakeSC; M.BandcampAPI = FakeBC; M.YouTubeAPI = FakeYT
M.DeezerAPI = FakeDZ; M.iTunesAPI = FakeIT; M.AudiusAPI = FakeAU
M.FavoritesManager = FakeFav; M.MetadataFetcher = FakeMeta

fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))
    if not cond: fails.append(name)

def pump(sec=0.3, verbose=False):
    end = time.time() + sec
    import cProfile, pstats, io
    while time.time() < end:
        t1 = time.time()
        root.update()
        dt = time.time() - t1
        if verbose and dt > 0.3:
            # медленный update() уже прошёл — профилируем СЛЕДУЮЩИЙ такой же
            break
        time.sleep(0.02)
    else:
        return
    # профилируем до следующего медленного вызова
    for _ in range(400):
        t1 = time.time()
        pr = cProfile.Profile()
        pr.enable()
        root.update()
        pr.disable()
        dt = time.time() - t1
        if dt > 0.3:
            print(f"  [{ts()}] МЕДЛЕННЫЙ update() {dt:.2f} c — ПРОФИЛЬ:")
            s = io.StringIO()
            ps = pstats.Stats(pr, stream=s).sort_stats("cumulative")
            ps.print_stats(16)
            print("\n".join(l for l in s.getvalue().splitlines() if l.strip())[:3200])
            return
        time.sleep(0.02)

# 40 строк по 4 c = 160 c песня
N = 40
LYRICS = [(i * 4.0, f"Строка номер {i:02d} — тут какой-то текст песни для прокрутки") for i in range(N)]

class DelayFetcher:
    """Фетчер с настраиваемой задержкой (имитация сети LRCLIB)."""
    def __init__(self, delay): self.delay = delay
    def fetch(self, artist, title, duration=None, audio_path=None):
        if self.delay: time.sleep(self.delay)
        return {"kind": "synced", "lines": LYRICS, "plain": None,
                "source": "lrclib", "instrumental": False}

track = {"source": "soundcloud", "id": "1", "artist": "Тест Артист",
         "title": "Тестовая песня", "duration": 160000, "url": "http://x"}

def make_fake_player(mp, pos_holder):
    """Патчим get_position/mp.player так, чтобы позиция бралась из pos_holder['v']."""
    real = mp.player
    def fake_get_position():
        return pos_holder["v"]
    real.get_position = fake_get_position
    real.is_playing = True
    real.is_paused = False
    real.duration = 160.0
    return real

def view_state(p):
    top, bottom = p.canvas.yview()
    vh = max(p.canvas.winfo_height(), 1)
    total = float(p.canvas.tk.splitlist(p.canvas.cget("scrollregion"))[3] or 0)
    if total <= 0: return None
    vh_frac = min(1.0, vh / total)
    target = None
    for (_, cid, role) in p._chunks:
        tags = p.canvas.gettags(cid)
        if role == "dim" and tags and tags[0] == "line" and tags[1] == str(p._cur):
            bbox = p.canvas.bbox(cid)
            if bbox: target = (bbox[1] + bbox[3]) / 2.0
    if target is None: return None
    target_frac = target / total
    pos_in_view = (target_frac - top) / vh_frac   # где строка внутри видимой части: 0=верх, 1=низ
    return {"top": top, "target_frac": target_frac, "vh_frac": vh_frac,
            "pos_in_view": pos_in_view, "cur_on_screen": -0.05 <= pos_in_view <= 1.05}

root = tk.Tk()
mp = M.LRed(root)
pump(0.3)

pos = {"v": 0.0}
make_fake_player(mp, pos)
mp.current_results = [track]
mp.current_track_idx = 0

# ---- глобальная трассировка тиков и UI-очереди ----
orig_tick = mp._schedule_ui_update
orig_pumpq = mp._pump_ui_queue
def tick_dbg():
    TRACE.append(("tick", ts()))
    orig_tick()
def pumpq_dbg():
    nq = mp._ui_queue.qsize()
    TRACE.append(("uiq", ts(), f"qsize={nq}"))
    orig_pumpq()
mp._schedule_ui_update = tick_dbg
mp._pump_ui_queue = pumpq_dbg

# ---- трассировка скролла и ребилдов ----
import traceback
T0 = time.time()
def ts():
    return round(time.time() - T0, 2)
TRACE = []
def _instrument(p):
    cv = p.canvas
    orig_moveto = cv.yview_moveto
    orig_scroll = cv.yview_scroll
    orig_rebuild = p._rebuild_content
    orig_upos = p.update_position
    orig_s2c = p._scroll_to_current
    def moveto(f):
        TRACE.append(("moveto", ts(), round(float(f), 4), cv.winfo_height(),
                      float(cv.tk.splitlist(cv.cget("scrollregion"))[3] or 0),
                      traceback.extract_stack()[-3:-1]))
        return orig_moveto(f)
    def scroll(n, what):
        TRACE.append(("scroll", n, what, cv.winfo_height(),
                      float(cv.tk.splitlist(cv.cget("scrollregion"))[3] or 0)))
        return orig_scroll(n, what)
    def rebuild():
        before = cv.tk.splitlist(cv.cget("scrollregion"))
        orig_rebuild()
        after = cv.tk.splitlist(cv.cget("scrollregion"))
        TRACE.append(("rebuild", ts(), p._kind, f"lines={len(p._lines)}", f"cur={p._cur}",
                      f"sr={before[3] if len(before)>3 else '?'}->{after[3] if len(after)>3 else '?'}",
                      f"w={cv.winfo_width()} h={cv.winfo_height()}",
                      f"chunks={len(p._chunks)}"))
        return None
    def upos(pos):
        before = p._cur
        orig_upos(pos)
        if before != p._cur:
            TRACE.append(("upos", ts(), f"pos={round(float(pos),1)}", f"cur {before}->{p._cur}"))
        return None
    def s2c():
        # логируем что нашёл поиск целевой строки
        import tkinter.font as tkfont
        target_y = None
        for (_, cid, role) in p._chunks:
            tags = cv.gettags(cid)
            if role == "dim" and tags and tags[0] == "line" and tags[1] == str(p._cur):
                b = cv.bbox(cid)
                if b: target_y = (b[1] + b[3]) / 2.0
                break
        vh = max(cv.winfo_height(), 1)
        total = float(cv.tk.splitlist(cv.cget("scrollregion"))[3] or 0)
        TRACE.append(("s2c", ts(), f"cur={p._cur}", f"target_y={target_y}",
                      f"vh={vh}", f"total={total}",
                      f"frac={(target_y - vh*0.4)/total if (target_y and total>0) else None}"))
        return orig_s2c()
    cv.yview_moveto = moveto
    cv.yview_scroll = scroll
    p._rebuild_content = rebuild
    p.update_position = upos
    p._scroll_to_current = s2c
    orig_anim = p._animate_scroll
    def anim(frac, step=0):
        TRACE.append(("anim", ts(), f"step={step}", f"frac={round(frac,4)}",
                      f"yview={round(p.canvas.yview()[0],4)}",
                      f"anim_id={p._anim_id}"))
        try:
            r = orig_anim(frac, step)
        except Exception as e:
            TRACE.append(("anim-EXC", repr(e)))
            raise
        TRACE.append(("anim-done", ts(), f"step={step}", f"new_anim_id={p._anim_id}"))
        return r
    p._animate_scroll = anim

def dump_trace(tag):
    print(f"---- TRACE {tag} ----")
    for t in TRACE[-25:]:
        if t[0] == "moveto":
            _, when, f, vh, total, frames = t
            calls = " <- ".join(f"{fr.filename.split('/')[-1]}:{fr.lineno}({fr.name})" for fr in reversed(frames))
            print(f"  [{when}] moveto({f}) vh={vh} total={total} | {calls}")
        elif t[0] == "rebuild":
            print(f"  [{t[1]}] rebuild", t[2:])
        elif t[0] == "upos":
            print(f"  [{t[1]}] update_position", t[2:])
        elif t[0] == "s2c":
            print(f"  [{t[1]}] scroll_to_current", t[2:])
        elif t[0] == "anim" or t[0] == "anim-done" or t[0] == "anim-EXC":
            print(" ", *t)
        elif t[0] == "tick":
            pass  # тики печатаем сжато ниже
        elif t[0] == "uiq":
            pass
        else:
            print("  scroll", t[1:])
    ticks = [t[1] for t in TRACE if t[0] == "tick"]
    uiqs = [(t[1], t[2]) for t in TRACE if t[0] == "uiq"]
    gaps = [round(b - a, 2) for a, b in zip(ticks, ticks[1:]) if b - a > 0.5]
    print(f"  ТИКИ: n={len(ticks)} первый={ticks[0] if ticks else '-'} последний={ticks[-1] if ticks else '-'} пробелы>0.5с: {gaps}")
    print(f"  UIQ: первый={uiqs[0] if uiqs else '-'} n={len(uiqs)}")

def open_at(pos_sec, fetch_delay, tag):
    pos["v"] = pos_sec
    mp._lyrics_fetcher = DelayFetcher(fetch_delay)
    print(f"[{ts()}] {tag}: открываю панель на pos={pos_sec}")
    mp._toggle_lyrics()
    TRACE.clear()
    _instrument(mp.lyrics_panel)
    pump(3.0, verbose=True)  # ждём фетч + тики + анимацию скролла
    p = mp.lyrics_panel
    dump_trace(tag)
    expected_line = min(int(pos_sec) // 4, N - 1)
    st = view_state(p)
    print(f"{tag}: pos={pos_sec} | _cur={p._cur} (ожид. {expected_line}) | ", end="")
    if st:
        print(f"yview_top={st['top']:.2f} vh_frac={st['vh_frac']:.2f} "
              f"строка={st['target_frac']:.2f} контента, позиция_в_окне={st['pos_in_view']:.2f} (0=верх,0.4=идеал)")
    else:
        print("строка не найдена!")
    check(f"{tag}: подсветка на строке {expected_line}", p._cur == expected_line, f"_cur={p._cur}")
    check(f"{tag}: строка ВИДНА в окне (примерно на 40% высоты)",
          st is not None and st["cur_on_screen"],
          f"top={st['top']:.2f} строка@{st['pos_in_view']:.2f} окна" if st else "none")
    return p

# --- A: мгновенный фетч (кэш), открытие на 100 c (строка 25) ---
p = open_at(100.0, 0.0, "A-мгновенный-фетч")

# --- A2: срабатывают ли вообще after-таймеры на панели в этом окружении ---
fired = []
p.after(100, lambda: fired.append("panel-after"))
root.after(100, lambda: fired.append("root-after"))
p._anim_id = p.after(60, lambda: fired.append("anim-probe"))
pump(0.5)
print("A2: after-таймеры сработали:", fired, "| anim_id панели:", p._anim_id)
check("A2: after-таймеры панели живут", "panel-after" in fired and "anim-probe" in fired, str(fired))

try:
    from PIL import ImageGrab
    ImageGrab.grab(xdisplay=":98").save("/tmp/lyr_mid_A.png")
except Exception as e:
    print("SKIP shot:", e)

# --- закрыли, B: сетевой фетч 1.2 c, открытие на 120 c (строка 30) ---
mp._hide_lyrics_panel(); pump(0.4)
p = open_at(120.0, 1.2, "B-сетевой-фетч")
try:
    from PIL import ImageGrab
    ImageGrab.grab(xdisplay=":98").save("/tmp/lyr_mid_B.png")
except Exception as e:
    print("SKIP shot:", e)

# --- C: открыли на 120 c, подождали смену строки -> едет ли дальше ---
pos["v"] = 124.5; pump(0.8)
st = view_state(p)
print(f"C: pos=124.5 | _cur={p._cur} (ожид. 31) | ", end="")
if st:
    print(f"позиция_в_окне={st['pos_in_view']:.2f}")
else:
    print("строка не найдена!")
check("C: следующая строка подсветилась и видна", p._cur == 31 and st and st["cur_on_screen"],
      f"_cur={p._cur}, окно@{st['pos_in_view']:.2f}" if st else f"_cur={p._cur}")

mp._hide_lyrics_panel(); pump(0.2)
root.destroy()
print("\n===== REPRO v2:", "FAIL " + str(fails) if fails else "ALL OK", "=====")
sys.exit(1 if fails else 0)
