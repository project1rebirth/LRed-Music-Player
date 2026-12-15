"""Долгий тест синхронизации: настоящий AudioPlayer, 30 c wav, сайдкар .lrc.
Открыть панель на середине -> следить за _cur 15 c -> seek назад/вперёд -> снова.
Ловим ЗАЛИПАНИЕ подсветки (cur не меняется при смене позиции).
"""
import os, sys, time, wave, struct, math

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

root = tk.Tk()
mp = M.LRed(root)

def pump(sec=0.3):
    end = time.time() + sec
    while time.time() < end:
        root.update(); time.sleep(0.02)

# --- wav 30 c + lrc (строка каждые 2 c: 0,2,4,...,28 = 15 строк) ---
REPRO = "/tmp/lred_repro"
os.makedirs(REPRO, exist_ok=True)
WAV = os.path.join(REPRO, "track2.wav")
if not os.path.exists(WAV) or os.path.getsize(WAV) < 1000:
    with wave.open(WAV, "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(22050)
        buf = bytearray()
        for i in range(22050 * 30):
            v = int(9000 * math.sin(2 * math.pi * 330.0 * i / 22050.0))
            buf += struct.pack("<hh", v, v)
        w.writeframes(bytes(buf))
LRC = WAV + ".lrc"
with open(LRC, "w", encoding="utf-8") as f:
    for i in range(15):
        mm, ss = divmod(i * 2, 60)
        f.write(f"[{mm:02d}:{ss:02d}] Строка {i} (время {i*2} c)\n")

ltrack = {"source": "local", "id": "2", "artist": "Тест Артист",
          "title": "Длинная песня", "duration": 30000, "url": WAV, "path": WAV}
mp.current_results = [ltrack]
mp.current_track_idx = 0

print("=== 1. play + seek(14) + открыть панель ===")
mp.player.play_file(WAV, ltrack)
pump(0.5)
mp.player.seek(14.0); pump(0.2)
mp._toggle_lyrics(); pump(1.5)
p = mp.lyrics_panel
print("kind:", p._kind, "lines:", len(p._lines))

def expected_line(pos):
    return max(-1, min(14, int(pos) // 2))

print("=== 2. 12 c реального воспроизведения: cur должен идти в ногу ===")
stalls = []
last_cur = p._cur
for i in range(24):          # 24 * 0.5 c = 12 c
    time.sleep(0.5); pump(0.05)
    pos = mp.player.get_position()
    exp = expected_line(pos + 0.15)  # LINE_LEAD
    if p._cur != last_cur:
        print(f"  t={pos:5.2f}  cur={p._cur:2d} (ожид ~{exp})")
        last_cur = p._cur
    if abs(pos - (last_cur * 2)) > 4.0:   # расхождение > 2 строк
        stalls.append((round(pos, 1), p._cur))
if stalls:
    print("  РАСХОЖДЕНИЯ:", stalls)

pos1 = mp.player.get_position()
print(f"позиция после 12 c: {pos1:.1f} (ожид ~{14 + 12.7:.0f})")
ok1 = abs(pos1 - (14 + 12.7)) < 3.0

print("=== 3. seek НАЗАД на 6 c при открытой панели ===")
mp.player.seek(pos1 - 6.0); pump(0.6)
pos2 = mp.player.get_position()
exp2 = expected_line(pos2 + 0.15)
print(f"pos={pos2:.1f} cur={p._cur} (ожид {exp2})")
ok2 = p._cur == exp2

print("=== 4. seek ВПЕРЁД на 8 c ===")
mp.player.seek(pos2 + 8.0); pump(0.6)
pos3 = mp.player.get_position()
exp3 = expected_line(pos3 + 0.15)
print(f"pos={pos3:.1f} cur={p._cur} (ожид {exp3})")
ok3 = p._cur == exp3

print("=== 5. ещё 5 c воспроизведения ===")
bad = []
last_cur = p._cur
for i in range(10):
    time.sleep(0.5); pump(0.05)
    pos = mp.player.get_position()
    exp = expected_line(pos + 0.15)
    if p._cur != exp and pos < 29.0:
        bad.append((round(pos, 1), p._cur, exp))
    if p._cur != last_cur:
        print(f"  t={pos:5.2f}  cur={p._cur:2d} (ожид ~{exp})")
        last_cur = p._cur
ok4 = not bad
if bad: print("  ОШИБКИ СИНХРОНИЗАЦИИ:", bad)

mp._hide_lyrics_panel(); pump(0.2)
mp.player.stop()
root.destroy()

print("\nИТОГ:", "1-игра:", ok1, "| 2-seek<:", ok2, "| 3-seek>:", ok3, "| 4-дальше:", ok4)
fails = [x for x, ok in zip(("игра", "seek<", "seek>", "дальше"), (ok1, ok2, ok3, ok4)) if not ok]
print("===== LONG RUN:", "FAIL " + str(fails) if fails else "ALL OK", "=====")
sys.exit(1 if fails else 0)
