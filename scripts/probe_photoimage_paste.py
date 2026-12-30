"""Проба 3: ImageTk.PhotoImage.paste() — можно ли обновить картинку на месте
(в т.ч. ИЗМЕНИТЬ размер) без пересоздания Tcl-изображения."""
import tkinter as tk
from PIL import Image, ImageTk

root = tk.Tk()
p = ImageTk.PhotoImage(Image.new("RGB", (100, 100), (255, 0, 0)))
print("init:", p.width(), p.height())
p.paste(Image.new("RGB", (200, 150), (0, 255, 0)))
print("after paste 200x150:", p.width(), p.height())
p.paste(Image.new("RGB", (80, 60), (0, 0, 255)))
print("after paste 80x60:", p.width(), p.height())
root.destroy()
print("PROBE3 DONE")
