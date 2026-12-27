#!/usr/bin/env python3
"""PATCH тела релиза v1.4.11: чистый update list вместо чат-стиля
(без «по вашим жалобам»/«по запросу»/«С наступающим!»), плюс таблица
скачивания и ЗЕРКАЛА (gh-proxy.com / ghproxy.net — проверены живым
range-запросом 206 на реальный ассет; ghfast.top и moeyy мертвы — не включать).
Размеры ассетов берутся из API (не хардкод). PATCH по id релиза.
Токен: GH_TOKEN из окружения или /tmp/.ghtoken.
"""
import json
import os
import urllib.request


def _token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t
    return open("/tmp/.ghtoken").read().strip()


TOKEN = _token()
REPO = "project1rebirth/LRed-Music-Player"
V = "1.4.11"
BASE = f"https://github.com/{REPO}/releases/download/v{V}"
PROXY = "https://gh-proxy.com/"


def api(path, method="GET", payload=None):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=json.dumps(payload).encode() if payload is not None else None,
        method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


rel = api(f"/repos/{REPO}/releases/tags/v{V}")
rel_id, tag = rel["id"], rel["tag_name"]
assert tag == f"v{V}", f"тег = {tag}, ожидался v{V}"
sizes = {a["name"]: a["size"] for a in rel["assets"]}
assert len(sizes) == 6, f"ассетов {len(sizes)}, ожидалось 6"


def mb(key):
    b = sizes.get(f"LRed_v{V}_{key}")
    return f"{b / 1048576:.1f} MB" if b else "?"


def dl(key, label):  # прямая ссылка
    return f"[{label}]({BASE}/LRed_v{V}_{key})"


def mr(key, label):  # через зеркало gh-proxy
    return f"[{label}]({PROXY}{BASE}/LRed_v{V}_{key})"


dl_rows = "\n".join([
    f"| **Windows 10/11 64-bit** | "
    f"{dl('win64_portable.7z', '7z — ' + mb('win64_portable.7z'))} · "
    f"{dl('win64_portable.zip', 'zip — ' + mb('win64_portable.zip'))} | "
    f"{mr('win64_portable.7z', '7z')} · {mr('win64_portable.zip', 'zip')} |",
    f"| **Linux x86_64** (glibc 2.35+: Ubuntu 22.04+/Debian 12+/Fedora 36+) | "
    f"{dl('linux64_portable.tar.gz', 'tar.gz — ' + mb('linux64_portable.tar.gz'))} | "
    f"{mr('linux64_portable.tar.gz', 'tar.gz')} |",
    f"| **Linux ARM64** (Raspberry Pi 5 и другие SBC) | "
    f"{dl('linux_arm64_portable.tar.gz', 'tar.gz — ' + mb('linux_arm64_portable.tar.gz'))} | "
    f"{mr('linux_arm64_portable.tar.gz', 'tar.gz')} |",
    f"| **macOS Apple Silicon (M1–M4)** | "
    f"{dl('mac_arm64.zip', 'zip — ' + mb('mac_arm64.zip'))} | "
    f"{mr('mac_arm64.zip', 'zip')} |",
    f"| **macOS Intel** | "
    f"{dl('mac_x86_64.zip', 'zip — ' + mb('mac_x86_64.zip'))} | "
    f"{mr('mac_x86_64.zip', 'zip')} |",
])

