"""Регресс-тест v1.3.38: панель текста, открытая СЕРЕДИНЫ/КОНЦА песни.

Баг: при открытии панели не в начале песни вид прокрутки оставался не на
текущей строке (строка за верхним краем окна) и НЕ исправлялся, пока не
менялась строка — в середине/конце песни (редкие строки) «не синхронизировано»
висело десятки секунд.

Причины (все в lyrics.py):
  1) _scroll_to_current считал высоту окна через winfo_height() == 1
     (канвас ещё не замаплен — кэш-результат применён синхронно при открытии);
  2) _rebuild_content никогда не возвращал вид к текущей строке после смены
     геометрии (маппинг/ресайз -> scrollregion меняется, yview-доля остаётся);
  3) _animate_scroll не отменял предыдущую анимацию — шаги старой анимации
     перебивали новую (последней пишет та, что завершилась позже).

Сценарии:
  A) кэш-попадание (мгновенный set_result ДО маппинга), позиция не меняется:
     вид ОБЯЗАН доехать до текущей строки без смены строки (раньше висел).
  B) сетевой фетч 1.0 c (set_result ПОСЛЕ маппинга) — то же требование.
  C) смена строки при открытой панели — подсветка и вид едут дальше.
  D) быстрые смены строки (пересечение анимаций) — итог: последняя строка.
  E) ручная прокрутка (follow=False) — rebuild не выдёргивает вид насильно.
"""
import os, sys, time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import tkinter as tk
import main as M
from lyrics import K_SYNCED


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


class _FakePlayer(M.AudioPlayer):
    """Позиция полностью ручная: get_position() читает self.manual_pos."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.is_playing = True
        self.is_paused = False
        self.duration = 160.0
        self.manual_pos = 0.0

    def get_position(self):
        return self.manual_pos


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
M.AudioPlayer = _FakePlayer
M.FavoritesManager = FakeFav; M.MetadataFetcher = FakeMeta

N = 40  # строк по 4 c = 160 c «песня»
LYRICS = [(i * 4.0, f"Строка {i:02d} — текст песни для проверки прокрутки канваса")
          for i in range(N)]
track = {"source": "soundcloud", "id": "1", "artist": "Артист Тест",
         "title": "Песня Тест", "duration": 160000, "url": "http://x"}


class DelayFetcher:
    def __init__(self, delay): self.delay = delay
    def fetch(self, artist, title, duration=None, audio_path=None):
        if self.delay:
            time.sleep(self.delay)
        return {"kind": K_SYNCED, "lines": LYRICS, "plain": None,
                "source": "lrclib", "instrumental": False}


fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))
    if not cond:
        fails.append(name)


root = tk.Tk()
root.geometry("1000x700")
mp = M.LRed(root)
mp.current_results = [track]
mp.current_track_idx = 0
mp._lyrics_shift_ms = 0


def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def expected_line(pos):
    return max(-1, min(N - 1, int((pos + 0.15) // 4)))


def view_pos(p):
    """Позиция текущей строки ВНУТРИ видимой части: 0=верх, 0.4=идеал, <0/ >1=не видна."""
    top, _ = p.canvas.yview()
    vh = p.canvas.winfo_height()
    if vh <= 1:
        return None
    total = float(p.canvas.tk.splitlist(p.canvas.cget("scrollregion"))[3] or 0)
    if total <= 0:
        return None
    target = None
    for (_, cid, role) in p._chunks:
        tags = p.canvas.gettags(cid)
        if role == "dim" and tags and tags[0] == "line" and tags[1] == str(p._cur):
            b = p.canvas.bbox(cid)
            if b:
                target = (b[1] + b[3]) / 2.0
            break
    if target is None:
        return None
    vh_frac = min(1.0, vh / total)
    return (target / total - top) / vh_frac


def open_mid(pos_sec, fetch_delay, tag):
    """Открыть панель на середине; вернуть панель."""
    mp.player.manual_pos = pos_sec
    mp._lyrics_fetcher = DelayFetcher(fetch_delay)
    mp._toggle_lyrics()
    pump(3.0)  # маппинг + фетч + тики + все пересборки
    p = mp.lyrics_panel
    exp = expected_line(pos_sec)
    check(f"{tag}: подсветка на строке {exp}", p._cur == exp, f"_cur={p._cur}")
    vp = view_pos(p)
    check(f"{tag}: строка ВИДНА и на ~40% высоты (0.15..0.65)",
          vp is not None and 0.15 <= vp <= 0.65,
          f"позиция строки в окне={vp if vp is None else round(vp, 2)}")
    return p


def close_panel():
    mp._hide_lyrics_panel()
    pump(0.4)


# ---------- A: кэш-попадание, позиция НЕ меняется 6 c ----------
# (раньше: строка за верхним краем окна висела, пока не сменится строка)
p = open_mid(100.0, 0.0, "A-кэш-мгновенно")
for i in range(12):  # ещё 2.4 c после первых 3 c: позиция та же, строка та же
    pump(0.2)
    vp = view_pos(p)
    if vp is not None and 0.15 <= vp <= 0.65:
        break
vp = view_pos(p)
check("A: вид ДОЕХАЛ до строки без смены строки (синхронизация не «висит»)",
      vp is not None and 0.15 <= vp <= 0.65,
      f"позиция строки в окне={vp if vp is None else round(vp, 2)}")
close_panel()

# ---------- B: сетевой фетч 1.0 c ----------
p = open_mid(120.0, 1.0, "B-фетч-1c")
close_panel()

# ---------- C: смена строки при открытой панели ----------
p = open_mid(100.0, 0.0, "C-старт")
mp.player.manual_pos = 124.5   # строка 31
pump(0.6)
check("C: строка 31 подсветилась", p._cur == 31, f"_cur={p._cur}")
vp = view_pos(p)
check("C: вид поехал за строкой", vp is not None and 0.15 <= vp <= 0.65,
      f"позиция={vp if vp is None else round(vp, 2)}")
close_panel()

# ---------- D: быстрые смены строки (гонка анимаций) ----------
p = open_mid(20.0, 0.0, "D-старт")
for pos in (60.0, 100.0, 140.0):   # строки 15, 25, 35 подряд с интервалом 0.12 c
    mp.player.manual_pos = pos
    pump(0.12)
pump(1.2)  # все анимации доиграли
check("D: итоговая подсветка = последняя строка (35)", p._cur == 35, f"_cur={p._cur}")
vp = view_pos(p)
check("D: вид на последней строке, а не где-то по дороге",
      vp is not None and 0.15 <= vp <= 0.65,
      f"позиция={vp if vp is None else round(vp, 2)}")
close_panel()

# ---------- E: ручная прокрутка — rebuild не выдёргивает вид ----------
p = open_mid(100.0, 0.0, "E-старт")
p._follow = False
try:
    p.canvas.yview_moveto(0.0)   # ушли вручную в начало текста
except tk.TclError:
    pass
pump(0.1)
p.canvas.event_generate("<Configure>")  # ресайз -> дебаунс-ребилд
pump(0.5)
top = p.canvas.yview()[0]
check("E: при ручной прокрутке rebuild не вернул вид насильно", top < 0.2,
      f"yview_top={round(top, 2)}")
close_panel()

root.destroy()
print("\n===== LYRICS MID-OPEN:", "FAIL " + str(fails) if fails else "ALL OK", "=====")
sys.exit(1 if fails else 0)
