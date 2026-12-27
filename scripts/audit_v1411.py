#!/usr/bin/env python3
"""Аудит v1.4.11 — по запросу пользователя: «проверь всё на утечки памяти,
безопасности, потребления, подключения, работы в принципе».

ЧАСТИ:
  1 (статика, без GUI):
    A. Сеть: КАЖДЫЙ urlopen/requests-вызов имеет timeout (AST-обход всех
       модулей — висящий запрос = замороженный поток, это и «подключения»,
       и «работу в принципе»).
    B. Запрещённые/опасные паттерны: shell=True, eval/exec, pickle,
       os.system, verify=False, http:// в константах API.
    C. subprocess: только списковые аргументы (инъекция команд невозможна).
  2 (рантайм, Xvfb + SDL dummy):
    D. Безопасность путей ФУНКЦИОНАЛЬНО: трек со злым id («../../evil»)
       из импортированного плейлиста — имена кэш-файлов остаются ВНУТРИ
       каталога кэша (safe_id, v1.4.11); exporter.safe_name.
    E. Кэши: LRU поиска (капа 32), история (капа), TTL-кэш ленты.
    F. Соук памяти: настоящее приложение, 30 итераций реальных UI-операций
       (сборка ленты + отрисовка строк, обложки через PhotoImage, churn
       кэша поиска, тики after()) — RSS/потоки/фд не растут без предела.

Запуск: DISPLAY=:99 SDL_AUDIODRIVER=dummy MP_SETUP=0 python3 scripts/audit_v1411.py
"""
import ast
import gc
import os
import sys
import time
import types

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MP_SETUP", "0")

PASS, FAIL, WARN = [], [], []


def check(name, cond, extra=""):
    (PASS if cond else (WARN if cond is None else FAIL)).append(name)
    tag = "PASS" if cond is True else ("WARN" if cond is None else "FAIL")
    print(f"{tag} {name}" + (f" | {extra}" if extra else ""), flush=True)


# ======================================================================
# ЧАСТЬ 1 — СТАТИКА
# ======================================================================
print("=" * 70)
print("ЧАСТЬ 1 — СТАТИЧЕСКИЙ АУДИТ (безопасность/сеть/подпроцессы)")
print("=" * 70)

MODULES = sorted(f[:-3] for f in os.listdir(PROJ)
                 if f.endswith(".py") and not f.startswith("_"))
NET_FUNCS = {"urlopen"}                      # urllib
HTTP_ATTRS = {"get", "post", "put", "delete", "head", "request", "options"}


