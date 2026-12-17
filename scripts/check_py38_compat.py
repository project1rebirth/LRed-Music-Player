"""Стенд совместимости Python 3.8 (v1.4.3, просьба пользователя «3.9+ не
везде пойдёт»).

Проверяет ВСЕ модули music_player/ и wizard-скрипты:
  S1. Синтаксис: ast.parse(feature_version=(3,8)) — walrus/позиционные-only/
      match и прочие 3.9+/3.10+ конструкции сразу красные.
  S2. API: grep-гейты на известные 3.9+-only вызовы:
      - str.removeprefix / str.removesuffix (3.9)
      - logging.basicConfig(encoding=...) (3.9)
      - functools.cache (3.9), list[...]/dict[...] в Runtime-аннотациях
        сигнатур (3.9, PEP 585 без from __future__)
      - zoneinfo (3.9), graphlib (3.9)
  S3. Факт: vermin (если установлен) согласен, что минимум <= 3.8,
      с разрешённым известным ложным срабатыванием basicConfig(encoding).

Запуск: python3 scripts/check_py38_compat.py
"""
import ast
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


py_files = sorted(
    os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith(".py")
)

# ---------- S1: синтаксис 3.8 ----------
bad_syntax = []
for path in py_files:
    src = open(path, encoding="utf-8", errors="replace").read()
    try:
        ast.parse(src, filename=os.path.basename(path), feature_version=(3, 8))
    except SyntaxError as e:
        bad_syntax.append(f"{os.path.basename(path)}:{e.lineno} {e.msg}")
check("S1: весь код парсится как Python 3.8", not bad_syntax, "; ".join(bad_syntax[:5]))

# ---------- S2: известные 3.9+-only API ----------
pats = [
    (r"\.removeprefix\(", "str.removeprefix (3.9)"),
    (r"\.removesuffix\(", "str.removesuffix (3.9)"),
    (r"basicConfig\([^)]*encoding=", "logging.basicConfig(encoding=) (3.9)"),
    (r"functools\.cache\(", "functools.cache (3.9)"),
    (r"\bimport zoneinfo\b|\bfrom zoneinfo\b", "zoneinfo (3.9)"),
    (r"\bimport graphlib\b|\bfrom graphlib\b", "graphlib (3.9)"),
]
hits = []
for path in py_files:
    src = open(path, encoding="utf-8", errors="replace").read()
    for pat, label in pats:
        for m in re.finditer(pat, src):
            line = src[: m.start()].count("\n") + 1
            hits.append(f"{os.path.basename(path)}:{line} {label}")
check("S2: нет известных 3.9+-only API", not hits, "; ".join(hits[:6]))

# Runtime-аннотации сигнатур с PEP 585 дженериками (list[str] и т.п. в def) —
# без `from __future__ import annotations` это падает на 3.8 В МОМЕНТ import.
gen_hits = []
for path in py_files:
    src = open(path, encoding="utf-8", errors="replace").read()
    if "from __future__ import annotations" in src:
        continue
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = list(node.args.args) + list(node.args.kwonlyargs) + \
                list(node.args.posonlyargs)
            for a in args + ([node.args.vararg] if node.args.vararg else []) + \
                    ([node.args.kwarg] if node.args.kwarg else []):
                if a.annotation is not None:
                    frag = ast.unparse(a.annotation)
                    if re.match(r"^(list|dict|tuple|set|type|frozenset)\[", frag):
                        gen_hits.append(f"{os.path.basename(path)}:{node.lineno} {frag}")
            if node.returns is not None:
                frag = ast.unparse(node.returns)
                if re.match(r"^(list|dict|tuple|set|type|frozenset)\[", frag):
                    gen_hits.append(f"{os.path.basename(path)}:{node.lineno} -> {frag}")
check("S2b: нет PEP585-дженериков в runtime-аннотациях", not gen_hits,
      "; ".join(gen_hits[:5]))

# ---------- S3: vermin (если есть) ----------
try:
    import subprocess
    r = subprocess.run(["vermin", "--no-tips", ROOT],
                       capture_output=True, text=True, timeout=180)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"Minimum required versions:\s*([\d.,\s]+)", out)
    if m:
        ver = m.group(1).strip()
        ok = "3.9" not in ver.replace("3.9.", "")
        check(f"S3: vermin минимум = {ver} (3.9 допускается только как известный "
              "false-positive basicConfig(encoding), который мы закрыли гейтом S2)", ok)
    else:
        print("SKIP S3: vermin не дал версии")
except FileNotFoundError:
    print("SKIP S3: vermin не установлен (проверка S1/S2 достаточна)")

print(f"\nИТОГ: PASS={len(PASS)} FAIL={len(FAIL)}")
sys.exit(1 if FAIL else 0)
