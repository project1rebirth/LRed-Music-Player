#!/usr/bin/env python3
"""PATCH тела релиза v1.4.2: фикс дублей поиска + все платформы + зеркала.
Размеры ассетов берутся из API (не хардкод — после сборки билд-джобы уже
приложили файлы). PATCH работает только по id релиза: alias /releases/latest
не принимает PATCH — сначала GET /releases/latest -> id -> PATCH /releases/{id}.
"""
import json
import urllib.request

TOKEN = __import__("os").environ.get("GH_TOKEN") or open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.2"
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

**v{V}: нормальные иконки + отдельное окно «Эквалайзер и скорость»** — векторные иконки вместо юникод-глифов (тофу-«□» невозможен на любой системе) и один пункт «Звук» в пульте: эквалайзер и Nightcore/Slowed+Reverb в одном окне. 32 проверки + мутационная проверка на v1.4.1.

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
- **v{V} — нормальные иконки (векторный набор)**: все кнопки интерфейса, вкладки и заголовки таблиц рисуются PIL'ом на 24-сетке с 4x-суперсэмплингом — единый стиль и толщина, чёткость на любом DPI, перекраска под тему на лету. Иконка не зависит от шрифтов системы: «квадратик-тофу» из v1.4.1 физически невозможен.
- **v{V} — окно «Эквалайзер и скорость»**: одна кнопка с иконкой ползунков в пульте открывает отдельное окно — EQ (пресеты Выкл/Басы/Вокал/Рок/Электро/V-форма/Свои + НЧ/частота/ширина/СЧ/ВЧ в нормальном размере) и скорость/тон (0.75x–1.5x, −6..+6 полутонов, эхо slowed+reverb, пресеты Найткор/Slowed+Reverb/Сбросить). Параметры живут при закрытом окне; кнопка подсвечена, пока звук изменён; inline-ползунки из пульта убраны — транспорт стал чистым.
- **v1.4.1 — поиск без дублей**: вбиваешь артиста (emoslut666) — каждая песня ровно один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).
- **v{V} — фикс дублей в поиске**: гонка «Enter vs дебаунс печати» (набор текста ставит отложенный поиск через 600 мс, Enter не глушил таймер — стартовал второй поиск того же запроса, и оба потока по очереди вставляли выдачу в список) + дубли самого источника (SoundCloud/YouTube отдают один трек дважды). Фикс тремя слоями: do_search гасит висящий дебаунс; поколение поиска _search_seq — устаревший поток выбрасывает свой ответ; дедуп по (source, id) в отрисовке с сохранением нумерации и привязки двойного клика. Новый честный стенд test_search_dupes.py (12 проверок): мутационно красный на старом коде ровно на сценарии юзера (16 строк вместо 8), после фикса ALL GREEN.
- **v1.4.0 — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb — ползунки скорости 0.75x–1.5x и тона −6..+6 полутонов, эхо; живая подмена файла без потери позиции; текст песни и прогресс в исходном таймлайне), 📡 Радио по треку (ПКМ в любом списке → очередь из похожих: SC/Audius related + YouTube-микс RD, добор поиском по артисту), ⏭ Предзагрузка следующего трека за 18 с до конца (атомарная, отменяется при выборе другого — пауз между треками нет), 🔖 Кликабельные главы на прогресс-баре (yt-dlp chapters попутно со скачиванием + парсинг таймкодов описания; клик — переход на главу), 💾 Сохранить на диск (MP3 с обложкой ID3v2.3 / OGG с Vorbis-тегами; совпадающий формат копируется без перекодирования).
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках (pynput-бэкенды не попадали в exe — динамический импорт не виден PyInstaller); Ctrl+T/F/L работают в русской раскладке (keysym Cyrillic_*); ⏹ починен на Linux; статус хоткеев виден в player.log.
- **v1.3.36 — Linux и macOS**: пять сборок из одного тега; Linux-бинарь против glibc 2.35; .app-бандлы для Apple Silicon и Intel; настройки на маке в `~/Library/Application Support/LRed`; починены обложки в замороженных сборках.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1 вместо раздувшегося v9, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений; профиль артиста и рекомендации — все источники одновременно.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: proper icons + separate EQ & Speed window** — all buttons, tabs and table headers use vector PIL icons (one style, recolored per theme, no more tofu boxes); one toolbar button opens a dedicated window with the equalizer and Nightcore/Slowed+Reverb controls (settings live even when the window is closed). Verified by a 32-check honest stand plus a mutation check against v1.4.1. **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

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
