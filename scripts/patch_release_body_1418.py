#!/usr/bin/env python3
"""PATCH тела релиза v1.4.18: нейтральный update list + таблица скачивания
с ЗЕРКАЛАМИ (gh-proxy.com / ghproxy.net — живость проверена range-запросом
206; ghfast.top и moeyy мертвы — не включать). Размеры ассетов из API.
PATCH по id релиза. Токен: GH_TOKEN из окружения или /tmp/.ghtoken.
Запускать ПОСЛЕ завершения сборки (нужно 6 ассетов).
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
V = "1.4.18"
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

- **«Своя тема» собирается за три клика**: в редакторе темы появился простой режим «Быстро: три цвета» — достаточно выбрать фон, текст и акцент, остальные 21 тон палитра подберёт сама (панели и границы — смешением фона с текстом, текст на акценте — чёрный или белый по контрасту, приглушённый текст держит читаемость на всех поверхностях, цвета сервисов подстраиваются под светлоту фона). Подробные 24 цвета по-прежнему доступны — открываются тумблером «Показать все 24 цвета».
- **Мастер первого запуска начинается с языка**: сначала выбор языка интерфейса, затем темы оформления (раньше тема шла первой, и названия тем приходилось читать на языке, который ещё не выбрали).
- **Профили артистов стали удобнее**: убраны дубли одной песни (основной канал, «- Topic» и VEVO часто заливают один трек — теперь он в списке один); появились кнопки «▶ Играть всё» и «🔀 В перемешку» — весь список артиста запускается одним кликом; добавлен фильтр по названию, чтобы не искать нужный трек глазами по пятидесяти строкам.
- **Карточка трека — точка входа в музыку**: клик по имени артиста открывает его профиль, клик по альбому или жанру запускает поиск по нему.
- Потеря позиции при внезапном отключении питания — прежние ≤ 30 секунд (защита из v1.4.16–1.4.17 без изменений).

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
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64), everything bundled — no Python or FFmpeg needed. This release makes the custom theme editor painless: a new "Quick: three colors" mode asks only for background, text and accent, then derives the remaining 21 tones automatically (panels and borders mixed from background and text, accent text picked black or white by contrast, muted text keeps WCAG-style readability on every surface, service badge colors follow the background lightness) — the full 24-swatch grid is still one toggle away. The first-run wizard now starts with the language step and picks the theme second. Artist profiles lost duplicate tracks (the same song uploaded by the main channel, "- Topic" and VEVO now appears once), gained "Play all" and "Shuffle" buttons plus a title filter, and the track card became a music entry point: click the artist to open their profile, click the album or genre to search for it. **Slow GitHub download?** Prepend `https://gh-proxy.com/` (or `https://ghproxy.net/`) to any link above — the mirror serves the same file. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

# самопроверка: никакой «внутрянки» и чат-стиля
for bad in ("по вашим", "по запросу", "С наступающим", "жалоб", "жалоба",
            "хуйня", "стенд"):
    assert bad not in BODY, f"в теле осталось: {bad}"

d = api(f"/repos/{REPO}/releases/{rel_id}", method="PATCH",
        payload={"name": f"LRed v{V}", "body": BODY})
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars")
print("assets:", [(a["name"], f"{a['size'] / 1048576:.1f}MB") for a in d["assets"]])
back = api(f"/repos/{REPO}/releases/tags/v{V}")
assert "gh-proxy.com" in back["body"]
assert "1.4.18" in back["body"]
print("verified: зеркало в теле =", "gh-proxy.com/https://github.com" in back["body"],
      "| длина:", len(back["body"]))
