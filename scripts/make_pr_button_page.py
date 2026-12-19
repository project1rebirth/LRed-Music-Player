#!/usr/bin/env python3
"""Build download/winget_pr_open.html — a local page with a one-click PR button.

The full pre-filled compare URL is embedded as a link (no copying of long
URLs); the title and body are shown as copy-paste fallback too.
"""
import pathlib
import urllib.parse

URL = open("/tmp/pr_url.txt").read().splitlines()[0].strip()
SHORT = ("https://github.com/microsoft/winget-pkgs/compare/master..."
         "project1rebirth:add-project1rebirth-lred-music-player")

TITLE = "New package: Project1Rebirth.LRed version 1.4.5"

BODY = """### New package

- **PackageIdentifier:** Project1Rebirth.LRed
- **PackageName:** LRed Music Player
- **Version:** 1.4.5
- **Installer type:** zip (nested portable exe, `dist/LRed/LRed.exe`, alias `lred`)
- **Installer source:** official GitHub release of the publisher
  (https://github.com/project1rebirth/LRed-Music-Player/releases/tag/v1.4.5)

**What it is:** LRed (LowRamed) is a lightweight portable music player for low-end
PCs (~84 MB RAM). One search hits 8 audio sources (SoundCloud, Bandcamp, YouTube,
Deezer/iTunes previews, Audius, HearThis, ccMixter); features include synced lyrics
with automatic provider fallback (LRCLIB/NetEase/Lyrics.ovh), EQ + speed & pitch
(Nightcore / Slowed+Reverb), track radio, clickable YouTube chapters, playlist
import, 9 themes and three interface shells. MIT licensed, no API keys required.

- Homepage: https://github.com/project1rebirth/LRed-Music-Player
- Manifests were validated locally (`winget validate` equivalent: YAML schema 1.28.0,
  SHA256 recomputed from the published asset, nested exe path verified in the zip).
- I am the author of the project (GitHub account `project1rebirth`, matches the
  publisher segment of the package identifier).
"""

html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Открыть winget PR — Project1Rebirth.LRed 1.4.5</title>
<style>
  body {{ font-family: -apple-system, 'Segoe UI', Roboto, sans-serif;
         background: #0d1117; color: #e6edf3; max-width: 860px;
         margin: 0 auto; padding: 48px 24px; line-height: 1.55; }}
  h1 {{ font-size: 26px; }}
  .btn {{ display: inline-block; background: #238636; color: #fff;
          padding: 16px 32px; border-radius: 8px; font-size: 19px;
          font-weight: 600; text-decoration: none; margin: 18px 0 8px; }}
  .btn:hover {{ background: #2ea043; }}
  .step {{ color: #9198a1; margin-bottom: 26px; }}
  pre {{ background: #161b22; border: 1px solid #30363d; border-radius: 8px;
         padding: 16px; white-space: pre-wrap; word-break: break-word;
         font-size: 13px; color: #c9d1d9; }}
  code {{ background: #161b22; padding: 2px 6px; border-radius: 4px; }}
  .short {{ color: #58a6ff; word-break: break-all; }}
</style>
</head>
<body>
<h1>Открыть winget PR — Project1Rebirth.LRed 1.4.5</h1>
<p class="step">Шаг 1. Нажми кнопку — GitHub откроется с <b>уже заполненными</b>
заголовком и описанием PR.</p>
<p><a class="btn" href="{URL}">Открыть форму PR на GitHub</a></p>
<p class="step">Шаг 2. На открывшейся странице нажми зелёную кнопку
<b>Create pull request</b>. Всё, PR создан.</p>

<hr style="border-color:#30363d; margin: 34px 0;">
<p>Если кнопка не сработала — запасной путь:</p>
<p>1. Открой короткую ссылку: <a class="short" href="{SHORT}">{SHORT}</a></p>
<p>2. Нажми <b>Create pull request</b>.</p>
<p>3. Заголовок (скопируй):</p>
<pre>{TITLE}</pre>
<p>4. Описание (скопируй целиком):</p>
<pre>{urllib.parse.unquote(BODY)}</pre>
<p class="step">Когда PR создан — напиши боту номер PR, он проверит
валидацию бота и обновит README.</p>
</body>
</html>
"""

out = pathlib.Path("/home/z/my-project/download/winget_pr_open.html")
out.write_text(html, encoding="utf-8")
print(f"written {out} ({out.stat().st_size} B)")
