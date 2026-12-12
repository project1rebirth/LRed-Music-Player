#!/usr/bin/env python3
"""PATCH тела релиза v1.3.34: описание сборки + зеркала для медленной скачки."""
import json
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"

BODY = """**LRed v1.3.34** — портативная версия для Windows 10 1607+ (64-bit). Распакуйте архив в любую папку и запустите `LRed.exe`: Python и ffmpeg не нужны, `config.json` / `player.log` / `cache/` создаются рядом с exe. Обновление с прошлых версий — просто заменить содержимое папки (настройки и плейлисты хранятся рядом с exe).

## Что нового
- **Скачка треков параллельно** — CDN душат каждое соединение по отдельности: YouTube качается 4 фрагментами параллельно (ranged-чанки по 10 MB через `http_chunk_size`), HLS-плейлисты (SoundCloud и любые m3u8) собираются окном из 8 соединений со строгим порядком записи. Трек, который полз часами, качается кратно быстрее.
- **Профиль артиста без минут ожидания** — фолбэк-поиск профиля (когда источник трека заблокирован) спрашивает 4 источника одновременно, а не по очереди; точные совпадения имени артиста впереди однофамильцев.
- **Рекомендации без «косых» задержек** — семена, глобальные тренды и андиграунд запрашиваются одновременно (пул из 6 соединений), порядок блоков сохранён.
- Из v1.3.33 — пульт в видах Spotify/Nuclear: центрирование по вертикали, транспорт по центру player-бара, компактный ряд «кнопки + EQ + громкость».

## Скачать

- **Прямая ссылка**: [LRed_v1.3.34_win64_portable.zip](https://github.com/project1rebirth/LRed-Music-Player/releases/download/v1.3.34/LRed_v1.3.34_win64_portable.zip)

### GitHub качается часами? Зеркала
Часть провайдеров душит маршрут до CDN GitHub. Зеркало качает тот же файл быстрее — добавь префикс к прямой ссылке:

| Зеркало | Ссылка на этот релиз |
|---|---|
| gh-proxy (самое быстрое) | https://gh-proxy.com/https://github.com/project1rebirth/LRed-Music-Player/releases/download/v1.3.34/LRed_v1.3.34_win64_portable.zip |
| ghfast | https://ghfast.top/https://github.com/project1rebirth/LRed-Music-Player/releases/download/v1.3.34/LRed_v1.3.34_win64_portable.zip |
| ghproxy.net | https://ghproxy.net/https://github.com/project1rebirth/LRed-Music-Player/releases/download/v1.3.34/LRed_v1.3.34_win64_portable.zip |

Зеркала — сторонние сервисы, файл не меняется. Если зеркало молчит — пробуй другое или прямую ссылку. `.7z` меньше zip на ~20% (solid-LZMA), распакует 7-Zip, WinRAR или Проводник Windows 11.

---
*English:* portable Windows build, unzip and run `LRed.exe`. If GitHub is slow, prepend `https://gh-proxy.com/` (or `https://ghfast.top/`) to the direct asset link above — it proxies the same file faster."""

data = json.dumps({"body": BODY}).encode()
req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/latest",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"},
)
with urllib.request.urlopen(req) as r:
    rel_id = json.load(r)["id"]

req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/{rel_id}",
    data=data, method="PATCH",
    headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
             "Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as r:
    d = json.load(r)
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars | assets:", len(d["assets"]))