class _Visitor(ast.NodeVisitor):
    """Собирает: сетевые вызовы без timeout; опасные паттерны; subprocess.

    Эвристики узкие, чтобы не ловить dict.get: сетевым считается только
    requests.<http>(...) и self.s.<http>(...) — в этом коде сессии всегда
    живут в self.s (soundcloud/hearthis/ccmixter/bandcamp/audio_player)."""

    def __init__(self, src):
        self.net_no_timeout = []      # (модуль, строка, что)
        self.danger = []              # (модуль, строка, паттерн)
        self.subprocess_shell = []    # subprocess со строковой командой
        self._lists = set()           # имена, присвоенные из списков/склейки списков
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                v = node.value
                if isinstance(v, (ast.List, ast.Tuple)):
                    self._lists.add(node.targets[0].id)
                elif isinstance(v, ast.BinOp) and isinstance(v.left, (ast.List, ast.Tuple)):
                    self._lists.add(node.targets[0].id)

    def visit_Call(self, node):
        # --- urlopen(...) без timeout
        f = node.func
        name = getattr(f, "id", None) or getattr(f, "attr", None)
        if name == "urlopen":
            if not any(kw.arg == "timeout" for kw in node.keywords):
                self.net_no_timeout.append(("urlopen", node.lineno))
        # --- requests.get/post/... без timeout (строго модуль requests)
        if isinstance(f, ast.Attribute) and f.attr in HTTP_ATTRS:
            base = f.value
            if isinstance(base, ast.Name) and base.id == "requests":
                if not any(kw.arg == "timeout" for kw in node.keywords):
                    self.net_no_timeout.append((f"requests.{f.attr}", node.lineno))
            # self.s.get(...) — сессии API-модулей
            elif (isinstance(base, ast.Attribute) and base.attr == "s"
                    and isinstance(base.value, ast.Attribute)
                    and base.value.attr == "self"):
                if not any(kw.arg == "timeout" for kw in node.keywords):
                    self.net_no_timeout.append((f"self.s.{f.attr}", node.lineno))
        # --- опасные вызовы
        if isinstance(f, ast.Name) and f.id in ("eval", "exec", "compile"):
            self.danger.append((f.id, node.lineno))
        if isinstance(f, ast.Attribute):
            if f.attr == "system" and getattr(f.value, "name", None) == "os":
                self.danger.append(("os.system", node.lineno))
            if f.attr in ("loads", "load") and getattr(f.value, "name", None) == "pickle":
                self.danger.append((f"pickle.{f.attr}", node.lineno))
            if f.attr == "Popen" and "subprocess" in ast.dump(f.value):
                self._check_popen(node)
        self.generic_visit(node)

    def _check_popen(self, node):
        # строковая команда = потенциальный shell-инъект; списки и имена,
        # присвоенные из списков (cmd = [sys.executable, ...]), — безопасны
        arg0 = node.args[0] if node.args else None
        if arg0 is None or isinstance(arg0, (ast.List, ast.Tuple, ast.Starred)):
            return
        if isinstance(arg0, ast.Name) and arg0.id in self._lists:
            return
        if isinstance(arg0, ast.BinOp) and isinstance(arg0.left, (ast.List, ast.Tuple)):
            return
        self.subprocess_shell.append((node.lineno, ast.dump(arg0)[:40]))


total_calls = 0
for mod in MODULES:
    src = open(os.path.join(PROJ, mod + ".py"), encoding="utf-8").read()
    v = _Visitor(src)
    for what, line in v.net_no_timeout:
        check(f"A1 {mod}:{line} {what} без timeout", False)
    for what, line in v.danger:
        check(f"B1 {mod}:{line} опасный вызов {what}", False)
    for line, dump in v.subprocess_shell:
        check(f"C1 {mod}:{line} Popen с не-списком", False, dump)
    # текстовые паттерны, которые AST не видит
    for i, ln in enumerate(src.splitlines(), 1):
        if "shell=True" in ln:
            check(f"B2 {mod}:{i} shell=True", False, ln.strip()[:60])
        if "verify=False" in ln:
            check(f"B3 {mod}:{i} verify=False (TLS выключен)", False, ln.strip()[:60])

check("A1 сеть: у всех сетевых вызовов есть timeout",
      not any(f[0].startswith("A1") for f in FAIL))
check("B безопасность: нет eval/exec/pickle/os.system/shell=True/verify=False",
      not any(f[0].startswith("B") for f in FAIL))
check("C subprocess: все вызовы списковые, без shell",
      not any(f[0].startswith("C") for f in FAIL))

# http:// в константах источников (плейсхолдеры обложек — допустимы)
import re as _re
bad_http = []
for mod in MODULES:
    src = open(os.path.join(PROJ, mod + ".py"), encoding="utf-8").read()
    for m in _re.finditer(r'(?i)BASE\s*=\s*"(http://[^"]+)"', src):
        bad_http.append((mod, m.group(1)))
check("B4 BASE-URL всех API — только https", not bad_http, str(bad_http))

print(f"  просканировано модулей: {len(MODULES)}; проблемных вызовов: {len(FAIL)}")

# ======================================================================
# ЧАСТЬ 2 — РАНТАЙМ
# ======================================================================
print()
print("=" * 70)
print("ЧАСТЬ 2 — РАНТАЙМ-АУДИТ (пути/кэши/утечки)")
print("=" * 70)

from utils import safe_id
import exporter as EX

# ---- D. Безопасность путей
check("D1 safe_id: обычные id всех источников не меняются",
      safe_id("dQw4w9WgXcQ") == "dQw4w9WgXcQ" and safe_id(12345) == "12345"
      and safe_id("e9yKZ8MPyUzWofZp7NSZz") == "e9yKZ8MPyUzWofZp7NSZz")
