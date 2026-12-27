"""Юнит: ui_family() — Windows-ветка (Segoe UI найден), fallback-ветка (пустой
список) и выбор пользователя (v1.4.12: config.ui.font -> set_user_font)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player"))
import tkinter as tk
import tkinter.font as tkfont
import icons as IC

root = tk.Tk()


def reset_state():
    # v1.4.12: кэши разделились — текущее семейство, автоподбор и выбор юзера
    IC._UI_FAMILY = None
    IC._AUTO_FAMILY = None
    IC._USER_FAMILY = None


# Ветка 1: имитация Windows (families содержит Segoe UI)
orig = tkfont.families
tkfont.families = lambda root=None: ("Segoe UI", "Segoe UI Emoji", "Arial")
reset_state()
r1 = IC.ui_family(root)
print("Windows-ветка:", r1, "->", "OK" if r1 == "Segoe UI" else "FAIL")

# Ветка 2: система без Segoe UI — берём Noto Sans / DejaVu Sans
tkfont.families = lambda root=None: ("Noto Sans", "DejaVu Sans", "Courier")
reset_state()
r2 = IC.ui_family(root)
print("Linux-ветка:  ", r2, "->", "OK" if r2 == "Noto Sans" else "FAIL")

# Ветка 3: вообще без семей — не падаем
tkfont.families = lambda root=None: ()
reset_state()
r3 = IC.ui_family(root)
print("Пустая ветка: ", r3, "->", "OK" if r3 == "TkDefaultFont" else "FAIL")

# Ветка 4: выбор пользователя перекрывает автоподбор (v1.4.12)
tkfont.families = lambda root=None: ("Segoe UI", "Noto Sans", "DejaVu Sans")
reset_state()
ok4 = IC.set_user_font("DejaVu Sans", root)
r4 = IC.ui_family(root)
print("Юзер-ветка:   ", r4, "->", "OK" if (ok4 and r4 == "DejaVu Sans") else "FAIL")

# Ветка 5: неизвестный выбор пользователя -> молча авто (не ломаем старт)
tkfont.families = lambda root=None: ("Segoe UI", "Noto Sans")
reset_state()
ok5 = not IC.set_user_font("Comic Sans X", root)
r5 = IC.ui_family(root)
print("Битый юзер:   ", r5, "->", "OK" if (ok5 and r5 == "Segoe UI") else "FAIL")

# Ветка 6: сброс выбора ("") возвращает автоподбор
IC.set_user_font("Noto Sans", root)
IC.apply_ui_font("", root)
r6 = IC.ui_family(root)
print("Сброс в авто: ", r6, "->", "OK" if r6 == "Segoe UI" else "FAIL")

# Ветка 7: реальная песочница — что-то вернулось и не упало
tkfont.families = orig
reset_state()
IC.apply_ui_font("", root)
r7 = IC.ui_family(root)
print("Реальная:     ", r7, "->", "OK" if r7 else "FAIL")

IC._USER_FAMILY = None
print("ИТОГ:", "PASS" if all(x for x in [r1 == "Segoe UI", r2 == "Noto Sans",
                                        r3 == "TkDefaultFont",
                                        ok4 and r4 == "DejaVu Sans",
                                        ok5 and r5 == "Segoe UI",
                                        r6 == "Segoe UI", r7]) else "FAIL")
