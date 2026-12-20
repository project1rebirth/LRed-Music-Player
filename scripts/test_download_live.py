"""Живой тест скачивания v1.4.8 (проверка «не качает»): полный путь плеера.

YouTubeAPI.download_track -> воркер (yt-dlp 2026.12.12 + yt-dlp-ejs 0.9.0
+ JS-рантайм из PATH) -> клиент-цепочка default/ios/android/tv -> MP3.
Цель — короткое видео; после теста файл удаляется.
"""
import os
import sys
import time

sys.path.insert(0, "/home/z/my-project/music_player")
os.environ.setdefault("MP_SETUP", "0")

from youtube_api import YouTubeAPI

OUT = "/tmp/dl_test"


def pick_candidates(n=3):
    """Живые короткие треки YTM-поиска: несколько кандидатов на случай
    недоступного видео (BaW_jenozKc удалён YouTube — проверено)."""
    api = YouTubeAPI()
    tr = api.search("daft punk one more time", limit=10)
    out = []
    for t in tr:
        dur = str(t.get("duration_str") or "0:00")
        if dur == "0:00":
            continue
        mm = int(dur.split(":")[0])
        if mm <= 6:
            out.append((t["url"], f"{t['artist']} | {t['title'][:40]} | {dur}"))
    return out[:n]


candidates = pick_candidates()
if not candidates:
    print("НЕТ КАНДИДАТОВ — поиск пуст?")
    sys.exit(2)

api = YouTubeAPI()
print("=" * 60)
path = None
for url, label in candidates:
    print("скачиваем:", label)
    print("   ", url)
    t0 = time.time()
    path = api.download_track(url, OUT + ".mp3", progress_callback=None,
                              cancel_check=None, allow_explicit=False)
    dt = time.time() - t0
    print(f"   -> {path!r} за {dt:.1f}s | last_fail_kind={api.last_fail_kind!r}")
    if path and os.path.exists(path):
        break
    print("   кандидат не скачался — пробуем следующий")
print("=" * 60)
print(f"результат: {path!r} за {dt:.1f}s | last_fail_kind={api.last_fail_kind!r}")
if path and os.path.exists(path):
    size = os.path.getsize(path)
    print(f"файл: {size:,} байт ({size / 1024 / 1024:.2f} MB)")
    ok = size >= 100 * 1024
    os.remove(path)
    print("VERDICT:", "DOWNLOAD OK" if ok else "FILE TOO SMALL")
    sys.exit(0 if ok else 1)
print("VERDICT: DOWNLOAD FAILED")
sys.exit(1)