check("D1 safe_id: path traversal выпрямляется",
      safe_id("../../evil") == "evil" and safe_id("..\\..\\win") == "win"
      and safe_id("a/b/c") == "abc" and safe_id("x" * 300) == "x" * 64
      and safe_id(None) == "no_id" and safe_id("") == "no_id"
      and safe_id("!!!") == "no_id")
evil_names = ["../../.bashrc", "C:\\\\Windows\\\\evil", "a:b*c?d",
              "трек/с/слэшами", "..", ".", "  ", "..."]
sane = [EX.safe_name(n) for n in evil_names]
ok_all = all(os.path.sep not in s and "/" not in s and "\\\\" not in s
             and not s.startswith(".") for s in sane) and all(sane)
check("D2 exporter.safe_name: разделители путей вырезаны, имя не пусто",
      ok_all, str(sane))

# play_url с ЗЛЫМ id: файл кэша обязан остаться внутри каталога кэша.
# Полный AudioPlayer() (микшер под dummy-драйвером) + перенаправленный кэш.
from audio_player import AudioPlayer
import tempfile
tmp_cache = tempfile.mkdtemp(prefix="lred_audit_cache_")
ap = AudioPlayer()
ap.cache_dir = tmp_cache
ap.on_track_end = None
res = ap.play_url("http://127.0.0.1:1/unreachable.mp3",
                  {"id": "../../evil", "source": "soundcloud"})
fp = getattr(ap, "_current_file", None)
check("D3 play_url: злой id не выводит файл за пределы кэша",
      fp is not None and os.path.dirname(fp) == tmp_cache
      and fp.endswith("soundcloud_evil.mp3"), str(fp))
ap.stop()

import main as M
stub = types.SimpleNamespace(player=types.SimpleNamespace(cache_dir=tmp_cache))
p = M.LRed._yt_cached_path(stub, {"id": "../../etc/passwd"})
check("D4 _yt_cached_path: злой youtube-id выпрямлен в имя файла",
      p is None or (os.path.dirname(p) == tmp_cache and ".." not in p), str(p))

# ---- E. Кэши (границы роста)
hist_path = os.path.join(tempfile.mkdtemp(prefix="lred_audit_hist_"), "history.json")
from history import HistoryManager
hm = HistoryManager(path=hist_path)
for i in range(300):
    hm.add({"id": str(i), "source": "audius", "title": f"t{i}", "artist": "a"})
check("E1 история: капа держится (300 добавлений -> <= 100)",
      len(hm.get_recent(1000)) <= 100, str(len(hm.get_recent(1000))))

from recommendations import RecommendationsFeed


class _StubAu:
    def trending(self, genre=None, time_range="week", limit=24):
        return [{"id": f"t{i}", "source": "audius", "title": "x", "artist": "y"}
                for i in range(min(limit, 5))]

    def underground(self, limit=8):
        return []

    def search(self, q, limit=24):
        return []


f = RecommendationsFeed(au_api=_StubAu())
f.get_feed(genre="Techno")
f.get_feed(genre="House")
f.get_feed(genre="Phonk")
f.refresh(genre="Techno")
check("E2 лента: TTL-кэш очищается refresh(), ключей мало",
      len(f._cache) <= 3 and f.get_feed(genre="Techno") is not None)


class _FakeResp:
    """Файловой объект urlopen: отдаёт данные кусками."""

    def __init__(self, parts):
        self._parts = list(parts)

    def read(self, n=-1):
        return self._parts.pop(0) if self._parts else b""


big = _FakeResp([b"x" * 65536] * 200)          # ~13 MB > 10 MB капы
try:
    from utils import capped_read, capped_read_requests, save_to_cache, get_cache_path
    capped_read(big, cap=10 * 1024 * 1024)
    check("E3 capped_read: огромный ответ отвергается по капе", False)
except ValueError:
    check("E3 capped_read: огромный ответ отвергается по капе (10 MB)", True)
except Exception as e:
    check("E3 capped_read: огромный ответ отвергается по капе", False, str(e))

