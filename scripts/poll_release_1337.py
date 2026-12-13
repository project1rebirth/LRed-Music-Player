#!/usr/bin/env python3
"""Поллер релиза v1.3.37: ждёт завершения run 49114484667 (Portable builds),
печатает статусы джоб с шагами у упавших, на успехе — список ассетов.
Аргумент: id run'а (по умолчанию 49114484667). Exit: 0=успех, 2=сборка красная.
"""
import json
import os
import sys
import time
import urllib.request

TOKEN = open("/tmp/.ghtoken").read().strip()
REPO = "project1rebirth/LRed-Music-Player"
RUN = sys.argv[1] if len(sys.argv) > 1 else "49114484667"
DEADLINE = time.time() + int(os.environ.get("POLL_SEC", "560"))
HDR = {"Authorization": f"Bearer {TOKEN}",
       "Accept": "application/vnd.github+json"}


def api(path):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}",
                                 headers=HDR)
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def get(path):
    return api(path)


while True:
    try:
        run = get(f"/actions/runs/{RUN}")
        jobs = get(f"/actions/runs/{RUN}/jobs?per_page=20")["jobs"]
    except Exception as e:
        print("API error:", e, flush=True)
        time.sleep(30)
        continue

    line = f"[{time.strftime('%H:%M:%S')}] {run['status']}"
    if run.get("conclusion"):
        line += f" ({run['conclusion']})"
    print(line + " | jobs: " + "; ".join(
        f"{j['name']}={j['status']}{('/' + j['conclusion']) if j['conclusion'] else ''}"
        for j in jobs), flush=True)

    if run["status"] == "completed":
        if run["conclusion"] == "success":
            print("BUILD OK", flush=True)
            break
        for j in jobs:
            if j["conclusion"] not in ("success", "skipped"):
                print(f"FAILED job: {j['name']}", flush=True)
                for s in j["steps"]:
                    if s["conclusion"] not in ("success", "skipped", None):
                        print(f"  step: {s['name']} -> {s['conclusion']}", flush=True)
        sys.exit(2)
    if time.time() > DEADLINE:
        print("TIMEOUT: still building", flush=True)
        sys.exit(1)
    time.sleep(45)

rel = get("/releases/latest")
print(f"Latest: {rel['tag_name']} ({rel['name']})", flush=True)
for a in rel["assets"]:
    print(f"  {a['name']}  {a['size'] / 1048576:.1f} MB  dl={a['download_count']}",
          flush=True)
