#!/usr/bin/env python3
"""PATCH тела релиза v1.3.36: все платформы + зеркала + Gatekeeper."""
import json
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.3.36"
BASE = f"https://github.com/project1rebirth/LRed-Music-Player/releases/download/v{V}"

BODY = f"""**LRed v{V}** — портативные сборки для Windows, Linux и macOS. Распаковал — запустил: Python и ffmpeg не нужны.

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
| **Windows 10/11 64-bit** | [LRed_v{V}_win64_portable.7z]({BASE}/LRed_v{V}_win64_portable.7z) | 42.6 MB |
| Windows 10/11 64-bit (zip) | [LRed_v{V}_win64_portable.zip]({BASE}/LRed_v{V}_win64_portable.zip) | 59.9 MB |
| **Linux x86_64** (glibc 2.35+: Ubuntu 22.04+/Debian 12+/Fedora 36+) | [LRed_v{V}_linux64_portable.tar.gz]({BASE}/LRed_v{V}_linux64_portable.tar.gz) | 58.5 MB |
| **Linux ARM64** (Raspberry Pi 5 и другие SBC) | [LRed_v{V}_linux_arm64_portable.tar.gz]({BASE}/LRed_v{V}_linux_arm64_portable.tar.gz) | 54.2 MB |
| **macOS Apple Silicon (M1–M4)** | [LRed_v{V}_mac_arm64.zip]({BASE}/LRed_v{V}_mac_arm64.zip) | 50.1 MB |
| **macOS Intel** | [LRed_v{V}_mac_x86_64.zip]({BASE}/LRed_v{V}_mac_x86_64.zip) | 55.8 MB |

### Как запускать
- **Windows**: распаковать архив, запустить `LRed.exe`. Обновление — заменить содержимое папки (настройки хранятся рядом с exe).
- **Linux**: `tar xzf LRed_v*_portable.tar.gz && ./LRed/LRed`. Версия собрана на ubuntu:22.04 — нужен glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+). Звук — через SDL2 (ALSA/PulseAudio есть в дистрибутивах по умолчанию).
- **macOS**: распаковать `LRed.app`, перетащить в «Программы». Сборка **без подписи кода** — если macOS блокирует запуск: `xattr -cr /Applications/LRed.app` или правый клик → «Открыть». Настройки живут в `~/Library/Application Support/LRed` (переживают замену .app). Трей-иконка и глобальные медиа-хоткеи на macOS отключены (без подписи они требуют разрешений; поиск/скачивание/EQ/текст/темы работают полностью).

## Что нового
- **v{V} — Linux и macOS**: пять сборок из одного тега; Linux-бинарь против glibc 2.35; .app-бандлы для Apple Silicon и Intel; настройки на маке в `~/Library/Application Support/LRed`; починены обложки в замороженных сборках (PIL._tkinter_finder не подбирался PyInstaller — заглушки вместо обложек в v1.3.28–35 и на Windows тоже).
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1 вместо раздувшегося v9, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений; профиль артиста и рекомендации — все источники одновременно.
- **v1.3.33 — пульт в видах Spotify/Nuclear** по центру, транспорт по центру player-бара.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

data = json.dumps({"body": BODY}).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/latest",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"},
)
with urllib.request.urlopen(req) as r:
    rel = json.load(r)
    rel_id, tag = rel["id"], rel["tag_name"]
assert tag == f"v{V}", tag

req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/{rel_id}",
    data=data, method="PATCH",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    d = json.load(r)
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars")
print("assets:", [a["name"] for a in d["assets"]])
