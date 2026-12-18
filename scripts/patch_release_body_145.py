#!/usr/bin/env python3
"""PATCH тела релиза v1.4.5: опция «Авто-источник» — трек качается
с другого источника, если у первоначального нет; темы по unslop-бару.
Размеры ассетов берутся из API (не хардкод). PATCH работает только по id
релиза: alias /releases/latest не принимает PATCH — сначала
GET /releases/latest -> id -> PATCH /releases/{id}.
Токен: GH_TOKEN из окружения или /tmp/.ghcred.sh.
"""
import json
import os
import urllib.request


def _token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return open("/tmp/.ghtoken").read().strip()
    except OSError:
        pass
    env = open("/tmp/.ghcred.sh").read().strip()
    return env.split("=", 1)[1].strip()


TOKEN = _token()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.5"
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
    # по тегу, а не /releases/latest: Latest может быть позже опубликованный
    # релиз (v1.4.3 опубликовалась после v1.4.4) — PATCH по id релиза
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/releases/tags/v{V}",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


rel = fetch_release()
rel_id, tag = rel["id"], rel["tag_name"]
assert tag == f"v{V}", f"Latest = {tag}, ожидался v{V} — сборка ещё не опубликована?"
sizes = {a["name"]: a["size"] for a in rel["assets"]}


def mb(name):
    b = sizes.get(f"LRed_v{V}_{name}")
    return f"{b / 1024 / 1024:.1f} MB" if b else "?"


rows = "\n".join(
    f"| {label} | [LRed_v{V}_{name}]({BASE}/LRed_v{V}_{name}) | {mb(name)} |"
    for name, label in ASSETS)

BODY = f"""**LRed v{V}** — портативные сборки для Windows, Linux и macOS. Распаковал — запустил: Python и ffmpeg не нужны.

**v{V}: новая опция «Авто-источник» — если трек не качается со своего источника (18+, гео-блок, сбой), плеер ищет ту же песню на другом и качает оттуда.** Плюс темы доведены до контраст-бара unslop. 34 стенда CI + 5 пойманных мутантов + живой e2e на реальной сети.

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
- **v{V} — опция «Авто-источник» (⚙, вкл. по умолчанию)**: трек не скачался со своего источника — плеер ищет ТУ ЖЕ песню на другом и качает оттуда. Цепочка SoundCloud → Audius → HearThis → YouTube; tried-набор исключает уже опробованные источники (без кругов и дублей); статус честно пишет «⟳ YOUTUBE не отдал трек — тот же трек с SOUNDCLOUD». Работает независимо от fallback — выключается своей галочкой.
- **v{V} — сличение «та же песня» без чужих**: название по словам (лишние слова = другая песня), артист без строгости к «- Topic» и двойным артистам, хвосты «(Official Video)»/«feat.» вычищаются, длительность в допуске ±15 с/±12% — кандидат вне допуска отбраковывается вовсе. Экспорт «Сохранить на диск» тоже умеет авто-источник.
- **v{V} — темы по контраст-бару unslop**: текст на акцентных кнопках теперь ≥ 4.5:1 (в 6 темах было 3.21–3.59 — белое на оранжевом/неон-розовом/карамели заменено тёмным текстом на яркой заливке, фирменный цвет не тронут); muted-текст ≥ 4.5:1 на каждой поверхности закреплён валидатором (14 пар). Векторные иконки на акцентных кнопках перекрашиваются автоматически.
- **v1.4.4 — новые API для текста с авто-фоллбэком LRCLIB → NetEase → Lyrics.ovh**: у первоначального источника текста нет — плеер сам переключается на следующий; подпись источника в шапке панели («Синхронизировано • NetEase»); чужие тексты отсечены guard'ом длительности ±15 с.
- **v1.4.3 — кнопки по содержанию и крупнее, без CMD-окон, без предзагрузки, Python 3.8+, −26 % ОЗУ**: перерисованные нечитаемые иконки (тема/повтор/радио/подбор/флаги/рейка), транспорт 39px и Play 52px, CREATE_NO_WINDOW на всех ffmpeg-процессах, удалено ожидание фоновой предзагрузки (до 240 c), ленивые ffmpeg/тег-модули (~84 MB против ~113 MB при запуске).
- **v1.4.2 — нормальные иконки + окно «Звук»**: векторные PIL-иконки всех кнопок/вкладок/заголовков (тофу невозможен), одна кнопка открывает окно «Эквалайзер и скорость»: EQ (пресеты + НЧ/частота/ширина/СЧ/ВЧ) и Nightcore / Slowed+Reverb (0.75x–1.5x, −6..+6 полутонов, эхо). Параметры живут при закрытом окне.
- **v1.4.1 — поиск без дублей**: вбиваешь артиста — каждая песня ровно один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).
- **v1.4.0 — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb), 📡 Радио по треку, ⏭ Предзагрузка (удалена в v1.4.3), 🔖 Кликабельные главы на прогресс-баре, 💾 Сохранить на диск (MP3 с обложкой / OGG с тегами).
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках; Ctrl+T/F/L работают в русской раскладке.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: new "Auto source" option — if a track fails to download from its own source (age-restricted, geo-blocked, broken), the player finds the same song on another source and fetches it there (SoundCloud → Audius → HearThis → YouTube, no loops, honest status line). Also: themes raised to the unslop contrast bar (dark text on bright accent fills, ≥ 4.5:1). Verified by 34 CI stands, a 5-mutant protocol and a live end-to-end run. Previous: new lyrics APIs with automatic fallback LRCLIB → NetEase → Lyrics.ovh; bigger buttons matching their function; no CMD popups; Python 3.8+; ~26 % less RAM. **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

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
