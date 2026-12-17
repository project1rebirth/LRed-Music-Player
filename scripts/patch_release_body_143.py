#!/usr/bin/env python3
"""PATCH тела релиза v1.4.3: кнопки по содержанию и крупнее, без CMD,
без предзагрузки, Python 3.8+, меньше ОЗУ.
Размеры ассетов берутся из API (не хардкод). PATCH работает только по id
релиза: alias /releases/latest не принимает PATCH — сначала
GET /releases/latest -> id -> PATCH /releases/{id}.
"""
import json
import urllib.request

TOKEN = __import__("os").environ.get("GH_TOKEN") or open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.3"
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

**v{V}: кнопки по содержанию и крупнее, без CMD-окон, без предзагрузки, Python 3.8+, меньше ОЗУ.** 33 стенда CI + мутационные проверки на v1.4.2; парный замер ОЗУ: полный запуск ~84 MB против ~113 MB в v1.4.2 (−26 %).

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
- **v{V} — кнопки по содержанию**: перерисованы нечитаемые векторные иконки — «тема» теперь контраст-круг (старая «палитра-смайлик» на 19px читалась как часы), «повтор» — классическая петля со стрелками (старые дуги сливались в «шестёрку» и путались со stop/очисткой), «радио/источник» в заголовке таблицы — антенна с волнами в обе стороны (старые полудуги выглядели «?»), «подбор треков» — прицел (старые кольца сливались с «очистить» ⊗). Флаги RU/US и рейка Nuclear — тоже честные PIL-иконки: на системах без флаг/эмодзи-шрифтов кнопки языка и навигации были пустыми боксами.
- **v{V} — кнопки крупнее**: транспорт 31→39px, Play 44→52px, тулбары избранного/рекомендаций/плейлистов 33→38px, верхняя панель 29→37px, вкладки/заголовки таблиц крупнее, слайдер громкости 90→110px.
- **v{V} — предзагрузка удалена**: клик по треку больше никогда не ждёт фоновую скачку (в v1.4.0–1.4.2 старт мог подвисать до 240 c — «только мешает»). Экспорт «Сохранить на диск» работает как раньше.
- **v{V} — без CMD-окон**: на Windows при воспроизведении/конвертации/экспорте больше не выскакивают чёрные консоли ffmpeg (CREATE_NO_WINDOW на всех дочерних процессах).
- **v{V} — Python 3.8+ вместо 3.9+**: плеер запускается на более старых системах; совместимость охраняется отдельной CI-джобой (синтаксис-парсер 3.8 + грейты API + vermin). На Python 3.8 pip сам ставит совместимый yt-dlp — YouTube-поиск работает, остальные источники от yt-dlp не зависят.
- **v{V} — меньше ОЗУ**: ffmpeg-модуль (~6.5 MB) и тег-модуль (~4 MB) подгружаются только при первом воспроизведении/экспорте, кэш иконок с лимитом; парный замер: полный запуск ~84 MB против ~113 MB (−26 %), утечек нет.
- **v1.4.2 — нормальные иконки + окно «Звук»**: векторные PIL-иконки всех кнопок/вкладок/заголовков (тофу невозможен), одна кнопка открывает окно «Эквалайзер и скорость»: EQ (пресеты + НЧ/частота/ширина/СЧ/ВЧ) и Nightcore / Slowed+Reverb (0.75x–1.5x, −6..+6 полутонов, эхо). Параметры живут при закрытом окне.
- **v1.4.1 — поиск без дублей**: вбиваешь артиста — каждая песня ровно один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).
- **v1.4.0 — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb), 📡 Радио по треку, ⏭ Предзагрузка (удалена в v1.4.3), 🔖 Кликабельные главы на прогресс-баре, 💾 Сохранить на диск (MP3 с обложкой / OGG с тегами).
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках; Ctrl+T/F/L работают в русской раскладке.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: buttons that match their function and are bigger, no CMD popups, no prefetch waiting, Python 3.8+, ~26 % less RAM** — mismatched icons redrawn (theme/contrast, repeat loop, broadcast waves, crosshair), vector flags and Nuclear rail, transport 39px / Play 52px, CREATE_NO_WINDOW on every ffmpeg subprocess, prefetch removed (a click never waits for background download), lazy ffmpeg/mutagen imports (paired RSS measurement: ~84 MB vs ~113 MB at startup). Verified by 33 CI stands plus mutation checks against v1.4.2. **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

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
