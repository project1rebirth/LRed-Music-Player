#!/usr/bin/env python3
"""PATCH тела релиза v1.4.0: пять больших фич + все платформы + зеркала.
Размеры ассетов берутся из API (не хардкод — после сборки билд-джобы уже
приложили файлы). PATCH работает только по id релиза: alias /releases/latest
не принимает PATCH — сначала GET /releases/latest -> id -> PATCH /releases/{id}.
"""
import json
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.0"
BASE = f"https://github.com/{REPO}/releases/download/v{V}"

ASSETS = [
    ("win64_portable.7z", "**Windows 10/11 64-bit** (.7z — меньше)"),
    ("win64_portable.zip", "Windows 10/11 64-bit (zip)"),
    ("linux64_portable.tar.gz",
     "**Linux x86_64** (glibc 2.35+: Ubuntu 22.04+/Debian 12+/Fedora 36+)"),
    ("linux_arm64_portable.tar.gz",
     "**Linux ARM64** (Raspberry Pi 5 и другие SBC)"),
    ("mac_arm64.zip", "**macOS Apple Silicon (M1–M4)**"),
    ("mac_x86_64.zip", "**macOS Intel**"),
]


def fetch_release():
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases/latest",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


rel = fetch_release()
rel_id, tag = rel["id"], rel["tag_name"]
assert tag == f"v{V}", tag
sizes = {a["name"]: a["size"] for a in rel["assets"]}


def mb(name):
    b = sizes.get(f"LRed_v{V}_{name}")
    return f"{b / 1024 / 1024:.1f} MB" if b else "?"


rows = "\n".join(
    f"| {label} | [LRed_v{V}_{name}]({BASE}/LRed_v{V}_{name}) | {mb(name)} |"
    for name, label in ASSETS)

BODY = f"""**LRed v{V}** — портативные сборки для Windows, Linux и macOS. Распаковал — запустил: Python и ffmpeg не нужны.

**v{V}: пять больших фич** — 🎚 Скорость/Тон (Nightcore / Slowed+Reverb: ползунки 0.75x–1.5x и −6..+6 полутонов через встроенный ffmpeg), 📡 Радио по треку (ПКМ → очередь забивается похожими: SoundCloud/Audius related, YouTube-микс RD), ⏭ Умный предзагрузчик (за 18 с до конца трека следующий качается в фоне — пауз между треками нет), 🔖 Главы из таймкодов (кликабельные засечки на прогресс-баре у YouTube-миксов), 💾 Сохранить на диск (MP3/OGG с обложкой и тегами ID3/Vorbis).

## Если GitHub качается медленно — ЗЕРКАЛА
Часть провайдеров душит маршрут до CDN GitHub. Зеркало отдаёт **тот же файл** — добавь префикс к любой ссылке ниже:

| Зеркало | Префикс |
|---|---|
| **gh-proxy (самое быстрое)** | `https://gh-proxy.com/` |
| ghfast | `https://ghfast.top/` |
| ghproxy.net | `https://ghproxy.net/` |

Пример (префикс + прямая ссылка):

```
https://gh-proxy.com/{BASE}/LRed_v{V}_win64_portable.7z
```

## Скачать (прямые ссылки)

| Платформа | Файл | Размер |
|---|---|---|
{rows}

### Как запускать
- **Windows**: распаковать архив, запустить `LRed.exe`. Обновление — заменить содержимое папки (настройки хранятся рядом с exe).
- **Linux**: `tar xzf LRed_v*_portable.tar.gz && ./LRed/LRed`. Версия собрана на ubuntu:22.04 — нужен glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+). Звук — через SDL2 (ALSA/PulseAudio есть в дистрибутивах по умолчанию). Медиа-клавиши на клавиатуре работают глобально.
- **macOS**: распаковать `LRed.app`, перетащить в «Программы». Сборка **без подписи кода** — если macOS блокирует запуск: `xattr -cr /Applications/LRed.app` или правый клик → «Открыть». Настройки живут в `~/Library/Application Support/LRed` (переживают замену .app). Трей-иконка и медиа-хоткеи на macOS отключены (без подписи требуют разрешений; поиск/скачивание/EQ/текст/темы работают полностью).

## Что нового
- **v{V} — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb — ползунки скорости 0.75x–1.5x и тона −6..+6 полутонов, эхо; живая подмена файла без потери позиции; текст песни и прогресс в исходном таймлайне), 📡 Радио по треку (ПКМ в любом списке → очередь из похожих: SC/Audius related + YouTube-микс RD, добор поиском по артисту), ⏭ Предзагрузка следующего трека за 18 с до конца (атомарная, отменяется при выборе другого — пауз между треками нет), 🔖 Кликабельные главы на прогресс-баре (yt-dlp chapters попутно со скачиванием + парсинг таймкодов описания; клик — переход на главу), 💾 Сохранить на диск (MP3 с обложкой ID3v2.3 / OGG с Vorbis-тегами; совпадающий формат копируется без перекодирования). Новые честные стенды: speed/pitch 25, prefetch 24, export 31, radio/chapters 37, progress-markers 17 — batch1+batch2 ALL GREEN.
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках (pynput-бэкенды не попадали в exe — динамический импорт не виден PyInstaller); Ctrl+T/F/L работают в русской раскладке (keysym Cyrillic_*); ⏹ починен на Linux; статус хоткеев виден в player.log.
- **v1.3.36 — Linux и macOS**: пять сборок из одного тега; Linux-бинарь против glibc 2.35; .app-бандлы для Apple Silicon и Intel; настройки на маке в `~/Library/Application Support/LRed`; починены обложки в замороженных сборках.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1 вместо раздувшегося v9, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений; профиль артиста и рекомендации — все источники одновременно.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: five big features** — 🎚 Speed & Pitch (Nightcore / Slowed+Reverb: 0.75x–1.5x and −6..+6 semitones via the bundled ffmpeg, live swap without losing position), 📡 Radio by track (right-click → queue filled with related tracks: SoundCloud/Audius related, YouTube RD mix), ⏭ Smart pre-fetch (next queue track downloads in background 18 s before the current one ends — no gaps between tracks), 🔖 Clickable chapters on the progress bar (yt-dlp chapters + description timecode parsing), 💾 Save to disk (MP3 with ID3v2.3 cover/tags / OGG with Vorbis tags; matching format is copied bit-perfect). All verified by new honest test suites (speed/pitch 25, prefetch 24, export 31, radio/chapters 37, progress-markers 17 checks). **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

data = json.dumps({"body": BODY}).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/{rel_id}",
    data=data, method="PATCH",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    d = json.load(r)
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars")
print("assets:", [(a["name"], f"{a['size'] / 1048576:.1f}MB") for a in d["assets"]])
