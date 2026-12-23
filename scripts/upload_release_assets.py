#!/usr/bin/env python3
"""Загрузка zip-ассетов на релиз v1.1.0 LRed Browser + обновление тела
релиза (секция Download). Токен из /tmp/.ghtoken. Идемпотент: существующий
ассет с тем же именем удаляется и заливается заново.
Запуск: python3 scripts/upload_release_assets.py
"""
import json
import sys
import urllib.request
from pathlib import Path

REPO = "project1rebirth/LRed-browser"
TAG = "v1.1.0"
TOKEN = Path("/tmp/.ghtoken").read_text().strip()
DIST = Path("/home/z/my-project/lred-browser/dist")
ASSETS = [
    ("LRedBrowser_1.1.0_windows.zip", "application/zip"),
    ("LRedBrowser_1.1.0_linux.zip", "application/zip"),
]

DL_SECTION = """## Download

| Archive | For |
| --- | --- |
| `LRedBrowser_1.1.0_windows.zip` | Windows 10/11: Python 3.8+ + WebView2 Runtime (already in OS); `run_lred.bat` installs pythonnet on first run. WebView2 SDK DLLs included. |
| `LRedBrowser_1.1.0_linux.zip` | Debian/Ubuntu: `sudo apt install gir1.2-webkit2-4.1 python3-gi python3-gi-cairo`, then `./run_lred.sh` |

No bundled engine by design - thin host on the system's evergreen engine.
Details: [INSTALL.txt](https://github.com/project1rebirth/LRed-browser/blob/main/INSTALL.txt)
inside each archive."""


def api(method: str, url: str, payload=None, headers=None):
    h = {"Authorization": f"Bearer {TOKEN}",
         "User-Agent": "lred-assets-script",
         "Accept": "application/vnd.github+json"}
    h.update(headers or {})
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
    rc = 0
    # release id по тегу
    code, rel = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    if code != 200:
        print(f"release {TAG} not found -> {code} {rel}")
        return 1
    rel_id, rel_body, upload_url = rel["id"], rel["body"], rel["upload_url"].split("{")[0]

    # 1) ассеты
    for name, ctype in ASSETS:
        path = DIST / name
        for a in rel.get("assets", []):
            if a["name"] == name:
                api("DELETE", f"https://api.github.com/repos/{REPO}/releases/assets/{a['id']}")
                print(f"old asset deleted: {name}")
        code = 0
        resp = ""
        req = urllib.request.Request(
            f"{upload_url}?name={name}", method="POST",
            data=path.read_bytes(),
            headers={"Authorization": f"Bearer {TOKEN}",
                     "Content-Type": ctype,
                     "User-Agent": "lred-assets-script"})
        try:
            with urllib.request.urlopen(req) as r:
                j = json.loads(r.read().decode())
            print(f"asset uploaded: {j['name']} ({j['size']/1024:.0f} KiB) -> {j['browser_download_url']}")
        except urllib.error.HTTPError as e:
            print(f"upload FAILED {name}: {e.code} {e.read().decode()[:200]}")
            rc |= 1

    # 2) тело релиза: секция Download сверху
    marker = "## Download"
    body = rel_body or ""
    if marker not in body:
        parts = body.split("\n## ", 1)
        head = parts[0].rstrip()
        rest = ("\n## " + parts[1]) if len(parts) > 1 else ""
        new_body = head + "\n\n" + DL_SECTION + ("\n" + rest if rest else "")
    else:
        new_body = body  # уже есть — не дублируем
    code, resp = api("PATCH", f"https://api.github.com/repos/{REPO}/releases/{rel_id}",
                     {"body": new_body})
    print(f"release body -> {code} {'OK' if code == 200 else resp}")

    # 3) верификация
    code, rel = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
    print(f"VERIFY: {len(rel.get('assets', []))} assets:")
    for a in rel.get("assets", []):
        print(f"  - {a['name']} {a['size']/1024:.0f} KiB, downloads: {a['download_count']}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
