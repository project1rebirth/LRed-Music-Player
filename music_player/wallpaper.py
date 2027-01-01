"""Фоновая картинка (обои) для «Своей темы» — PIL-конвейер без Tk-зависимостей.

Что делает:
  normalize_import() — приводит выбранную пользователем картинку к безопасному
      виду (RGB, длинная сторона <= MAX_DIM) и копирует в каталог конфига;
  render()         — готовит PIL.Image размера окна: картинка (заполнить с
      кропом / замостить / по центру) + затемнение к цвету фона темы;
  average_hex()    — средний цвет картинки: им подмешиваются «фоновые» роли
      палитры («просвечивание панелей»), текст остаётся читабельным.

PhotoImage создаёт вызывающий код (main.py) — модуль можно тестировать
без дисплея. Pillow уже в requirements (обложки), новых зависимостей нет.
"""
import os

from PIL import Image

MAX_DIM = 1600          # длинная сторона импортированной картинки (память low-end)
TINT_ROLES = ("bg", "bg_secondary", "bg_tertiary", "btn_bg", "btn_hover",
              "btn_active", "progress_bg", "zebra", "hover")
MODES = ("cover", "tile", "center")
MAX_TINT = 60           # потолок «просвечивания панелей», %
MAX_DIM_PCT = 80        # потолок «затемнения», %


def hex_rgb(v):
    v = str(v).lstrip("#")
    return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))


def rgb_hex(rgb):
    return "#%02x%02x%02x" % (int(rgb[0]) & 255, int(rgb[1]) & 255, int(rgb[2]) & 255)


def mix_hex(c1, c2, k):
    """Смешивает два hex-цвета: k=0 -> c1, k=1 -> c2."""
    k = max(0.0, min(1.0, float(k)))
    a, b = hex_rgb(c1), hex_rgb(c2)
    return rgb_hex(tuple(a[i] + (b[i] - a[i]) * k for i in range(3)))


def clamp_dim(v):
    try:
        return max(0, min(MAX_DIM_PCT, int(v)))
    except (TypeError, ValueError):
        return 0


def clamp_tint(v):
    try:
        return max(0, min(MAX_TINT, int(v)))
    except (TypeError, ValueError):
        return 0


def normalize_import(src_path, dest_dir, dest_name="wallpaper.png"):
    """Копирует выбранную картинку в каталог конфига: RGB, <= MAX_DIM, PNG.
    dest_name — имя итогового файла (v1.4.15: "_auto_cover.png" для обоев
    из обложки трека, чтобы не затирать пользовательский wallpaper.png).
    Возвращает путь или None (не открылась как картинка)."""
    try:
        img = Image.open(src_path)
        img.load()
        img = img.convert("RGB")
    except Exception:
        return None
    w, h = img.size
    if max(w, h) > MAX_DIM:
        k = MAX_DIM / float(max(w, h))
        img = img.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    try:
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, dest_name or "wallpaper.png")
        img.save(dest, "PNG")
    except Exception:
        return None
    return dest


def extract_cover(src_path, dest_dir):
    """v1.4.15 «Обложка-фон»: извлекает встроенную обложку из аудиофайла
    (mp3 ID3 APIC / flac pictures / m4a covr / ogg metadata_block_picture)
    и прогоняет через normalize_import (RGB, <= MAX_DIM, PNG).
    Возвращает путь к PNG или None (обложки нет / файл не открылся).
    mutagen уже в requirements — новых зависимостей нет."""
    data = None
    try:
        from mutagen import File as _MutagenFile
        m = None
        try:
            m = _MutagenFile(src_path)
        except Exception:
            # HeaderNotFoundError и т.п. — файл без аудиопотока (например,
            # mp3 из одного ID3-тега): теги всё ещё можно прочитать напрямую
            m = None
        tags = getattr(m, "tags", None)
        pics = getattr(m, "pictures", None) or []   # FLAC: нативные Picture
        if not pics and tags is None:
            try:
                from mutagen.id3 import ID3 as _ID3
                tags = _ID3(src_path)
            except Exception:
                return None
        if pics:
            data = pics[0].data
        elif tags is not None:
            try:
                apics = tags.getall("APIC") if hasattr(tags, "getall") else []
            except Exception:
                apics = []
            if apics:                                # mp3: ID3 APIC
                data = apics[0].data
            else:
                try:
                    covr = tags.get("covr")          # m4a/mp4: MP4Cover
                except Exception:
                    covr = None
                if covr:
                    try:
                        data = bytes(covr[0])
                    except Exception:
                        data = None
                if not data:
                    try:
                        blk = tags.get("metadata_block_picture")  # ogg/opus
                    except Exception:
                        blk = None
                    if blk:
                        try:
                            import base64
                            from mutagen.flac import Picture as _Pic
                            data = _Pic(base64.b64decode(blk[0])).data
                        except Exception:
                            data = None
    except Exception:
        return None
    if not data:
        return None
    tmp = os.path.join(dest_dir, "_cover_raw.bin")
    try:
        os.makedirs(dest_dir, exist_ok=True)
        with open(tmp, "wb") as f:
            f.write(data)
        # v1.4.16: normalize_import под try — обложка, которую mutagen
        # прочитал, но PIL не открыл (кривые байты), раньше поднимала
        # исключение в воркер обоев; теперь тихий None, обои не трогаются.
        dest = normalize_import(tmp, dest_dir, "_auto_cover.png")
        return dest
    except Exception:
        return None
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def _cover(img, w, h):
    """Заполняет w×h с сохранением пропорций (лишнее кропится по центру)."""
    iw, ih = img.size
    k = max(w / float(iw), h / float(ih))
    nw, nh = max(w, int(iw * k + 0.5)), max(h, int(ih * k + 0.5))
    img = img.resize((nw, nh), Image.LANCZOS)
    x = (nw - w) // 2
    y = (nh - h) // 2
    return img.crop((x, y, x + w, y + h))


def _tile(img, w, h):
    iw, ih = img.size
    out = Image.new("RGB", (w, h))
    for y in range(0, h, ih):
        for x in range(0, w, iw):
            out.paste(img, (x, y))
    return out


def _center(img, w, h):
    out = Image.new("RGB", (w, h))
    x = (w - img.size[0]) // 2
    y = (h - img.size[1]) // 2
    out.paste(img, (max(0, x), max(0, y)))
    return out


def render(path, w, h, dim_pct, base_hex, mode="cover"):
    """Картинка размера w×h, затемнённая к base_hex на dim_pct %.
    dim=100 -> сплошной base_hex; dim=0 -> чистая картинка.
    Возвращает PIL.Image или None (файл не открылся)."""
    try:
        img = Image.open(path)
        img.load()
        img = img.convert("RGB")
    except Exception:
        return None
    w = max(1, int(w))
    h = max(1, int(h))
    if mode == "tile":
        img = _tile(img, w, h)
    elif mode == "center":
        img = _center(img, w, h)
    else:
        img = _cover(img, w, h)
    base = Image.new("RGB", (w, h), hex_rgb(base_hex))
    k = clamp_dim(dim_pct) / 100.0
    return Image.blend(base, img, 1.0 - k)


def average_hex(path):
    """Средний цвет картинки (resize до 8×8). None -> '#808080'."""
    try:
        img = Image.open(path).convert("RGB").resize((8, 8), Image.BILINEAR)
        px = list(img.getdata())
        n = len(px) or 1
        return rgb_hex(tuple(sum(p[i] for p in px) / n for i in range(3)))
    except Exception:
        return "#808080"