BODY = f"""**LRed v{V}** — портативные сборки для Windows, Linux и macOS. Всё необходимое уже внутри: отдельные Python и FFmpeg не требуются.

## Что нового

- **Поиск «Авто (все)»** — первая строка списка источников: один запрос уходит по всем 8 источникам параллельно, результаты сливаются по кругу. Выбор конкретного источника ищет только в нём. Попутно исправлен поиск по «YouTube Music» — с v1.4.8 он мог молча возвращать пустой результат.
- **Профили артистов исправлены**: имя артиста в строках YouTube Music читается из accessibility-лейблов (YouTube перенёс данные в декабре 2026), профиль iTunes заработал впервые — запрос уходил не в тот эндпоинт.
- **Кнопка 🔁 — четыре режима**: выкл → повтор трека → список по кругу → радио (по концу очереди подхватываются похожие треки). Повтор одного трека больше не перекачивает файл — микшер перезапускает уже загруженный.
- **Бесшовное воспроизведение (gapless) по умолчанию** для новых конфигов; предзагруженный следующий трек получает эквалайзер; пауза между скачанными треками убрана.
- **Импорт любимых и плейлистов из старой установки** (⚙ → «Импорт любимых и плейлистов...»): указывается папка старой сборки, библиотека вливается с дедупликацией. Обновление распаковкой нового архива больше не «теряет» избранное — оно остаётся в старой папке и импортируется одной кнопкой.
- **Рекомендации умнее**: «похоже на» строится на родственных артистах Deezer, лента смешивает чарт Deezer с трендами Audius, песни iTunes замыкают цепочку.
- **78 жанров вместо 22**: добавлены breakcore, hardbass, phonk, nightcore, speedcore, frenchcore, psytrance, IDM, dub techno и десятки других; каждый жанр знает свой маршрут (тренды Audius / категории HearThis / поиск по слову для нишевых).
- **5 новогодних тем**: Гирлянда (зимняя ночь, янтарный свет лампочек), Палочка-конфета (красно-белая), Снежная (лёгкий иней), Мандариновая (хвоя и мандарины), Новогодняя ночь (индиго, серебро и золото курантов). Все палитры проходят валидатор контраста.
- **Настройки прокручиваются**: секции — в прокручиваемой области, «Сохранить/Отмена» всегда на виду; окно больше не обрезается на низких экранах.
- **Аудит безопасности**: закрыт path traversal в именах кэш-файлов, обложки и плейлисты по URL читаются с лимитами, у всех сетевых вызовов есть таймауты, eval/exec/shell-субпроцессов нет. Утечек памяти нет: +28 KB RSS за 30 циклов нагрузки, простой — 0.3% CPU.

Полный список изменений — в [CHANGELOG.md](https://github.com/{REPO}/blob/main/CHANGELOG.md).

## Скачать

| Платформа | Прямая ссылка | Через зеркало (gh-proxy.com) |
|---|---|---|
{dl_rows}

### Если GitHub качается медленно
Провайдеры нередко душат маршрут до CDN GitHub. Зеркало отдаёт **тот же файл**: колонка «Через зеркало» — готовые ссылки через gh-proxy.com. Другие зеркала — тот же приём, префикс к любой прямой ссылке:

| Зеркало | Префикс |
|---|---|
| **gh-proxy.com** | `https://gh-proxy.com/` |
| ghproxy.net | `https://ghproxy.net/` |

Пример (префикс + прямая ссылка):

```
{PROXY}{BASE}/LRed_v{V}_win64_portable.7z
```

### Как запускать
- **Windows**: распаковать архив, запустить `LRed.exe`. Обновление — заменить содержимое папки (настройки хранятся рядом с exe). **SmartScreen**: сборка без подписи (сертификат стоит денег, проект бесплатный) — «Подробнее» → «Выполнить в любом случае»; в zip есть `README_FIRST.txt` с объяснением, почему антивирус может ошибочно ругаться на встроенные yt-dlp/ffmpeg и как проверить самому (собрать из исходников).
- **Linux**: `tar xzf LRed_v*_portable.tar.gz && ./LRed/LRed`. Версия собрана на ubuntu:22.04 — нужен glibc 2.35+ (Ubuntu 22.04+, Debian 12+, Fedora 36+). Звук — через SDL2 (ALSA/PulseAudio есть в дистрибутивах по умолчанию). Медиа-клавиши на клавиатуре работают глобально.
- **macOS**: распаковать `LRed.app`, перетащить в «Программы». Сборка **без подписи кода** — если macOS блокирует запуск: `xattr -cr /Applications/LRed.app` или правый клик → «Открыть». Настройки живут в `~/Library/Application Support/LRed` (переживают замену .app). Трей-иконка и медиа-хоткеи на macOS отключены (без подписи требуют разрешений; поиск/скачивание/EQ/текст/темы работают полностью).

---
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64), everything bundled — no Python or FFmpeg needed. This release: parallel search across all 8 sources («Auto (all)»), fixed artist profiles, 4 repeat modes (incl. radio), gapless by default, library import from older installs, smarter recommendations, 78 genres, 5 New Year themes, scrollable settings, security audit (path traversal fixed, timeouts everywhere). **Slow GitHub download?** Prepend `https://gh-proxy.com/` (or `https://ghproxy.net/`) to any link above — the mirror serves the same file. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

# самопроверка: никакой «внутрянки»
for bad in ("по вашим", "по запросу", "С наступающим", "жалоб", "жалоба"):
    assert bad not in BODY, f"в теле осталось: {bad}"

d = api(f"/repos/{REPO}/releases/{rel_id}", method="PATCH", payload={"body": BODY})
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars")
print("assets:", [(a["name"], f"{a['size'] / 1048576:.1f}MB") for a in d["assets"]])
back = api(f"/repos/{REPO}/releases/tags/v{V}")
assert "gh-proxy.com" in back["body"] and "ЗЕРКАЛ" not in back["body"]
print("verified: зеркало в теле =", "gh-proxy.com/https://github.com" in back["body"],
      "| длина:", len(back["body"]))
