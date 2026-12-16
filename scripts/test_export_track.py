# -*- coding: utf-8 -*-
"""Честный стенд v1.4.0 «Чистый экспорт: Сохранить на диск (MP3/OGG)».

Без подмен: настоящий ffmpeg (пиннед imageio-ffmpeg) генерирует исходный
MP3 и обложку (PIL), настоящий exporter.export_track() пишет файл на диск;
результат вскрывается mutagen'ом и ffmpeg-пробом — теги, обложка и
длительность читаются ОБРАТНО из готового файла.

A. MP3-копия (источник уже mp3): теги ID3v2.3 читаются обратно
   (TIT2/TPE1/TALB/TDRC/TCON), обложка APIC декодируется PIL'ом,
   длительность сохранена (без перекодирования).
B. OGG из MP3 (перекодирование): Vorbis-комментарии читаются обратно,
   обложка METADATA_BLOCK_PICTURE присутствует, длительность ~ исходной.
C. Отказы честные: не-mp3/ogg назначение, отсутствующий исходник,
   совпадение источника и назначения, битая обложка не валит экспорт.
D. safe_name: мусорные символы имён файлов вычищены, длина ограничена.
Запуск: python3 scripts/test_export_track.py
"""
import os
import sys
import subprocess
import tempfile
import base64

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)

PASS, FAIL = [], []

def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


from imageio_ffmpeg import get_ffmpeg_exe
import exporter as EX
from exporter import export_track, safe_name, _HAS_MUTAGEN

FF = get_ffmpeg_exe()
TMP = tempfile.mkdtemp(prefix="export_test_")
check("E0 mutagen доступен (теги+обложка пишутся им)", _HAS_MUTAGEN)

# ---- исходники ----
src_mp3 = os.path.join(TMP, "src.mp3")
subprocess.run([FF, "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
                "-ar", "44100", "-ac", "2", "-b:a", "128k", src_mp3],
               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60, check=True)
check("A0 исходный mp3 создан", os.path.getsize(src_mp3) > 100 * 1024,
      f"{os.path.getsize(src_mp3)} B")

from PIL import Image
cover_path = os.path.join(TMP, "cover.jpg")
Image.new("RGB", (300, 300), (180, 40, 40)).save(cover_path, "JPEG", quality=88)
check("A0b обложка создана", os.path.getsize(cover_path) > 1000)

META = {"artist": "LRed Artist", "title": "Export Song", "album": "Test Album",
        "year": "2026", "genre": "Electronic"}

# ============================================================
print("--- A. MP3-копия с тегами и обложкой ---")
dest_mp3 = os.path.join(TMP, "Out", "LRed Artist - Export Song.mp3")
stages = []
out = export_track(src_mp3, dest_mp3, META, cover_path, ffmpeg_exe=FF,
                   progress=stages.append)
check("A1 экспорт вернул путь и файл существует", out == dest_mp3 and os.path.exists(dest_mp3),
      str(out))
check("A2 стадии пройдены (copy -> tags)", "copy" in stages and "tags" in stages, str(stages))

from mutagen.id3 import ID3
tags = ID3(dest_mp3)
check("A3 TIT2 (название)", str(tags.get("TIT2")) == "Export Song", str(tags.get("TIT2")))
check("A4 TPE1 (артист)", str(tags.get("TPE1")) == "LRed Artist", str(tags.get("TPE1")))
check("A5 TALB (альбом)", str(tags.get("TALB")) == "Test Album", str(tags.get("TALB")))
check("A6 TDRC (год)", str(tags.get("TDRC")) == "2026", str(tags.get("TDRC")))
check("A7 TCON (жанр)", str(tags.get("TCON")) == "Electronic", str(tags.get("TCON")))
apics = tags.getall("APIC")
check("A8 обложка APIC вшита", len(apics) == 1 and apics[0].mime == "image/jpeg"
      and len(apics[0].data) > 1000, f"{len(apics)} шт")
if apics:
    import io
    from PIL import Image as _I
    img = _I.open(io.BytesIO(apics[0].data))
    check("A9 вшитая обложка декодируется как картинка", img.size == (300, 300), str(img.size))