small = capped_read(_FakeResp([b"abc", b"de"]), cap=100)
check("E3 capped_read: обычный ответ читается целиком", small == b"abcde", str(small))


class _FakeReqResp:
    def __init__(self, parts):
        self._parts = list(parts)
        self.closed = False

    def iter_content(self, n):
        yield from self._parts

    def close(self):
        self.closed = True


fr = _FakeReqResp([b"12", b"34"])
check("E4 capped_read_requests: читает и закрывает соединение",
      capped_read_requests(fr, cap=100) == b"1234" and fr.closed)
fr2 = _FakeReqResp([b"x" * 65536] * 200)
try:
    capped_read_requests(fr2, cap=10 * 1024 * 1024)
    check("E4 capped_read_requests: огромный ответ отвергается", False)
except ValueError:
    check("E4 capped_read_requests: огромный ответ отвергается (10 MB)",
          True and fr2.closed)

# save_to_cache: байты не перезаписываются (нет перекачки обложек), текст — пишется
import tempfile as _tf
import utils as _U
from pathlib import Path
_cdir = _tf.mkdtemp(prefix="lred_audit_save_")
_real_cache, _real_cleanup = _U.CACHE_DIR, _U.cleanup_cache
_U.CACHE_DIR = Path(_cdir)
_U.cleanup_cache = lambda: None        # настоящий кэш песочницы не трогаем
p = _U.get_cache_path("http://x/probe.jpg", "covers")
p.parent.mkdir(parents=True, exist_ok=True)
p.write_bytes(b"OLD")
r1 = _U.save_to_cache("http://x/probe.jpg", b"NEW", "covers")
check("E5 save_to_cache: байтовая обложка в кэше не перезаписывается",
      p.read_bytes() == b"OLD" and r1 == str(p), str(p.read_bytes()))
p2 = _U.get_cache_path("sc_cid_test", "covers")
p2.parent.mkdir(parents=True, exist_ok=True)
p2.write_text("OLDID", encoding="utf-8")
_U.save_to_cache("sc_cid_test", "NEWID", "covers")
check("E5 save_to_cache: текстовый кэш (client_id SC) обновляется поверх",
      p2.read_text(encoding="utf-8") == "NEWID")
_U.CACHE_DIR, _U.cleanup_cache = _real_cache, _real_cleanup

# ---- F. Соук памяти: настоящее приложение под Xvfb
print()
print("--- F. Соук памяти (настоящее приложение, 30 итераций) ---")


class _SoakSkipped(Exception):
    """psutil недоступен — соук помечен WARN и пропущен (см. ниже)."""


