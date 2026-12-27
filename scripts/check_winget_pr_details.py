#!/usr/bin/env python3
"""Детали PR winget-pkgs#511595: полные тела новых комментариев policy-бота,
ревью и review-комментарии людей, лейблы — для точного статуса «что делать»."""
import json
import urllib.request


def get(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + open("/tmp/.ghtoken").read().strip(),
        "User-Agent": "lred-status-check"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


BASE = "https://api.github.com/repos/microsoft/winget-pkgs"

for c in get(f"{BASE}/issues/511595/comments"):
    if "policy-service" in c["user"]["login"] and c["created_at"] > "2026-12-19T17:30":
        print("=== ПОЛНЫЙ ТЕКСТ", c["created_at"], c["user"]["login"], "===")
        print(c["body"][:2500])
        print()

rev = get(f"{BASE}/pulls/511595/reviews")
print("ревью (человеки):", len(rev))
for r in rev:
    print("-", r["created_at"], r["user"]["login"], r["state"], "|",
          (r.get("body") or "")[:300].replace("\n", " | "))

rc = get(f"{BASE}/pulls/511595/comments")
print("review-комментарии:", len(rc))
for r in rc:
    print("-", r["created_at"], r["user"]["login"], "|",
          (r.get("body") or "")[:300].replace("\n", " | "))

labels = get(f"{BASE}/issues/511595")["labels"]
print("labels:", [l["name"] for l in labels])
