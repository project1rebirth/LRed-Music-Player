#!/usr/bin/env python3
"""PATCH тела релиза v1.4.13: чистый update list (без «внутрянки» и
чат-стиля) + таблица скачивания с ЗЕРКАЛАМИ (gh-proxy.com / ghproxy.net —
перед запуском проверить живость range-запросом 206; ghfast.top и moeyy
мертвы — не включать). Размеры ассетов берутся из API (не хардкод).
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
V = "1.4.13"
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

- **«Своя тема» — настраиваемая палитра** (⚙ → «Настроить свою тему и фон…», карточка в галерее тем, чип «Своя»): 18 цветов в четырёх группах — Фоны, Текст, Акцент, Панели и границы. Клик по свотчу открывает системный выбор цвета, каждый клик перекрашивает весь плеер живьём, без перезапуска. Цвет берётся от базовой темы: выбираете основу из 14 встроенных тем — сервисные бейджи источников приходят уже приспособленными для текста. Живой валидатор контраста перечисляет слабые пары в окне редактора, но не блокирует сохранение — цвета выбирает пользователь. Настройка сохраняется и подхватывается при следующих запусках; «Отмена» возвращает тему, палитру и фон, которые были до окна.
- **Картинка на фон**: загружается своё изображение (PNG/JPG/GIF/BMP/WebP) через файловый диалог — картинка приводится к безопасному размеру (длинная сторона до 1600 px) и хранится в каталоге настроек. Режимы «Заполнить» (с кропом по центру), «Замостить» и «По центру». Затемнение 0–80% подмешивает картинку к цвету темы, чтобы она не горела поверх интерфейса; «Просвечивание панелей» 0–60% подмешивает средний цвет картинки в фоновые роли палитры — панели становятся полупрозрачными на вид, а текст и акценты не трогаются и остаются читаемыми. Фон работает с любой темой — встроенной и своей.
- **Надёжность при старте**: битый или неполный конфиг своей темы не роняет запуск — плеер честно логирует проблему и откатывается на стандартную тёмную тему.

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
*English:* portable builds for Windows / Linux / macOS (x86_64 + ARM64), everything bundled — no Python or FFmpeg needed. This release: the Custom theme — an editable palette (18 colors in four groups, live repaint without restart, contrast warnings, base it on any of the 14 built-in themes, persisted) plus a loadable background image (fill / tile / center, 0–80% dimming, panels can take the picture's average color while text stays readable). **Slow GitHub download?** Prepend `https://gh-proxy.com/` (or `https://ghproxy.net/`) to any link above — the mirror serves the same file. macOS build is unsigned: `xattr -cr LRed.app` or right-click → Open if Gatekeeper complains."""

# самопроверка: никакой «внутрянки» и чат-стиля
for bad in ("по вашим", "по запросу", "С наступающим", "жалоб", "жалоба",
            "хуйня", "стенд"):
    assert bad not in BODY, f"в теле осталось: {bad}"

d = api(f"/repos/{REPO}/releases/{rel_id}", method="PATCH", payload={"body": BODY})
print("OK:", d["tag_name"], "| body:", len(d["body"]), "chars")
print("assets:", [(a["name"], f"{a['size'] / 1048576:.1f}MB") for a in d["assets"]])
back = api(f"/repos/{REPO}/releases/tags/v{V}")
assert "gh-proxy.com" in back["body"]
assert "1.4.13" in back["body"]
print("verified: зеркало в теле =", "gh-proxy.com/https://github.com" in back["body"],
      "| длина:", len(back["body"]))
