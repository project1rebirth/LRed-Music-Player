#!/usr/bin/env python3
"""Поллер релиза v1.4.4: ждёт CI (офлайн-тесты) и Portable builds, печатает
статусы джоб с шагами у упавших, на успехе — список ассетов Latest.
Аргумент: id run'а сборки (Portable builds). POLL_SEC — лимит.
Токен: GH_TOKEN из окружения или /tmp/.ghcred.sh.
"""
import json
import os
import sys
import time
import urllib.request

def _token():
    t = os.environ.get("GH_TOKEN")
    if t:
        return t
    try:
        return open("/tmp/.ghtoken").read().strip()
    except OSError:
        pass
    env = open("/tmp/.ghcred.sh").read().strip()
    return env.split("=", 1)[1].strip()

TOKEN = _token()
REPO = "project1rebirth/LRed-Music-Player"
DEADLINE = time.time() + int(os.environ.get("POLL_SEC", "560"))
HDR = {"Authorization": f"Bearer {TOKEN}",
       "Accept": "application/vnd.github+json"}


def api(path):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}",
                                 headers=HDR)
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def runs_for_ref(ref):
    d = api("/actions/runs?per_page=12&event=push")
    return [r for r in d["workflow_runs"] if r["head_sha"].startswith(ref)]


ref = sys.argv[1] if len(sys.argv) > 1 else ""
if not ref:
    br = api("/git/ref/tags/v1.4.4")
    ref = br["object"]["sha"]

while True:
    try:
        rs = runs_for_ref(ref)
        if not rs:
            print(f"[{time.strftime('%H:%M:%S')}] runs for {ref[:8]} не найдены", flush=True)
        else:
            parts = []
            done_all = True
            for r in rs:
                mark = f"{r['name']}={r['status']}" + (f"/{r['conclusion']}" if r["conclusion"] else "")
                parts.append(mark)
                if r["status"] != "completed":
                    done_all = False
            print(f"[{time.strftime('%H:%M:%S')}] " + " | ".join(parts), flush=True)
            if done_all:
                bad = [r for r in rs if r["conclusion"] != "success"]
                if bad:
                    for r in bad:
                        print(f"FAILED: {r['name']} ({r['html_url']})", flush=True)
                        try:
                            jobs = api(f"/actions/runs/{r['id']}/jobs?per_page=20")["jobs"]
                            for j in jobs:
                                if j["conclusion"] not in ("success", "skipped", None):
                                    for s in j["steps"]:
                                        if s["conclusion"] not in ("success", "skipped", None):
                                            print(f"  job={j['name']} step={s['name']} "
                                                  f"({s['conclusion']})", flush=True)
                        except Exception as e:
                            print("  jobs:", e, flush=True)
                    sys.exit(1)
                rel = api("/releases/latest")
                print("LATEST:", rel["tag_name"], flush=True)
                for a in rel["assets"]:
                    print(f"  {a['name']}  {a['size'] / 1048576:.1f} MB", flush=True)
                if rel["tag_name"] != "v1.4.4":
                    print("ВНИМАНИЕ: Latest не v1.4.4 — ассеты могут быть не готовы", flush=True)
                sys.exit(0)
    except SystemExit:
        raise
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] poll err: {e}", flush=True)
    if time.time() > DEADLINE:
        print("TIMEOUT поллера — продолжайте вручную", flush=True)
        sys.exit(2)
    time.sleep(20)
