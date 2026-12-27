#!/usr/bin/env python3
"""Ежедневная проверка статуса PR microsoft/winget-pkgs#511595 (LRed 1.4.5).
Без аутентификации (публичное репо). Печатает: state/mergeable PR,
все комментарии с таймстампами (новые — всё после известных: 2×policy-service
и CLA ok от project1rebirth), состояние валидационного пайплайна head-коммита
и check-run'ы (license/cla должен оставаться success).
"""
import json
import urllib.request

PR_URL = "https://api.github.com/repos/microsoft/winget-pkgs/pulls/511595"
CMT_URL = "https://api.github.com/repos/microsoft/winget-pkgs/issues/511595/comments"
HEAD = "285f3edf51bf32524fbac4c396eab5124ba6a66e"
ST_URL = f"https://api.github.com/repos/microsoft/winget-pkgs/commits/{HEAD}/status"
CR_URL = f"https://api.github.com/repos/microsoft/winget-pkgs/commits/{HEAD}/check-runs"


def _token():
    # без токена лимит 60/ч на IP — в песочнице быстро исчерпывается;
    # токен только поднимает лимит, данные те же (репо публичное)
    try:
        return open("/tmp/.ghtoken").read().strip()
    except OSError:
        return ""


def get(url):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "lred-status-check"}
    t = _token()
    if t:
        headers["Authorization"] = f"Bearer {t}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


pr = get(PR_URL)
print("PR:", pr["state"], "| merged:", pr.get("merged"),
      "| mergeable:", pr.get("mergeable"),
      "| mergeable_state:", pr.get("mergeable_state"),
      "| closed_at:", pr.get("closed_at"))

comments = get(CMT_URL)
print("comments: всего", len(comments))
for i, c in enumerate(comments, 1):
    print(f"[{i}] {c['created_at']} {c['user']['login']} ({c['author_association']}): "
          + c["body"][:400].replace("\n", " | "))

st = get(ST_URL)
print("pipeline:", st["state"])
for s in st.get("statuses", []):
    print(" -", s["context"], s["state"], s.get("target_url") or "")

try:
    cr = get(CR_URL)
    for c in cr.get("check_runs", []):
        print("check-run:", c["name"], c["status"], c.get("conclusion"))
except Exception as e:
    print("check-runs: недоступны,", e)
