#!/usr/bin/env python3
"""PATCH тела релиза v1.4.8: YouTube Music как основной поиск (InnerTube),
JS-рантайм quickjs-ng + yt-dlp-ejs в каждой сборке (фикс бот-стены
«Sign in to confirm you're not a bot»), честный статус с cookies-подсказкой.
Размеры ассетов берутся из API (не хардкод). PATCH по id релиза
(GET /releases/tags/v1.4.8 -> id -> PATCH /releases/{id}).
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
V = "1.4.8"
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

**v{V}: скачивание с YouTube снова работает — в каждой сборке теперь JS-рантайм (quickjs-ng, ~2 MB) + yt-dlp-ejs, без которых современный yt-dlp заперт на одном урезанном клиенте и ловит стену «Sign in to confirm you're not a bot»; и источник переехал на YouTube Music — поиск даёт песни с обложками и настоящим каналом артиста в каждой строке.** Если YouTube всё же требует вход, статус говорит прямо: включи cookies в ⚙ → YouTube — или трек возьмётся с другого источника (авто-источник делает это сам).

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
- **v{V} — YouTube Music как ОСНОВНОЙ источник**: поиск идёт прямым InnerTube-запросом к music.youtube.com (клиент WEB_REMIX, чистый requests — без yt-dlp и без subprocess, на порядок быстрее): в выдаче песни и видео с обложками, а в каждой строке — НАСТОЯЩИЙ канал артиста (основной или авто-«- Topic»), который питает и профиль артиста. yt-dlp остался запасным поиском; ключ источника `youtube` не менялся — config, избранное и кэш совместимы. Честный нюанс: у «Song»-строк YT Music длительности в выдаче нет (вместо неё счётчик прослушиваний) — как у Bandcamp-elastic; у видео-строк длительность есть.
- **v{V} — JS-рантайм в каждой сборке = скачивание снова работает**: современный yt-dlp решает JS-челленджи YouTube внешним рантаймом; без него экстрактор живёт на одном урезанном клиенте (visionos), и YouTube отвечает «Sign in to confirm you're not a bot». В каждую portable-сборку встроены `qjs` (quickjs-ng v0.18.0, статически слинкован, ~2 MB) и пакет `yt-dlp-ejs` — челленджи решаются локально, набор клиентов полный. Если стена всё же стоит (некоторые сети требуют вход) — статус честно пишет про cookies в ⚙ → YouTube, а авто-источник берёт ту же песню с SoundCloud/Audius/HearThis. В ⚙ рядом с версией yt-dlp виден и найденный JS-рантайм.
- **v1.4.7 — профиль артиста ищет НАСТОЯЩИЕ каналы артиста**: основной, авто-«- Topic» с полным каталогом, VEVO — Lyrics/ТВ-загрузчики отсекаются, имя артиста честно в каждой строке; старое избранное без id спасается поиском по имени (включая YouTube). С v1.4.8 канал артиста приходит сразу из YouTube Music-выдачи.
- **v1.4.7 — yt-dlp 2026.12.12**: актуальная версия встроена (в portable обновляется только релизом — ежедневно проверяется автоматически).
- **v1.4.6 — Gapless (⚙, опция, по умолчанию выкл)**: следующий трек очереди докачивается в кэш в фоне и отдаётся в нативную очередь микшера (`mixer.music.queue()`) — он начинается **без паузы** ровно в момент конца текущего. Граница перехода ловится по сбросу позиции микшера (SDL-поведение проверено живым пробом); состояние синхронизируется честно — карточка, история, текст песни, главы и Last.fm переходят на новый трек, цепочка бесшовна по всей очереди. Линейная очередь и цикл; со Speed/Pitch/EQ и в перемешивании — обычный переход (честно написано в самой настройке).
- **v1.4.6 — честные превью Deezer/iTunes**: источники в самом низу списка (единственные preview-only), строки помечены «•30с» в колонке длительности, статус пишет «30-сек. ПРЕВЬЮ — полная версия на других источниках», раз-в-сессию диалог объясняет ограничение.
- **v1.4.6 — кнопка скачивания в правом верхнем углу**: сохранить играющий/выбранный трек на диск (теги + обложка), тумблер «Авто-источник» прямо в меню, открыть папку кэша, размер кэша на виду.
- **v1.4.6 — Last.fm скробблинг**: подключение один раз в ⚙ (одобрение в браузере), скроббл по официальному правилу Last.fm (≥ 30 с И ≥ половины трека или 4 минут), «сейчас играет» на старте, работает сквозь gapless-переходы, названия чистятся от «(Official Video)»/«feat.». Без недослушанных обрывков в профиле.
- **v1.4.5 — опция «Авто-источник» (⚙, вкл. по умолчанию)**: трек не скачался со своего источника — плеер ищет ТУ ЖЕ песню на другом и качает оттуда. Цепочка SoundCloud → Audius → HearThis → YouTube; tried-набор исключает уже опробованные источники (без кругов и дублей); статус честно пишет «⟳ … не отдал трек — тот же трек с SOUNDCLOUD». Работает независимо от fallback.
- **v1.4.4 — новые API для текста с авто-фоллбэком LRCLIB → NetEase → Lyrics.ovh**: у первоначального источника текста нет — плеер сам переключается на следующий; подпись источника в шапке панели («Синхронизировано • NetEase»); чужие тексты отсечены guard'ом длительности ±15 с.
- **v1.4.3 — кнопки по содержанию и крупнее, без CMD-окон, без предзагрузки, Python 3.8+, −26 % ОЗУ**: перерисованные нечитаемые иконки (тема/повтор/радио/подбор/флаги/рейка), транспорт 39px и Play 52px, CREATE_NO_WINDOW на всех ffmpeg-процессах, ленивые ffmpeg/тег-модули (~84 MB против ~113 MB при запуске).
- **v1.4.2 — нормальные иконки + окно «Звук»**: векторные PIL-иконки всех кнопок/вкладок/заголовков (тофу невозможен), одна кнопка открывает окно «Эквалайзер и скорость»: EQ (пресеты + НЧ/частота/ширина/СЧ/ВЧ) и Nightcore / Slowed+Reverb (0.75x–1.5x, −6..+6 полутонов, эхо). Параметры живут при закрытом окне.
- **v1.4.1 — поиск без дублей**: вбиваешь артиста — каждая песня ровно один раз (глушение дебаунса при Enter, поколение поиска, дедуп по (источник, id)).
- **v1.4.0 — пять больших фич**: 🎚 Скорость и тон (Nightcore / Slowed+Reverb), 📡 Радио по треку, 🔖 Кликабельные главы на прогресс-баре, 💾 Сохранить на диск (MP3 с обложкой / OGG с тегами).
- **v1.3.37 — хоткеи**: медиа-клавиши ▶ ⏭ ⏮ ⏹ в сборках; Ctrl+T/F/L работают в русской раскладке.
- **v1.3.35 — файл плеера качается быстрее**: сборка 75 → 42.6 MB (пин ffmpeg 7.1, без AVIF-декодера, 7z-сжатие).
- **v1.3.34 — скачка треков параллельно**: YouTube — 4 фрагмента + ranged-чанки 10 MB, HLS — окно из 8 соединений.

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64). **v{V}: YouTube downloads work again — every build now bundles a JS runtime (quickjs-ng, ~2 MB) + yt-dlp-ejs; without them modern yt-dlp is locked to a single crippled client that gets the "Sign in to confirm you're not a bot" wall. And the source moved to YouTube Music: search returns songs with covers and the artist's REAL channel in every row.** If a sign-in wall still appears, the status says it plainly: enable cookies in ⚙ → YouTube — or the same track is fetched from another source automatically. **Slow GitHub download?** Prepend `https://gh-proxy.com/` to any link above. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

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
