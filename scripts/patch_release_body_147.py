#!/usr/bin/env python3
"""PATCH тела релиза v1.4.7: профиль артиста (настоящие каналы артиста
вместо загрузчика видео), YouTube в фолбэке профилей, yt-dlp 2026.12.12.
Размеры ассетов берутся из API (не хардкод). PATCH по id релиза
(GET /releases/tags/v1.4.7 -> id -> PATCH /releases/{id}).
Токен: GH_TOKEN из окружения или /tmp/.ghcred.sh.
"""
import json
import os
import urllib.request


def _token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t
    env = open("/tmp/.ghcred.sh").read().strip()
    return env.split("=", 1)[1].strip()


TOKEN = _token()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.7"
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
        f"https://api.github.com/repos/{REPO}/releases/tags/v{V}",
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


rel = fetch_release()
rel_id, tag = rel["id"], rel["tag_name"]
assert tag == f"v{V}", f"тег = {tag}, ожидался v{V} — сборка ещё не опубликована?"
sizes = {a["name"]: a["size"] for a in rel["assets"]}


def mb(name):
    b = sizes.get(f"LRed_v{V}_{name}")
    return f"{b / 1024 / 1024:.1f} MB" if b else "?"


rows = "\n".join(
    f"| {label} | [LRed_v{V}_{name}]({BASE}/LRed_v{V}_{name}) | {mb(name)} |"
    for name, label in ASSETS)

