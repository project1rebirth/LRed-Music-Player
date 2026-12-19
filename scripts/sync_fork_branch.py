#!/usr/bin/env python3
"""Sync fork master with upstream, then rebase the manifests commit onto it.

Result: branch add-project1rebirth-lred-music-player = upstream master head
+ exactly the 3 manifest files, so the PR opens on a fresh base with a clean
3-file diff and no "out-of-date branch" bot noise.
"""
import json
import subprocess
import sys
import urllib.request

FORK = "project1rebirth/winget-pkgs"
UPSTREAM = "microsoft/winget-pkgs"
BRANCH = "add-project1rebirth-lred-music-player"
BLOB_FILES = [
    ("Project1Rebirth.LRed.yaml", "manifests/p/Project1Rebirth/LRed/1.4.5/"),
    ("Project1Rebirth.LRed.locale.en-US.yaml", "manifests/p/Project1Rebirth/LRed/1.4.5/"),
    ("Project1Rebirth.LRed.installer.yaml", "manifests/p/Project1Rebirth/LRed/1.4.5/"),
]
LOCAL_DIR = "/home/z/my-project/packaging/winget/manifests/p/Project1Rebirth/LRed/1.4.5"


def api(method, url, token, payload=None):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    data = json.dumps(payload).encode() if payload is not None else None
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data) as resp:
            body = resp.read().decode()
            return json.loads(body) if body.strip() else {}
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_body": e.read().decode()[:300]}


def main():
    token = subprocess.run(
        ["bash", "-c", "source /tmp/.ghcred.sh && echo $GH_TOKEN"],
        capture_output=True, text=True, check=True).stdout.strip()

    # 1. Fast-forward fork master to upstream master
    sync = api("POST", f"https://api.github.com/repos/{FORK}/merge-upstream", token,
               {"branch": "master"})
    print("[1] merge-upstream:", sync.get("merge_type", sync))

    # 2. Fresh master head + tree
    ref = api("GET", f"https://api.github.com/repos/{FORK}/git/ref/heads/master", token)
    head = ref["object"]["sha"]
    commit = api("GET", f"https://api.github.com/repos/{FORK}/git/commits/{head}", token)
    base_tree = commit["tree"]["sha"]
    print(f"[2] fresh master: {head[:12]} tree {base_tree[:12]}")

    # 3. Blobs (content-addressed; same content -> same sha as before)
    entries = []
    for fname, rel_dir in BLOB_FILES:
        content = open(f"{LOCAL_DIR}/{fname}", "rb").read()
        blob = api("POST", f"https://api.github.com/repos/{FORK}/git/blobs", token,
                   {"content": content.decode(), "encoding": "utf-8"})
        if "sha" not in blob:
            print("blob FAIL", fname, blob); return 1
        entries.append({"path": rel_dir + fname, "mode": "100644",
                        "type": "blob", "sha": blob["sha"]})
        print(f"[3] blob {fname}: {blob['sha'][:12]}")

    # 4. Tree on top of fresh master tree
    tree = api("POST", f"https://api.github.com/repos/{FORK}/git/trees", token,
               {"base_tree": base_tree, "tree": entries})
    print(f"[4] tree: {tree['sha'][:12]}")

    # 5. Commit + force-move the branch (old parent differs — safe, branch is ours)
    new_commit = api("POST", f"https://api.github.com/repos/{FORK}/git/commits", token,
                     {"message": "Add Project1Rebirth.LRed version 1.4.5",
                      "tree": tree["sha"], "parents": [head]})
    upd = api("PATCH", f"https://api.github.com/repos/{FORK}/git/refs/heads/{BRANCH}",
              token, {"sha": new_commit["sha"], "force": True})
    print(f"[5] branch {BRANCH} -> {new_commit['sha'][:12]}",
          "(ok)" if "object" in upd else upd)

    # 6. Verify compare now: ahead, 3 files, not diverged
    cmp = api("GET", f"https://api.github.com/repos/{UPSTREAM}/compare/"
              f"master...project1rebirth:{BRANCH}", token)
    print(f"[6] compare: status={cmp.get('status')} ahead={cmp.get('ahead_by')} "
          f"files={len(cmp.get('files', []))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
