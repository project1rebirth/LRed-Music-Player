#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Тело релиза v1.2.0 на GitHub (через API, Bearer-токен из /tmp/.ghtoken)."""
import json
import urllib.request
from pathlib import Path

TOKEN = Path("/tmp/.ghtoken").read_text().strip()
REPO = "project1rebirth/LRed-browser"
TAG = "v1.2.0"

BODY = """**LRed Browser v1.2.0 — блокировщик рекламы на списках uBlock Origin + адаптивный интерфейс.**

## Download

| Файл | Что это | Для кого |
|---|---|---|
| `LRedBrowser_v1.2.0_win64_portable.zip` | **Готовый exe с иконкой** — распаковать и запустить, без установки | Windows 10/11 x64 |
| `LRedBrowser_1.2.0_windows_source.zip` | Исходники + SDK DLL + `run_lred.bat` | Windows, нужен Python |
| `LRedBrowser_1.2.0_linux_source.zip` | Исходники + `run_lred.sh` | Linux, нужен WebKit2GTK |

## Что нового

- **Блокировщик рекламы вшит в базу** — те же списки, что у uBlock Origin:
  EasyList, EasyPrivacy, uBlock filters (Ads / Privacy / Quick fixes /
  Badware) и русскоязычный AdGuard RU — ~184 000 правил. Работает сразу,
  без сети. Движок — adblock-rust (тот же, что у Brave); без него —
  встроенный питон-фолбэк.
- **Кнопка AB в тулбаре**: левый клик — вкл/выкл (запоминается), правый —
  «Обновить списки фильтров». Справа на панели закладок — счётчик
  «заблокировано: N» (Windows). Списки автообновляются раз в 7 дней.
- **Интерфейс тянется в полный экран**: тулбар на TableLayoutPanel —
  омнибокс растягивается, кнопки прижимаются к правому краю при
  максимизации/F11 (фикс «замерзшего» интерфейса v1.1.x). Esc тоже
  выходит из полного экрана. Per-Monitor DPI — не мыльно на 125–200%.

## Примечания

- SmartScreen может показать предупреждение (подписи нет) — «Подробнее →
  Выполнить в любом случае»; честно описано в README_FIRST.txt в архиве.
- Данные портативные: `data/` рядом с exe (закладки, история, сессия,
  кеш фильтров).
- Движок блокировщика собирается в фоне в первые секунды после запуска.
"""

req = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}",
    headers={"Authorization": f"Bearer {TOKEN}",
             "Accept": "application/vnd.github+json"})
with urllib.request.urlopen(req, timeout=30) as r:
    rel = json.load(r)

patch = urllib.request.Request(
    f"https://api.github.com/repos/{REPO}/releases/{rel['id']}",
    data=json.dumps({"body": BODY, "name": "LRed Browser v1.2.0"}).encode(),
    headers={"Authorization": f"Bearer {TOKEN}",
             "Content-Type": "application/json",
             "Accept": "application/vnd.github+json"},
    method="PATCH")
with urllib.request.urlopen(patch, timeout=30) as r:
    print("PATCH:", r.status)
print("body updated,", len(BODY), "chars")
