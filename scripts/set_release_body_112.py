#!/usr/bin/env python3
"""Тело релиза v1.1.2: явная инструкция «exe внутри portable-архива» +
заметки v1.1.2 из CHANGELOG. Запуск: python3 scripts/set_release_body_112.py
"""
import json
import sys
import urllib.request
from pathlib import Path

REPO = "project1rebirth/LRed-browser"
TAG = "v1.1.2"
TOKEN = Path("/tmp/.ghtoken").read_text().strip()

BODY = """## Как запустить (Windows) — 30 секунд

1. Скачайте **`LRedBrowser_v1.1.2_win64_portable.zip` (12 MB)** — это и есть сборка exe.
2. Распакуйте папку целиком.
3. Запустите **`LRedBrowser.exe`** внутри. Устанавливать ничего не нужно:
   Python и SDK WebView2 уже внутри, движок — системный.

> ⚠ Не путайте архивы: `LRedBrowser_1.1.2_windows_source.zip` — это исходники
> для запуска через Python (`run_lred.bat`), exe там нет.

SmartScreen: «Подробнее» → «Выполнить в любом случае» — у сборки нет платной
подписи кода (подробности в README_FIRST.txt внутри архива).

## Что нового в 1.1.2

- **Стартовая страница — теперь локальная** (`about:start`): знак иконки,
  часы, поиск в DuckDuckGo, шпаргалка хоткеев. Открывается мгновенно и
  без сети — белый экран «Загрузка…» при первом запуске больше не появляется.
  Новая вкладка (Ctrl+T, «+») открывает её же.
- **Ошибки стали видимыми**: `data/log.txt` (версия runtime WebView2,
  ошибки инициализации ядра, провалы навигации с кодом ошибки) + сообщения
  в заголовке окна и на вкладке («⚠ не открылось»). Если что-то не
  грузится — пришлите содержимое `log.txt`.
- **Перетаскивание окна без рывков**: таймер синка спал в модальном цикле
  драга и дёргал дюжину контролов каждые 700 мс — на время перемещения
  синк остановлен, плюс ранний выход, если ничего не изменилось.

Полный список: [CHANGELOG.md](https://github.com/project1rebirth/LRed-browser/blob/main/CHANGELOG.md)"""


def api(method: str, url: str, payload=None):
    h = {"Authorization": f"Bearer {TOKEN}",
         "User-Agent": "lred-body-script",
         "Accept": "application/vnd.github+json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, method=method, data=data, headers=h)
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def main() -> int:
    code, rel = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if code != 200:
        print(f"release not found: {code}")
        return 1
    code, _ = api("PATCH", f"https://api.github.com/repos/{REPO}/releases/{rel['id']}",
                  {"body": BODY})
    print(f"release body -> {code}")
    return 0 if code == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
