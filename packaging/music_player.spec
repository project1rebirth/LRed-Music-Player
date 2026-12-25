# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec: переносимые сборки LRed (LowRamed Music Player) — v1.3.37.

Один spec на все ОС (ветка по sys.platform):
- Windows/Linux: dist/LRed/ — портативная папка (exe + _internal), zip/tar.gz;
- macOS: dist/LRed.app — бандл с BUNDLE, зипуется ditto (сохраняет symlinks).
Запуск: pyinstaller --noconfirm --clean packaging/music_player.spec
config.json / player.log / cache/ — рядом с exe (Windows/Linux, utils.APP_DIR)
или ~/Library/Application Support/LRed (macOS).
ffmpeg берётся из imageio-ffmpeg (уже в requirements.txt, пин 0.6.0 — wheels
под win64/win32/linux-x64/linux-arm64/mac-x64/mac-arm64) — отдельные
бинарники скачивать не нужно. yt-dlp собирается целиком (collect_all),
воркер поиска/скачивания живёт в том же бинаре через флаг --yt-worker.

v1.4.8: yt-dlp-ejs (External JS — без него у yt-dlp нет JS-челлендж-провайдеров
и YouTube ловит бот-стену) собирается collect_all'ом; рантайм qjs
(quickjs-ng, статически слинкован, ~2 MB) кладётся в packaging/qjs/ шагом
в release_exe.yml (имя файла зависит от платформы: qjs / qjs.exe) и идёт
в binaries — воркер находит его через sys._MEIPASS (см. yt_worker._qjs_path).
"""
import os
import platform
import sys
from PyInstaller.utils.hooks import collect_all, collect_submodules

HERE = SPECPATH                     # каталог этого spec-файла (задаёт PyInstaller)
ROOT = os.path.dirname(HERE)        # корень репозитория
APP = os.path.join(ROOT, "music_player")

datas, binaries, hiddenimports = [], [], []
for _pkg in ("yt_dlp", "yt_dlp_ejs", "imageio_ffmpeg"):
    _d, _b, _h = collect_all(_pkg)
    datas += _d
    binaries += _b
    hiddenimports += _h

# v1.4.8: qjs (quickjs-ng) — JS-рантайм для yt-dlp. release_exe.yml скачивает
# бинарник под платформу в packaging/qjs/ ДО pyinstaller. Нет файла (локальная
# сборка без подготовки) — предупредим и соберём без него: YouTube-скачивание
# деградирует до урезанного набора клиентов, но не падает.
_qjs_name = "qjs.exe" if sys.platform == "win32" else "qjs"
_qjs = os.path.join(ROOT, "packaging", "qjs", _qjs_name)
if os.path.exists(_qjs):
    binaries.append((_qjs, "."))
else:
    print("WARNING: packaging/qjs/%s не найден — сборка БЕЗ JS-рантайма "
          "(YouTube-скачивание может упираться в бот-стену)" % _qjs_name)

# PIL._tkinter_finder: ImageTk.PhotoImage импортирует его ЛЕНИВО (внутри
# метода) — Analysis его не видит, в замороженной сборке обложки падали
# в "No module named 'PIL._tkinter_finder'" и рисовалась заглушка (v1.3.35
# и раньше на Windows тоже). ImageTk идёт в паре с ним.
# mutagen (v1.4.0): теги+обложки «Сохранить на диск» — импортируется
# в exporter.py в try/except, подстраховка hiddenimports от потери части.
hiddenimports += ["PIL.ImageTk", "PIL._tkinter_finder",
                  # v1.4.10: альтернативные бэкенды скачивания YouTube
                  # (Cobalt/Invidious/Piped). Импорт живёт внутри метода
                  # youtube_api._try_alt_download — Analysis его видит, но
                  # после истории с PIL._tkinter_finder подстраховываемся.
                  "yt_alt_api",
                  "mutagen", "mutagen.id3", "mutagen.flac", "mutagen.oggvorbis"]

# pynput (глобальные медиа-хоткеи): бэкенд выбирается importlib'ом в
# pynput._util.backend() — '._win32' на Windows / '._xorg' на Linux, статический
# анализ этот импорт НЕ видит. В замороженной сборке from pynput import
# keyboard падал с ImportError и _init_hotkeys молча отключал хоткеи — все
# релизы до 1.3.37 (баг «хоткеи не работают» в exe). Фикс — бэкенды в
# hiddenimports. python-xlib на Linux сам грузит ext/keysymdef/connect через
# __import__ — тащим пакет целиком (pure python, ~1 MB).
if sys.platform == "win32":
    hiddenimports += ["pynput.keyboard._win32", "pynput.mouse._win32",
                      "pynput._util.win32"]
elif sys.platform.startswith("linux"):
    hiddenimports += ["pynput.keyboard._xorg", "pynput.mouse._xorg",
                      "pynput._util.xorg"]
    hiddenimports += collect_submodules("Xlib")

EXCLUDES = [
    "matplotlib", "numpy", "IPython", "pytest",
    "PyQt5", "PyQt6", "PySide2", "PySide6", "scipy", "pandas",
    # PIL._avif — 7.9 MB (libavif+dav1d+aom внутри pyd): плеер грузит только
    # jpg/png/webp обложки, AVIF-декодер в сборку не тащим. Pillow сканирует
    # кодеки молча (ImportError -> AVIF просто не поддерживается).
    "PIL._avif",
]
if sys.platform == "darwin":
    # pystray (трей) и pynput (медиа-хоткеи) на macOS тянут pyobjc — десятки MB
    # и запрос разрешения Accessibility при первом запуске. Оба импорта в
    # main.py обёрнуты try/except ImportError — фича тихо отключается.
    EXCLUDES += ["pystray", "pynput"]

a = Analysis(
    [os.path.join(APP, "main.py")],
    pathex=[APP],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LRed",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,      # GUI-приложение: консольное окно не нужно, лог — в player.log
    disable_windowed_traceback=False,
)

if sys.platform == "darwin":
    # .app-бандл для macOS (arm64 на macos-15 или x86_64 на macos-15-intel):
    # unsigned — Gatekeeper требует правый клик -> Open или xattr -cr LRed.app
    _min_mac = "11.0" if platform.machine() == "arm64" else "10.15"
    bundle = BUNDLE(
        exe,
        a.binaries,
        a.datas,
        name="LRed.app",
        info_plist={
            "CFBundleName": "LRed",
            "CFBundleDisplayName": "LRed",
            "CFBundleIdentifier": "com.project1rebirth.lred",
            "CFBundleShortVersionString": "1.4.1",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": _min_mac,
        },
    )
else:
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name="LRed",
    )
