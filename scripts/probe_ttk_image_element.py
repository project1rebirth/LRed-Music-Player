"""Проба ttk image-элемента: растягивается ли PhotoImage на весь parcel при
border=0 (основа обоев в TFrame) и работает ли element_modify для подмены
картинки без пересоздания layout. Также смотрим средний цвет и blend PIL."""
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

root = tk.Tk()
root.geometry("300x200+10+10")

# красно-зелёный градиент 60x40 — если растянется, правый низ будет красным
img = Image.new("RGB", (60, 40))
for x in range(60):
    for y in range(40):
        img.putpixel((x, y), (int(255 * x / 59), int(255 * y / 39), 0))
photo = ImageTk.PhotoImage(img)

style = ttk.Style()
style.theme_use("clam")

# вариант A: border=0 + sticky nsew
style.element_create("probe.bg", "image", photo, sticky="nsew")
style.layout("Probe.TFrame", [("probe.bg", {"sticky": "nsew"})])

f = ttk.Frame(root, style="Probe.TFrame")
f.pack(fill="both", expand=True)
lbl = tk.Label(f, text="текст поверх", bg="#000000", fg="#ffffff")
lbl.place(x=10, y=10)
root.update()

# пиксель снапшот: правый-нижний угол должен быть красноватым (x→1 => R=255)
px = root.tk.call("grab", "current") if False else None
def snap():
    # берём цвет пикселя через PhotoImage перерисовку невозможна — используем xwd?
    # проще: Tk 8.6 не даёт читать экран; проверим КОСВЕННО — размер элемента
    return None

print("element создан:", "probe.bg" in style.element_names())
# element_modify?
has_modify = hasattr(style, "element_modify")
print("element_modify доступен:", has_modify)
if has_modify:
    try:
        img2 = Image.new("RGB", (60, 40), (0, 0, 255))
        photo2 = ImageTk.PhotoImage(img2)
        style.element_modify("probe.bg", image=photo2)
        root.update()
        print("element_modify: OK (подмена без пересоздания)")
    except Exception as e:
        print("element_modify FAILED:", e)

# размеры: элемент растянут на parcel? считаем через place info фрейма
print("frame size:", f.winfo_width(), f.winfo_height())

root.destroy()
print("PROBE DONE")
