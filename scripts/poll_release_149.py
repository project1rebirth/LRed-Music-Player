#!/usr/bin/env python3
"""Поллер релиза v1.4.9: ждёт CI и Portable builds по тегу v1.4.9, печатает
статусы джоб с шагами у упавших, на успехе — список ассетов релиза.
Токен: GH_TOKEN из окружения или /tmp/.ghcred.sh. POLL_SEC — лимит.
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
        return open("/tmp/.ghcred.sh").read().strip().split("=", 1)[1].strip()
    except OSError:
        return ""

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


def jobs_of(run_id):
    d = api(f"/actions/runs/{run_id}/jobs?per_page=30")
    return d.get("jobs", [])


def show(jobs, only_names=None):
    for j in jobs:
        name = j["name"]
        if only_names and not any(n.lower() in name.lower() for n in only_names):
            continue
        print(f"  [{j['status']}/{j.get('conclusion')}] {name}")
        if j.get("conclusion") not in ("success", "skipped", None):
            for s in j.get("steps", []):
                if s.get("conclusion") not in ("success", "skipped", None):
                    print(f"      step FAILED: {s['name']}")


def main():
    obj = api("/git/ref/tags/v1.4.9")["object"]
    ref = obj["sha"]
    if obj["type"] == "tag":  # аннотированный тег: нужен SHA коммита
        ref = api(f"/git/tags/{ref}")["object"]["sha"]
    print("tag v1.4.9 ->", ref[:12])
    built = False
    while time.time() < DEADLINE:
        runs = runs_for_ref(ref)
        builds = [r for r in runs
                  if (r["name"].startswith("Portable builds")
                      or r["name"] == "CI") and r.get("run_attempt")]
        if not builds:
            print("runs ещё не появились...", flush=True)
            time.sleep(20)
            continue
        done_all = True
        for r in builds:
            st, cc = r["status"], r.get("conclusion")
            print(f"[{st}/{cc}] {r['name']} (id {r['id']})", flush=True)
            if st in ("queued", "in_progress"):
                done_all = False
            if cc == "failure":
                show(jobs_of(r["id"]))
                return 1
        if done_all:
            built = True
            break
        time.sleep(30)

    if not built:
        print("TIMEOUT: сборки не завершились в лимит; статусы выше.")
        return 2

    print("--- все сборки завершены; состояние релиза v1.4.9:")
    rel = None
    for attempt in range(12):
        rels = api("/releases?per_page=5")
        rel = next((x for x in rels if x.get("tag_name") == "v1.4.9"), None)
        if rel:
            break
        time.sleep(10)
    if not rel:
        print("релиз v1.4.9 не появился")
        return 1
    print(f"release: draft={rel['draft']} prerelease={rel['prerelease']} "
          f"assets={len(rel['assets'])}")
    for a in rel["assets"]:
        print(f"  {a['name']} — {a['size']/(1024*1024):.1f} MB [{a['state']}]")
    ok = (not rel["draft"]) and len(rel["assets"]) == 6 and \
        all(a["state"] == "uploaded" for a in rel["assets"])
    print("RELEASE OK" if ok else "RELEASE НЕ ГОТОВ (см. выше)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
