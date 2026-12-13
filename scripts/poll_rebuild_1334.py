#!/usr/bin/env python3
"""Поллер пересборки v1.3.34 (dispatch-ран): статус джобы по шагам,
затем релиз/ассеты (имя, размер) и флаг Latest."""
import json
import sys
import time
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
RUN = sys.argv[1] if len(sys.argv) > 1 else "49015417326"
HDR = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}


def api(path):
    with urllib.request.urlopen(urllib.request.Request(
            f"https://api.github.com/repos/{REPO}/{path}", headers=HDR)) as r:
        return json.load(r)


deadline = time.time() + 40 * 60
while time.time() < deadline:
    run = api(f"actions/runs/{RUN}")
    if run["status"] not in ("in_progress", "queued", "pending", None):
        print(f"RUN DONE: status={run['status']} conclusion={run['conclusion']}")
        break
    jobs = api(f"actions/runs/{RUN}/jobs")["jobs"]
    multi = len(jobs) > 1
    steps = " | ".join(
        f"{(j['name'][:14] + '::') if multi else ''}{s['name'][:30]}:{s['conclusion'] or s['status']}"
        for j in jobs for s in j["steps"]
        if s["name"] not in ("Set up job", "Post Run actions/checkout@v4",
                             "Post Run actions/setup-python@v5", "Complete job"))
    print(f"[{time.strftime('%H:%M:%S')}] {run['status']} :: {steps}", flush=True)
    time.sleep(45)
else:
    print("TIMEOUT 30 мин")
    sys.exit(1)

run = api(f"actions/runs/{RUN}")
if run["conclusion"] != "success":
    sys.exit(2)

rel = api("releases/latest")
print("LATEST:", rel["tag_name"], "| published:", rel["published_at"])
total = 0
for a in rel["assets"]:
    mb = a["size"] / 1048576
    total += mb
    print(f"  {a['name']}  {mb:.1f} MB  (скачиваний: {a['download_count']})")
print(f"  итого: {total:.1f} MB")
body = rel.get("body") or ""
print("body:", len(body), "chars | зеркала в теле:", "gh-proxy.com" in body)
