#!/usr/bin/env python3
"""Submit Project1Rebirth.LRed 1.4.5 manifests to microsoft/winget-pkgs.

Uses the Git Data API so the 2 GB winget-pkgs repo never has to be cloned:
blobs -> tree (on top of current branch tree) -> commit -> update ref -> open PR.
"""
import base64
import json
import pathlib
import subprocess
import sys
import urllib.request

FORK = "project1rebirth/winget-pkgs"
UPSTREAM = "microsoft/winget-pkgs"
BRANCH = "add-project1rebirth-lred-music-player"
MANIFEST_DIR = pathlib.Path(
    "/home/z/my-project/packaging/winget/manifests/p/Project1Rebirth/LRed/1.4.5"
)

PR_TITLE = "New package: Project1Rebirth.LRed version 1.4.5"
PR_BODY = """### New package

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


def api(method: str, url: str, token: str, payload=None):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data) as resp:
        body = resp.read().decode()
        return json.loads(body) if body.strip() else {}


def main() -> int:
    token = subprocess.run(
        ["bash", "-c", "source /tmp/.ghcred.sh && echo $GH_TOKEN"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()

    # 1. Current branch head
    ref = api("GET", f"https://api.github.com/repos/{FORK}/git/ref/heads/{BRANCH}", token)
    head_sha = ref["object"]["sha"]
    print(f"[1] branch head: {head_sha[:12]}")

    commit = api("GET", f"https://api.github.com/repos/{FORK}/git/commits/{head_sha}", token)
    base_tree = commit["tree"]["sha"]
    print(f"[2] base tree: {base_tree[:12]}")

    # 2. Blobs
    tree_entries = []
    for path in sorted(MANIFEST_DIR.glob("*.yaml")):
        content = path.read_bytes()
        blob = api("POST", f"https://api.github.com/repos/{FORK}/git/blobs", token, {
            "content": base64.b64encode(content).decode(),
            "encoding": "base64",
        })
        rel = f"manifests/p/Project1Rebirth/LRed/1.4.5/{path.name}"
        tree_entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print(f"[3] blob ok: {rel} ({len(content)} B)")

    # 3. Tree on top of the current one
    tree = api("POST", f"https://api.github.com/repos/{FORK}/git/trees", token, {
        "base_tree": base_tree, "tree": tree_entries,
    })
    print(f"[4] new tree: {tree['sha'][:12]}")

    # 4. Commit
    new_commit = api("POST", f"https://api.github.com/repos/{FORK}/git/commits", token, {
        "message": "Add Project1Rebirth.LRed version 1.4.5",
        "tree": tree["sha"],
        "parents": [head_sha],
    })
    print(f"[5] commit: {new_commit['sha'][:12]}")

    # 5. Fast-forward the branch
    api("PATCH", f"https://api.github.com/repos/{FORK}/git/refs/heads/{BRANCH}", token, {
        "sha": new_commit["sha"], "force": False,
    })
    print(f"[6] branch {BRANCH} -> {new_commit['sha'][:12]}")

    # 6. Pull request (skip silently if it already exists)
    existing = api(
        "GET",
        f"https://api.github.com/search/issues?q=repo:{UPSTREAM}+type:pr+author:project1rebirth",
        token,
    )
    if existing.get("total_count"):
        for it in existing["items"]:
            print(f"[7] PR already exists: #{it['number']} {it['title']}")
            return 0
    pr = api("POST", f"https://api.github.com/repos/{UPSTREAM}/pulls", token, {
        "title": PR_TITLE,
        "head": f"{FORK.split('/')[0]}:{BRANCH}",
        "base": "master",
        "body": PR_BODY,
        "maintainer_can_modify": True,
    })
    print(f"[7] PR opened: #{pr['number']} {pr['html_url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
