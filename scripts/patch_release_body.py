#!/usr/bin/env python3
"""PATCH тела релиза (последнего = v1.3.35): описание + зеркала вверху."""
import json
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.3.35"
ZIP = f"https://github.com/project1rebirth/LRed-Music-Player/releases/download/v{V}/LRed_v{V}_win64_portable.zip"
S7Z = f"https://github.com/project1rebirth/LRed-Music-Player/releases/download/v{V}/LRed_v{V}_win64_portable.7z"

BODY = f"""**LRed v{V}** — портативная версия для Windows 10 1607+ (64-bit). Распакуйте архив в любую папку и запустите `LRed.exe`: Python и ffmpeg не нужны, `config.json` / `player.log` / `cache/` создаются рядом с exe. Обновление с прошлых версий — просто заменить содержимое папки (настройки и плейлисты сохраняются).

## Если GitHub качается медленно — ЗЕРКАЛА (в разы быстрее)
Часть провайдеров душит маршрут до CDN GitHub. Зеркало отдаёт **тот же файл** без изменений — добавь префикс к любой ссылке ниже:

| Зеркало | Префикс |
|---|---|
| **gh-proxy (самое быстрое)** | `https://gh-proxy.com/` |
| ghfast | `https://ghfast.top/` |
| ghproxy.net | `https://ghproxy.net/` |

Пример (префикс + прямая ссылка):

```
https://gh-proxy.com/https://github.com/project1rebirth/LRed-Music-Player/releases/download/v{V}/LRed_v{V}_win64_portable.7z
```

Если зеркало молчит — пробуй другое или прямую ссылку. **`.7z` меньше zip на треть** (42.6 MB): распакует 7-Zip, WinRAR или Проводник Windows 11.

## Скачать (прямые ссылки)
- **LRed_v{V}_win64_portable.7z** — 42.6 MB: [{S7Z}]({S7Z})
- **LRed_v{V}_win64_portable.zip** — 59.9 MB: [{ZIP}]({ZIP})

## Что нового
- **v{V} — файл плеера качается быстрее**: сборка похудела с 75 до 42.6 MB (.7z) — пин ffmpeg 7.1 вместо раздувшегося v9 (−18 MB) и выброшен AVIF-декодер Pillow (−8 MB); архивы жмутся 7z на максимуме (zip −15 MB, .7z solid-LZMA); в README и теле релиза — зеркала для задушенных провайдеров.
- **v1.3.34 — скачка треков параллельно**: YouTube качается 4 фрагментами параллельно (+ ranged-чанки по 10 MB), HLS (SoundCloud/m3u8) — окном из 8 соединений. Трек, который полз часами, качается кратно быстрее.
- **v1.3.34 — профиль артиста и рекомендации без минут ожидания**: все источники спрашиваются одновременно; точные совпадения имени артиста впереди однофамильцев.
- **v1.3.33 — пульт в видах Spotify/Nuclear**: центрирование по вертикали, транспорт по центру player-бара, компактный ряд «кнопки + EQ + громкость» влезает в баннер.

---
*English:* portable Windows build — unzip, run `LRed.exe`. **Slow GitHub download?** Prepend `https://gh-proxy.com/` (or `https://ghfast.top/`) to any asset link above — same file, much faster. The `.7z` is ~30% smaller."""

data = json.dumps({"body": BODY}).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/latest",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"},
)
with urllib.request.urlopen(req) as r:
    rel = json.load(r)
    rel_id, tag = rel["id"], rel["tag_name"]

req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/{rel_id}",
    data=data, method="PATCH",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    d = json.load(r)
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars | assets:", [a["name"] for a in d["assets"]])
assert tag == f"v{V}", tag
