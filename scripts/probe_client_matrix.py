"""Матрица player_client yt-dlp из текущей сети: кто проходит бот-стену?
--simulate: дойдём ли до списка форматов (не качаем)."""
import subprocess
import sys

URL = sys.argv[1] if len(sys.argv) > 1 else "https://www.youtube.com/watch?v=n6RTF4OPzf8"
CLIENTS = ["default", "web_safari", "mweb", "tv_simply", "tv_embedded",
           "web_embedded", "android_vr", "android_music", "web_music",
           "ios", "visionos", "web", "web_creator"]

for c in CLIENTS:
    p = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--simulate", "--no-warnings",
         "--flat-playlist", "-f", "bestaudio/best",
         "--extractor-args", f"youtube:player_client={c}", URL],
        capture_output=True, text=True, timeout=90,
    )
    out = (p.stdout or "").strip()
    err = (p.stderr or "").strip().splitlines()
    first_err = err[0] if err else ""
    wall = "not a bot" in (p.stderr or "").lower()
    verdict = "BOT WALL" if wall else ("OK" if p.returncode == 0 else "FAIL")
    print(f"{c:15s} rc={p.returncode} {verdict:9s} | {first_err[:90] or out[:60]}")
