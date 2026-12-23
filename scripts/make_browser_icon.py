#!/usr/bin/env python3
"""Иконка LRed Browser: тёмный тайл бренд-цвета #14171c, белое окно
браузера с тулбаром (три точки: красная = бренд), красная «L» на странице.
Выход: assets/icon.ico (16..256) + assets/icon.png (512, для README/GTK).
Запуск: python3 scripts/make_browser_icon.py
"""
from PIL import Image, ImageDraw

S = 1024
TILE_BG = (20, 23, 29, 255)        # #14171c
TILE_BORDER = (48, 54, 66, 255)    # #303642
PAGE = (245, 246, 248, 255)        # #f5f6f8
TOOLBAR = (224, 228, 236, 255)     # #e0e4ec
DOT_RED = (224, 52, 47, 255)       # #e0342f
DOT_GRAY = (154, 160, 171, 255)    # #9aa0ab
L_RED = (224, 52, 47, 255)


def rounded(draw, box, radius, fill):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def build() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # тайл
    rounded(d, (16, 16, S - 16, S - 16), 224, TILE_BG)
    # тонкая рамка изнутри
    d.rounded_rectangle((22, 22, S - 22, S - 22), radius=218,
                        outline=TILE_BORDER, width=6)

    # окно браузера
    wx0, wy0, wx1, wy1 = 176, 272, 848, 856
    rounded(d, (wx0, wy0, wx1, wy1), 56, PAGE)
    # тулбар (верхняя полоса окна)
    rounded(d, (wx0, wy0, wx1, wy0 + 128), 56, TOOLBAR)
    d.rectangle((wx0, wy0 + 72, wx1, wy0 + 128), fill=TOOLBAR)
    # разделительная линия тулбара
    d.line((wx0, wy0 + 128, wx1, wy0 + 128), fill=(196, 201, 212, 255), width=6)

    # три точки: красная, серая, серая
    cy = wy0 + 64
    for i, color in enumerate((DOT_RED, DOT_GRAY, DOT_GRAY)):
        cx = wx0 + 76 + i * 64
        d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=color)

    # красная «L» на странице — две скруглённые плашки
    d.rounded_rectangle((388, 440, 508, 788), radius=28, fill=L_RED)
    d.rounded_rectangle((388, 668, 676, 788), radius=28, fill=L_RED)
    return img


def main() -> None:
    base = build()
    png = base.resize((512, 512), Image.LANCZOS)
    png.save("/home/z/my-project/lred-browser/assets/icon.png")

    ico_sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [base.resize((s, s), Image.LANCZOS) for s in ico_sizes]
    imgs[-1].save("/home/z/my-project/lred-browser/assets/icon.ico",
                  format="ICO", append_images=imgs[:-1],
                  sizes=[(s, s) for s in ico_sizes])
    print("icon.ico + icon.png OK")


if __name__ == "__main__":
    main()