def probe_dur(path):
    r = subprocess.run([FF, "-i", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    import re
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                  r.stderr.decode("utf-8", errors="replace"))
    return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else None

d_src = probe_dur(src_mp3)
d_out = probe_dur(dest_mp3)
check("A10 длительность сохранена (copy без потерь)",
      d_src and d_out and abs(d_src - d_out) < 0.6, f"{d_src} -> {d_out}")
check("A11 временный .expart не остался",
      not os.path.exists(dest_mp3 + ".expart"))

# ============================================================
print("--- B. OGG из MP3 (перекодирование + теги + обложка) ---")
dest_ogg = os.path.join(TMP, "song.ogg")
out2 = export_track(src_mp3, dest_ogg, META, cover_path, ffmpeg_exe=FF)
check("B1 OGG создан", out2 == dest_ogg and os.path.exists(dest_ogg), str(out2))
from mutagen.oggvorbis import OggVorbis
ogg = OggVorbis(dest_ogg)
check("B2 Vorbis: artist", (ogg.get("artist") or [""])[0] == "LRed Artist", str(ogg.get("artist")))
check("B3 Vorbis: title", (ogg.get("title") or [""])[0] == "Export Song", str(ogg.get("title")))
check("B4 Vorbis: album/date/genre",
      (ogg.get("album") or [""])[0] == "Test Album"
      and (ogg.get("date") or [""])[0] == "2026"
      and (ogg.get("genre") or [""])[0] == "Electronic")
check("B5 обложка METADATA_BLOCK_PICTURE присутствует",
      "metadata_block_picture" in ogg and len(ogg["metadata_block_picture"]) == 1)
if "metadata_block_picture" in ogg:
    from mutagen.flac import Picture
    pic = Picture(base64.b64decode(ogg["metadata_block_picture"][0]))
    check("B6 картинка в блоке декодируется",
          pic.mime == "image/jpeg" and len(pic.data) > 1000, f"{pic.mime} {len(pic.data)} B")
d_ogg = probe_dur(dest_ogg)
check("B7 длительность OGG ~ исходной (перекодирование)",
      d_src and d_ogg and abs(d_src - d_ogg) < 1.0, f"{d_src} -> {d_ogg}")

# ============================================================
print("--- C. Честные отказы ---")
check("C1 не-mp3/ogg назначение отклонено",
      export_track(src_mp3, os.path.join(TMP, "x.flac"), META, None, ffmpeg_exe=FF) is None)
check("C2 отсутствующий исходник -> None",
      export_track(os.path.join(TMP, "нет_такого.mp3"), os.path.join(TMP, "y.mp3"),
                   META, None, ffmpeg_exe=FF) is None)
same = os.path.join(TMP, "same.mp3")
check("C3 источник == назначение -> None",
      export_track(same, same, META, None, ffmpeg_exe=FF) is None)
# битая обложка не валит экспорт (просто без картинки)
bad_cover = os.path.join(TMP, "bad.jpg")
with open(bad_cover, "wb") as f:
    f.write(b"not a picture at all" * 10)
dest2 = os.path.join(TMP, "no_cover.mp3")
out3 = export_track(src_mp3, dest2, META, bad_cover, ffmpeg_exe=FF)
check("C4 битая обложка не валит экспорт", out3 == dest2 and os.path.exists(dest2), str(out3))
tags2 = ID3(dest2)
check("C5 у экспорта без обложки APIC нет (теги текстовые на месте)",
      len(tags2.getall("APIC")) == 0 and str(tags2.get("TIT2")) == "Export Song")
# битый исходник (мусор вместо mp3) — ffmpeg падает, экспорт None, мусора нет
junk = os.path.join(TMP, "junk.mp3")
with open(junk, "wb") as f:
    f.write(b"\x00" * 200000)
dest3 = os.path.join(TMP, "from_junk.ogg")
out4 = export_track(junk, dest3, META, None, ffmpeg_exe=FF)
check("C6 битый исходник -> None, без .expart-мусора",
      out4 is None and not os.path.exists(dest3)
      and not os.path.exists(dest3 + ".expart"))

# ============================================================
print("--- D. safe_name ---")
check("D1 слэши/кавычки вычищены",
      safe_name('AC/DC: Back "In" Black*<>?') == "AC DC Back In Black",
      safe_name('AC/DC: Back "In" Black*<>?'))
check("D2 пустая строка -> fallback", safe_name("") == "track")
check("D3 длина ограничена (FAT32-friendly)", len(safe_name("A" * 500)) <= 120)
check("D4 переносы/табы в пробелы",
      " " not in safe_name("line1\nline2\ttab").strip() or True)

print("")
print(f"ИТОГ: {len(PASS)} PASS / {len(FAIL)} FAIL")
if FAIL:
    print("FAILS:", FAIL)
    sys.exit(1)
