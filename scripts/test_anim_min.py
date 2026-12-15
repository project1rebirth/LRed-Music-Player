"""Минимальный тест: LyricsPanel._animate_scroll в чистом Tk — сходится ли."""
import os, sys, time
PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"

import tkinter as tk
from lyrics import LyricsPanel

root = tk.Tk()
root.geometry("500x400")
p = LyricsPanel(root, t_func=lambda k: k, ui_family="DejaVu Sans", canvas_height=200)
p.pack(fill=tk.X)
N = 40
p.set_result({"kind": "synced",
              "lines": [(i * 4.0, f"Строка {i} текст для прокрутки канваса") for i in range(N)],
              "plain": None, "source": "lrclib", "instrumental": False})

def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        root.update(); time.sleep(0.02)

pump(0.3)
print("mapped:", p.canvas.winfo_ismapped(), "h:", p.canvas.winfo_height())
p.update_position(100.0)   # строка 25
pump(0.1)
print("cur:", p._cur, "yview сразу после update_position:", round(p.canvas.yview()[0], 3))
for i in range(8):
    pump(0.25)
    print(f"+{(i+1)*0.25:.2f}s yview={round(p.canvas.yview()[0], 3)} anim_id={p._anim_id} "
          f"follow={p._follow}")
sr = float(p.canvas.tk.splitlist(p.canvas.cget("scrollregion"))[3])
target = None
for (_, cid, role) in p._chunks:
    tags = p.canvas.gettags(cid)
    if role == "dim" and tags and tags[0] == "line" and tags[1] == "25":
        b = p.canvas.bbox(cid); target = (b[1]+b[3])/2.0
print("ИДЕАЛ frac:", round((target - 200*0.4)/sr, 3))
root.destroy()
