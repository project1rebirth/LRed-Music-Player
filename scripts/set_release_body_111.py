#!/usr/bin/env python3
"""Тело релиза v1.1.1: секция Download с тремя ассетами + заметки из CHANGELOG.
Запуск: python3 scripts/set_release_body_111.py
"""
import json
import sys
import urllib.request
from pathlib import Path

REPO = "project1rebirth/LRed-browser"
TAG = "v1.1.1"
TOKEN = Path("/tmp/.ghtoken").read_text().strip()

BODY = """## Download

| Asset | For |
| --- | --- |
| `LRedBrowser_v1.1.1_win64_portable.zip` (12 MB) | **Windows 10/11 — обычным пользователям.** Распаковать, запустить `LRedBrowser.exe`. Python и SDK WebView2 внутри, установки нет. SmartScreen: «Подробнее» → «Выполнить в любом случае» (подписи кода нет — см. README_FIRST.txt внутри). |
| `LRedBrowser_1.1.1_windows.zip` | Windows, запуск из исходников: Python 3.8+, `run_lred.bat` сам ставит pythonnet. |
| `LRedBrowser_1.1.1_linux.zip` | Debian/Ubuntu: `sudo apt install gir1.2-webkit2-4.1 python3-gi python3-gi-cairo`, затем `./run_lred.sh`. |

## Что нового

- **Иконка приложения**: значок exe, окно и таскбар (WinForms) и GTK-окно —
  тёмный тайл, окно браузера с тулбаром, красная «L».
- **Портативный exe**: PyInstaller onedir (мгновенный старт, без распаковки
  в temp при каждом запуске), pythonnet и SDK-библиотеки WebView2 внутри.
- Без вшитого движка — как и раньше: рендерит системный evergreen WebView2.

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