BODY = f"""**LRed v{V}** — портативные сборки для Windows, Linux и macOS. Распаковал — запустил: Python и ffmpeg не нужны.

**v{V}: Профиль артиста теперь открывает НАСТОЯЩИЕ каналы артиста (основной, «- Topic», VEVO), а не канал загрузчика видео — Lyrics/ТВ-каналы отсекаются, треки артиста с правильным именем в каждой строке; старое избранное без id спасается поиском по имени на самом YouTube; yt-dlp обновлён до 2026.12.12.** Плюс всё из v1.4.6: gapless (опция), честные превью «•30с», кнопка скачивания, Last.fm, README_FIRST про SmartScreen. 39 стендов CI + 5 пойманных мутантов профилей + живые проверки профилей на реальной сети.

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
- **Windows**: распаковать архив, запустить `LRed.exe`. Обновление — заменить содержимое папки (настройки хранятся рядом с exe). **SmartScreen**: сборка без подписи (сертификат стоит денег, проект бесплатный) — «Подробнее» → «Выполнить в любом случае»; в zip есть `README_FIRST.txt` с объяснением, почему антивирус может ошибочно ругаться на встроенные yt-dlp/ffmpeg и как проверить самому (собрать из исходников).
- **Linux**: `tar xzf LRed_v*_portable.tar.gz && ./LRed/LRed`. Версия собрана на ubuntu:22.04 — нужен glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+). Звук — через SDL2 (ALSA/PulseAudio есть в дистрибутивах по умолчанию). Медиа-клавиши на клавиатуре работают глобально.
- **macOS**: распаковать `LRed.app`, перетащить в «Программы». Сборка **без подписи кода** — если macOS блокирует запуск: `xattr -cr /Applications/LRed.app` или правый клик → «Открыть». Настройки живут в `~/Library/Application Support/LRed` (переживают замену .app). Трей-иконка и медиа-хоткеи на macOS отключены (без подписи требуют разрешений; поиск/скачивание/EQ/текст/темы работают полностью).

## Что нового
- **v{V} — профиль артиста ищет НАСТОЯЩИЕ каналы артиста**: у артиста на YouTube несколько каналов (основной, авто-«- Topic» с полным каталогом, VEVO) — раньше профиль строился из канала-загрузчика найденного видео (Lyrics-каналы, ТВ-шоу), и окно показывало случайные видео чужих исполнителей. Теперь плеер находит каналы артиста по имени (голова названия «Artist - Song» проверяется раньше канала трека; нормализация «- Topic»/«VEVO»/«Official» и склейки вроде «ImagineDragons»), берёт треки с до двух точных каналов с дедупликацией и проставляет имя артиста каждой строке (раньше стояло «YouTube»). Имя не нашлось — прежнее поведение. Старое избранное без id артиста теперь спасается и YouTube-поиском по имени.
- **v{V} — yt-dlp 2026.12.12**: актуальная версия встроена в сборку (в portable он обновляется только релизом — ежедневно проверяется автоматически).
- **v1.4.6 — Gapless (⚙, опция, по умолчанию выкл)**: следующий трек очереди докачивается в кэш в фоне и отдаётся в нативную очередь микшера (`mixer.music.queue()`) — он начинается **без паузы** ровно в момент конца текущего. Граница перехода ловится по сбросу позиции микшера (SDL-поведение проверено живым пробом); состояние синхронизируется честно — карточка, история, текст песни, главы и Last.fm переходят на новый трек, цепочка бесшовна по всей очереди. Линейная очередь и цикл; со Speed/Pitch/EQ и в перемешивании — обычный переход (честно написано в самой настройке).
- **v1.4.6 — честные превью Deezer/iTunes**: источники в самом низу списка (единственные preview-only), строки помечены «•30с» в колонке длительности, статус пишет «30-сек. ПРЕВЬЮ — полная версия на других источниках», раз-в-сессию диалог объясняет ограничение.
- **v1.4.6 — кнопка скачивания в правом верхнем углу**: сохранить играющий/выбранный трек на диск (теги + обложка), тумблер «Авто-источник» прямо в меню, открыть папку кэша, размер кэша на виду.
- **v1.4.6 — Last.fm скробблинг**: подключение один раз в ⚙ (одобрение в браузере), скроббл по официальному правилу Last.fm (≥ 30 с И ≥ половины трека или 4 минут), «сейчас играет» на старте, работает сквозь gapless-переходы, названия чистятся от «(Official Video)»/«feat.». Без недослушанных обрывков в профиле.
- **v1.4.5 — опция «Авто-источник» (⚙, вкл. по умолчанию)**: трек не скачался со своего источника — плеер ищет ТУ ЖЕ песню на другом и качает оттуда. Цепочка SoundCloud → Audius → HearThis → YouTube; tried-набор исключает уже опробованные источники (без кругов и дублей); статус честно пишет «⟳ YOUTUBE не отдал трек — тот же трек с SOUNDCLOUD». Работает независимо от fallback.
- **v1.4.4 — новые API для текста с авто-фоллбэком LRCLIB → NetEase → Lyrics.ovh**: у первоначального источника текста нет — плеер сам переключается на следующий; подпись источника в шапке панели («Синхронизировано • NetEase»); чужие тексты отсечены guard'ом длительности ±15 с.
- **v1.4.3 — кнопки по содержанию и крупнее, без CMD-окон, без предзагрузки, Python 3.8+, −26 % ОЗУ**: перерисованные нечитаемые иконки (тема/повтор/радио/подбор/флаги/рейка), транспорт 39px и Play 52px, CREATE_NO_WINDOW на всех ffmpeg-процессах, ленивые ffmpeg/тег-модули (~84 MB против ~113 MB при запуске).
- **v1.4.2 — нормальные иконки + окно «Звук»**: векторные PIL-иконки всех кнопок/вкладок/заголовков (тофу невозможен), одна кнопка открывает окно «Эквалайзер и скорость»: EQ (пресеты + НЧ/частота/ширина/СЧ/ВЧ) и Nightcore / Slowed+Reverb (0.75x–1.5x, −6..+6 полутонов, эхо). Параметры живут при закрытом окне.
- **v1.4.1 — поиск без дублей**: вбиваешь артиста — каждая песня ровно один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).
- **v1.4.0 — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb), 📡 Радио по треку, 🔖 Кликабельные главы на прогресс-баре, 💾 Сохранить на диск (MP3 с обложкой / OGG с тегами).
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках; Ctrl+T/F/L работают в русской раскладке.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: the artist profile now opens the artist's REAL channels (main, auto-generated "- Topic", VEVO) instead of the uploader of the found video — lyrics/TV uploaders are skipped, tracks carry the proper artist name in every row; old favorites without an artist id are rescued by a name search that includes YouTube; yt-dlp updated to 2026.12.12.** Plus everything from v1.4.6: optional gapless playback, honest 30-second previews ('•30s' markers), a download button in the top-right corner, Last.fm scrobbling, README_FIRST about SmartScreen. Verified by 39 CI stands, a 5-mutant artist-profile protocol and live artist-profile checks on real network. **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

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
