"""Живая проба v1.4.10 в песочнице: реальный GitHub API -> скачивание
yt-dlp_linux -> sha256 -> CLI-команды воркера на настоящем бинарнике."""
import os
import sys
import json
import time
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "music_player"))
os.chdir(os.path.join(ROOT, "music_player"))

TMP = tempfile.mkdtemp(prefix="mp_live_")
os.environ["MP_YTDLP_RUNTIME_DIR"] = TMP

import ytdlp_runtime as rt
import yt_worker

rel = rt.latest_release()
print("latest_release:", json.dumps({k: (v[:72] + "..." if k == "url" else v)
                                     for k, v in (rel or {}).items()}, ensure_ascii=True))
assert rel and rel.get("version"), "GitHub API недоступен"

t0 = time.time()
prog = {"t": 0.0, "last": (0, 0)}


def _prog(done, total):
    if time.time() - prog["t"] > 2.0 or done == total:
        prog["t"] = time.time()
        prog["last"] = (done, total)
        print(f"  ... {done / 1e6:5.1f} / {(total or 0) / 1e6:.1f} MB")


info = rt.download(progress_cb=_prog)
dt = time.time() - t0
print(f"скачано: v{info['version']} {info['size'] / 1e6:.1f} MB за {dt:.1f} c "
      f"(~{info['size'] / 1e6 / max(dt, 0.1):.1f} MB/s), sha256 ок")

print("\nмаршрутизация: в песочнице bundled == latest, поэтому воркер честно берёт "
      "встроенный модуль. Для проверки CLI-пламбинга имитируем более свежий маркер:")
rt._write_marker(dict(info, version="2099.01.01"))
yt_worker._RUNTIME_CACHE["checked"] = False
yt_worker._RUNTIME_CACHE["bin"] = None

res = yt_worker.run_params({"cmd": "version"})
print("worker version cmd:", json.dumps(res, ensure_ascii=True))
assert res.get("engine") == "runtime-cli", "воркер не переключился на runtime-бинарник"
assert res.get("version") == info["version"], \
    f"--version вернул {res.get('version')!r}, а не {info['version']!r}"

rt._write_marker(dict(info, version=info["version"]))  # вернуть честный маркер

print("\nпроба реального поиска через CLI (из ДЦ ожидаем бот-стену — "
      "это НЕ проблема пламбинга, а свойство сети):")
t0 = time.time()
res = yt_worker.run_params({"cmd": "search", "query": "daft punk", "limit": 3})
dt = time.time() - t0
tr = res.get("tracks") or []
print(f"search: status={res.get('status')} backend={res.get('backend')} "
      f"tracks={len(tr)} за {dt:.1f} c web_err={str(res.get('web_err'))[:90]}")
for t in tr[:3]:
    print(f"  - {t.get('title')[:40]} | {t.get('artist')} | {t.get('duration_str')}")

print("\nLIVE OK")
