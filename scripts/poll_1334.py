#!/usr/bin/env python3
"""Поллинг сборок v1.3.33 + v1.3.34 (два тега, два запуска Portable EXE):
статус каждой джобы по шагам, затем релизы, ассеты и флаг Latest.
Запуск: python3 scripts/poll_1334.py [секунды]"""
import json
import sys
import time
import urllib.request

REPO = "project1rebirth/LRed-Music-Player"
TAGS = ["v1.3.33", "v1.3.34"]


def get(url):
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + open("/tmp/.ghtoken").read().strip(),
        "Accept": "application/vnd.github+json",
        "User-Agent": "LRed-poll"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def find_run(tag):
    d = get(f"https://api.github.com/repos/{REPO}/actions/workflows/release_exe.yml/runs?per_page=30")
    for run in d.get("workflow_runs", []):
        if run.get("head_branch") == tag and run.get("event") in ("push", "workflow_dispatch"):
            return run
    return None


def job_status(tag, run_id):
    jobs = get(f"https://api.github.com/repos/{REPO}/actions/runs/{run_id}/jobs")
    j = jobs["jobs"][0]
    step = next((s["name"] for s in j.get("steps", [])
                 if s["status"] != "completed" and s["conclusion"] is None), "—")
    return f"{tag}: {j['status']} / {j['conclusion']} | шаг: {step}", j["status"] == "completed"


def main():
    deadline = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 900)
    runs = {}
    done = set()
    while len(done) < len(TAGS) and time.time() < deadline:
        for tag in TAGS:
            if tag in done:
                continue
            if tag not in runs:
                runs[tag] = find_run(tag)
            if runs[tag] is None:
                print(time.strftime("%H:%M:%S"), f"{tag}: запуск ещё не появился", flush=True)
                continue
            line, complete = job_status(tag, runs[tag]["id"])
            print(time.strftime("%H:%M:%S"), line, flush=True)
            if complete:
                done.add(tag)
        if len(done) < len(TAGS):
            time.sleep(20)

    time.sleep(10)
    for tag in TAGS:
        try:
            rel = get(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}")
            print(f"RELEASE {tag}:", rel.get("name"), "| draft:", rel.get("draft"))
            for a in rel.get("assets", []):
                print("  ASSET:", a["name"], round(a["size"] / 1048576, 1), "MB")
        except Exception as e:
            print(f"release {tag}: ещё нет —", e)
    try:
        latest = get(f"https://api.github.com/repos/{REPO}/releases/latest")
        print("Latest:", latest.get("tag_name"))
    except Exception as e:
        print("latest:", e)


if __name__ == "__main__":
    main()