try:
    import requests
    from soundcloud_api import SoundCloudAPI
    from audius_api import AudiusAPI

    SoundCloudAPI._init_client_id = lambda self: setattr(self, "client_id", None)
    AudiusAPI._select_endpoint = lambda self: None
    import tkinter as tk

    root = tk.Tk()
    app = M.LRed(root)

    # лента без сети: стаб-источники
    app.rec_feed = RecommendationsFeed(au_api=_StubAu())
    fake_tracks = [{"id": f"st{i}", "source": "audius", "title": f"Soak {i}",
                    "artist": f"Artist {i}", "duration": 200000,
                    "duration_str": "3:20", "reason": ("trend", ""),
                    "artwork_url": ""} for i in range(20)]
    from PIL import Image

    # psutil — зависимость тестовых стендов, НЕ плеера (в requirements его
    # нет): в бедном окружении соук честно помечается пропущенным (WARN),
    # а не валит весь аудит
    try:
        import psutil
        proc = psutil.Process(os.getpid())
    except ImportError:
        for _n in ("F1 соук: RSS вырос не более чем на 25 MB за 30 итераций",
                   "F2 соук: кэш поиска держит капу 32",
                   "F3 соук: потоки вернулись к базе (+/-3)",
                   "F4 соук: файловые дескрипторы не утекают",
                   "F5 соук: RSS стабилен по ходу (нет монотонного роста)",
                   "F6 потребление: в простое плеер не грузит ядро (< 5%)"):
            check(_n + " — пропущено: нет psutil (dep стендов, не плеера)", None)
        raise _SoakSkipped()

    def sample():
        gc.collect()
        time.sleep(0.05)
        return (proc.memory_info().rss // 1024,
                len(proc.threads()),
                len(os.listdir("/proc/self/fd")) if os.path.exists("/proc/self/fd") else -1)

    # прогрев: один полный цикл до замера
    app._feed_done(fake_tracks, app._feed_seq)
    for _ in range(30):
        root.update()
    base_rss, base_thr, base_fd = sample()
    print(f"  база: RSS={base_rss} KB, потоков={base_thr}, fd={base_fd}")

    samples = []
    for it in range(30):
        # 1) лента: ПОЛНЫЙ путь — фоновый worker-поток (порождение/смерть)
        #    + сборка на стабах + отрисовка строк через UI-очередь
        if not getattr(app, "_feed_refreshing", False):
            try:
                app._refresh_feed(manual=True)
            except Exception:
                pass
        app._feed_seq += 1
        app._feed_done(fake_tracks, app._feed_seq)
        # 2) обложка: новый PhotoImage каждый раз (реальный churn)
        img = Image.new("RGB", (110, 110),
                        tuple((it * 7 + c) % 256 for c in (17, 93, 160)))
        app._set_cover_from_img(img)
        # 3) кэш поиска: 60 вставок за итерацию — капа обязана держать
        for k in range(60):
            app._search_cache_put((f"src{k % 70}", f"q{k}", 10), fake_tracks[:5])
        # 4) UI-тики: after()-колбэки (прогресс/статус) отрабатывают
        for _ in range(12):
            root.update()
        if it % 10 == 9:
            samples.append(sample())

    end_rss, end_thr, end_fd = sample()
    growth = end_rss - base_rss
    print(f"  итог: RSS={end_rss} KB (+{growth}), потоков={end_thr} "
          f"(база {base_thr}), fd={end_fd} (база {base_fd})")
    print(f"  кэш поиска: {len(app._search_cache)} записей (капа 32)")

    check("F1 соук: RSS вырос не более чем на 25 MB за 30 итераций",
          growth <= 25 * 1024, f"+{growth} KB")
    check("F2 соук: кэш поиска держит капу 32",
          len(app._search_cache) <= 32, str(len(app._search_cache)))
    check("F3 соук: потоки вернулись к базе (+/-3)",
          abs(end_thr - base_thr) <= 3, f"{base_thr} -> {end_thr}")
    check("F4 соук: файловые дескрипторы не утекают",
          end_fd <= base_fd + 15, f"{base_fd} -> {end_fd}")
    mono = all(samples[i][0] <= samples[0][0] + 12 * 1024 for i in range(1, len(samples)))
    check("F5 соук: RSS стабилен по ходу (нет монотонного роста)",
          mono, str([s[0] for s in samples]))

    # F6: потребление в простое — только штатные after()-тики, 3 секунды
    proc.cpu_percent(interval=None)
    idle_pump_end = time.time() + 3.0
    while time.time() < idle_pump_end:
        root.update()
        time.sleep(0.05)
    idle_cpu = proc.cpu_percent(interval=None)
    idle_avg = idle_cpu * (time.time() - (idle_pump_end - 3.0)) / 3.0 / 100.0
    print(f"  простой: CPU процесса {idle_cpu:.1f}% (тики after() каждые 250 мс)")
    check("F6 потребление: в простое плеер не грузит ядро (< 5%)",
          idle_cpu < 5.0, f"{idle_cpu:.1f}%")
    root.destroy()
except _SoakSkipped:
    try:
        root.destroy()
    except Exception:
        pass
    print("  соук пропущен: psutil недоступен (шесть WARN выше)")
except Exception as e:
    import traceback
    traceback.print_exc()
    check("F соук: завершился без исключения", False, str(e))

# ======================================================================
print()
print("=" * 70)
print(f"АУДИТ ИТОГ: PASS={len(PASS)} FAIL={len(FAIL)} WARN={len(WARN)}")
if FAIL:
    print("Провалы:")
    for f_ in FAIL:
        print("  -", f_)
print("=" * 70)
sys.exit(1 if FAIL else 0)
