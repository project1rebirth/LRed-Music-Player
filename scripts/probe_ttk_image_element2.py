"""Проба 2: реально ли растягивается image-элемент (border=0, sticky nsew)
и как подменять картинку: raw Tcl 'element modify' или пересоздание имени.
Скриншот через ffmpeg x11grab читается PIL по углам."""
import subprocess
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

root = tk.Tk()
root.geometry("300x200+0+0")

img = Image.new("RGB", (60, 40))
for x in range(60):
    for y in range(40):
        img.putpixel((x, y), (int(255 * x / 59), int(255 * y / 39), 0))
photo = ImageTk.PhotoImage(img)

style = ttk.Style()
style.theme_use("clam")
style.element_create("probe.bg", "image", photo, sticky="nsew")
style.layout("Probe.TFrame", [("probe.bg", {"sticky": "nsew"})])
f = ttk.Frame(root, style="Probe.TFrame")
f.pack(fill="both", expand=True)
root.update()

subprocess.run(["ffmpeg", "-y", "-f", "x11grab", "-video_size", "300x200",
                "-i", ":99", "-frames:v", "1", "/tmp/probe_shot.png"],
               capture_output=True, timeout=30)
shot = Image.open("/tmp/probe_shot.png")
w, h = shot.size
tl = shot.getpixel((5, 5))       # левый-верх: тёмно-зелёный (R~0,G~30)
br = shot.getpixel((w - 5, h - 5))  # правый-низ: жёлто-красный (R~255,G~255->0.92k)
print("top-left:", tl, "| bottom-right:", br)
print("STRETCHED" if br[0] > 180 else "NOT-STRETCHED")

# подмена: raw Tcl 'ttk::style element modify'
try:
    img2 = Image.new("RGB", (60, 40), (0, 0, 255))
    photo2 = ImageTk.PhotoImage(img2)
    style.tk.call("ttk::style", "element", "modify", "probe.bg", "-image", photo2)
    root.update()
    subprocess.run(["ffmpeg", "-y", "-f", "x11grab", "-video_size", "300x200",
                    "-i", ":99", "-frames:v", "1", "/tmp/probe_shot2.png"],
                   capture_output=True, timeout=30)
    s2 = Image.open("/tmp/probe_shot2.png")
    print("RAW MODIFY:", "OK" if s2.getpixel((150, 100))[2] > 200 else "NO-EFFECT")
except Exception as e:
    print("RAW MODIFY FAILED:", type(e).__name__, e)

# element_delete для ротации имён
print("element_delete:", hasattr(style, "element_delete"))
root.destroy()
print("PROBE2 DONE")
