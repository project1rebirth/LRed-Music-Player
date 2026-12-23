#!/usr/bin/env python3
"""Публикация LRed Browser v1.1.0: About (description/website/topics),
тег v1.1.0 и GitHub Release. Токен читается из /tmp/.ghtoken, в вывод
не попадает. Запуск: python3 scripts/publish_browser_110.py
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO_DIR = "/home/z/my-project/lred-browser"
REPO = "project1rebirth/LRed-browser"
TOKEN = Path("/tmp/.ghtoken")
API = "https://api.github.com"

DESCRIPTION = (
    "LRed Browser - a lightweight browser on the system's evergreen engine "
    "(WebView2 / WebKit2GTK). Thin host: no bundled Chromium, session restored "
    "lazily, autosaved every 30 s."
)
TOPICS = [
    "browser", "python", "webview2", "webkit2gtk", "lightweight",
    "cross-platform", "privacy", "windows", "linux",
]

RELEASE_TAG = "v1.1.0"
RELEASE_NAME = "LRed Browser 1.1.0"
RELEASE_BODY = """## Новое

- **Подсказки омнибокса** — дропдаун из закладок, истории и поиска. Честное ранжирование (закладка > свежая история > URL-префикс > подстрока > мешок слов), дедуп по URL. ↑/↓/Enter/Esc.
- **Ленивое восстановление сессии** — при старте грузится только активная вкладка, остальные при первом показе: быстрый старт, меньше ОЗУ на десятке вкладок.
- **Автосохранение каждые 30 с** — краш или kill не теряет открытые вкладки (история пишется вместе с сессией по dirty-флагу).
- **Ctrl+Shift+T** — вернуть закрытую вкладку (стек на 20, без мусорных about:blank).
- **Ctrl+1..9** — вкладка по номеру, 9 = последняя.
- **F11** — полный экран.

## Технически

- Юнит-тесты ядра: 50 → 69 (подсказки, ClosedStack).
- Отложенная вкладка не инициализирует движок (WebKit/WebView2) до показа.
- Тонкий хост без вшитого Chromium: WebView2 (Windows) / WebKit2GTK (Linux).

Полный список: [CHANGELOG.md](https://github.com/project1rebirth/LRed-browser/blob/main/CHANGELOG.md)"""


def api(method: str, path: str, payload: dict | None = None):
    req = urllib.request.Request(
        f"{API}{path}",
        method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {TOKEN.read_text().strip()}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "lred-publish-script",
        },
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


def run_git(*args) -> bool:
    r = subprocess.run(
        ["git", "-c", "credential.helper=/tmp/.ghcred.sh", *args],
        cwd=REPO_DIR, capture_output=True, text=True,
    )
    tail = (r.stdout + r.stderr).strip().splitlines()
    print("git", " ".join(args[:3]), "->", "OK" if r.returncode == 0 else "FAILED")
    for line in tail[-4:]:
        print("   ", line)
    return r.returncode == 0


def main() -> int:
    rc_total = 0

    # 1) About: description + homepage
    code, body = api("PATCH", f"/repos/{REPO}", {
        "description": DESCRIPTION,
        "homepage": "https://github.com/project1rebirth/LRed-browser",
    })
    ok = code in (200, 201)
    print(f"PATCH about -> {code} {'OK' if ok else body}")
    rc_total |= 0 if ok else 1

    # 2) Topics
    code, body = api("PUT", f"/repos/{REPO}/topics", {"names": TOPICS})
    ok = code in (200, 202, 204)
    print(f"PUT topics -> {code} {'OK' if ok else body}")
    rc_total |= 0 if ok else 1

    # 3) Tag v1.1.0 (annotated) + push
    tag_rc = subprocess.run(["git", "tag", "-a", RELEASE_TAG, "-m",
                             "LRed Browser 1.1.0"], cwd=REPO_DIR,
                            capture_output=True, text=True)
    if tag_rc.returncode != 0:
        print("git tag ->", (tag_rc.stderr or tag_rc.stdout).strip()[:200], "(возможно, уже существует)")
    ok = run_git("push", "origin", RELEASE_TAG)
    rc_total |= 0 if ok else 1

    # 4) Release (idempotent: если уже есть — не дублируем)
    code, body = api("POST", f"/repos/{REPO}/releases", {
        "tag_name": RELEASE_TAG,
        "name": RELEASE_NAME,
        "body": RELEASE_BODY,
        "draft": False,
        "prerelease": False,
        "make_latest": "true",
    })
    ok = code in (201, 202) or (code == 422 and "already_exists" in str(body))
    print(f"POST release -> {code} {'OK' if ok else body}")
    rc_total |= 0 if ok else 1

    # 5) Верификация
    code, body = api("GET", f"/repos/{REPO}")
    if isinstance(body, dict):
        print(f"VERIFY repo -> {code}; description={bool(body.get('description'))}, "
              f"topics={body.get('topics', [])}")
    code, rel = api("GET", f"/repos/{REPO}/releases/latest")
    if isinstance(rel, dict):
        print(f"VERIFY release -> {code}; tag={rel.get('tag_name')}, url={rel.get('html_url')}")
    return rc_total


if __name__ == "__main__":
    sys.exit(main())
