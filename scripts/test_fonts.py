# -*- coding: utf-8 -*-
"""v1.4.12: выбор шрифта интерфейса.
1) движок именованных шрифтов в icons.py (list/set/apply/ui_font);
2) живой предпросмотр из окна настроек (widgets перекрашиваются без рестарта);
3) Cancel откатывает, Save пишет config.ui.font, следующий старт подхватывает.
Запуск: DISPLAY=:99 python3 scripts/test_fonts.py (Xvfb)"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player"))
os.chdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player"))
os.environ["SDL_AUDIODRIVER"] = "dummy"

import tkinter as tk
import tkinter.font as tkfont
import icons as I
import main as M

_CFG = os.path.join(os.path.dirname(M.__file__), "config.json")
_CFG_BAK = open(_CFG, "rb").read() if os.path.exists(_CFG) else None
try:
    _cur = json.loads(_CFG_BAK or b"{}")
except Exception:
    _cur = {}
_cur["lang"] = "ru"
_cur.setdefault("ui", {}).pop("font", None)  # стартуем с «Авто»
with open(_CFG, "w", encoding="utf-8") as f:
    json.dump(_cur, f, ensure_ascii=False)

root = tk.Tk()
root.withdraw()

ok = 0


def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1
    print("FONTS OK #%d: %s" % (ok, msg))


# ===== 1. list_ui_families: системный список — отсортирован, без дублей =====
fams = I.list_ui_families(root)
check(len(fams) > 0, "list_ui_families вернула %d семейств" % len(fams))
check(fams == sorted(fams, key=str.lower), "список отсортирован без учёта регистра")
check(len(fams) == len(set(fams)), "дублей нет")

# ===== 1a. «Default» (v1.4.14): вид ДО v1.4.12 — Segoe UI без валидации =====
check(I._FONT_MODE == "default", "стартовый режим шрифта — Default")
check(I.DEFAULT_FAMILY == "Segoe UI", "DEFAULT_FAMILY = Segoe UI (как было до v1.4.12)")
check(I.ui_family(root) == "Segoe UI",
      "свежий ui_family() = Segoe UI без проверки наличия (Tk подставит фолбэк сам — как раньше)")
check(I.ui_font(31).cget("family") == "Segoe UI", "ui_font(31) в Default создаётся с Segoe UI")
check(I.apply_font_choice(None, root), "apply_font_choice(None) = Default")
check(I.apply_font_choice("default", root), "apply_font_choice('default') = Default")

# авто-ссылка для сравнений (режим «Авто», v1.4.12)
auto = I._auto_family(root)
if auto == "TkDefaultFont":
    # безголовые стенды без xft/fontconfig: Tk видит только core-шрифты X11,
    # автоподбор честно падает в встроенный фолбэк (прежнее поведение ui_family)
    print("FONTS NOTE: авто-подбор = TkDefaultFont (система без DejaVu/Noto) — проверка пропущена")
else:
    check(auto in fams, "авто-подбор (%s) присутствует в системном списке" % auto)
check(I.apply_font_choice("auto", root) and I.ui_family(root) == auto,
      "режим «Авто» включается (подбор с кириллицей)")

# ===== 2. движок: неизвестное семейство отклоняется, известное применяется =====
check(not I.set_user_font("No Such Font 123", root), "set_user_font отклоняет неизвестное")
check(I._USER_FAMILY is None, "после отказа выбор пользователя пуст")
fake_before = I.ui_family(root)
check(not I.apply_ui_font("No Such Font 123", root), "apply_ui_font отклоняет неизвестное")
check(I.ui_family(root) == fake_before, "семейство не изменилось после отказа")

fam_a = "DejaVu Sans" if "DejaVu Sans" in fams else fams[0]
fam_b = next((f for f in fams if f != fam_a), None)
check(fam_b is not None, "в системе есть второе семейство для переключения: %s" % fam_b)
# авто-подбор может сам упать в fam_a (минимальные системы без Noto: CI-раннер
# даёт Tk только DejaVu) — тогда «перекрасился» неотличим от «не тронул» и
# проверка живой смены ложно валится. Для смены берём семейство, отличное от авто.
if fam_a == auto:
    fam_a, fam_b = fam_b, fam_a
    print("FONTS NOTE: авто-подбор = %s — для смены применяем %s" % (auto, fam_a))

# ===== 3. ui_font: общие именованные шрифты — один объект на ключ =====
f9 = I.ui_font(9)
check(I.ui_font(9) is f9, "ui_font(9) возвращает ОДИН и тот же объект (кэш)")
check(I.ui_font(9, "bold") is not f9, "ui_font(9, bold) — отдельный объект")
check(I.ui_font(10) is not f9, "ui_font(10) — отдельный объект")
if auto == "TkDefaultFont":
    # виртуальное имя резолвится в реальный системный дефолт — это и есть фолбэк
    print("FONTS NOTE: фолбэк резолвится в фактическое семейство %s" % f9.actual("family"))
else:
    check(f9.actual("family") == auto, "семейство кэшированного шрифта = авто-подбор")

# ===== 4. apply_ui_font: живая смена — все кэшированные шрифты перекрасились =====
_resolved_before = I.ui_font(9).actual("family")
check(I.apply_ui_font(fam_a, root), "apply_ui_font применила %s" % fam_a)
check(I.ui_family(root) == fam_a, "ui_family() теперь %s" % fam_a)
check(I.ui_font(9).cget("family") == fam_a, "ui_font(9): запрошенное семейство = %s" % fam_a)
check(I.ui_font(9, "bold").cget("family") == fam_a, "ui_font(9, bold): запрошенное = %s" % fam_a)
check(I.ui_font(9, slant="italic").cget("family") == fam_a, "ui_font(9, italic): запрошенное = %s" % fam_a)
_resolved_after = I.ui_font(9).actual("family")
if _resolved_after != fam_a:
    # core-font X11 подставляет алиас (avant garde gothic -> urw gothic l);
    # на реальных ОС resolved == requested
    print("FONTS NOTE: X11-алиас: %s -> %s" % (fam_a, _resolved_after))
check(_resolved_after != _resolved_before, "named font РЕАЛЬНО перекрасился (resolved сменился)")
new_f = I.ui_font(40)
check(new_f.cget("family") == fam_a, "новый ui_font(40) создаётся уже с новым семейством")

# виджет, созданный ДО смены, ссылается на общий именованный шрифт:
lbl_probe = tk.Label(root, text="Тест кириллицы 123", font=I.ui_font(12))
check(lbl_probe.cget("font") == str(I.ui_font(12)),
      "виджет держит общий именованный шрифт (по имени %s)" % str(I.ui_font(12)))
check(tkfont.Font(name=lbl_probe.cget("font"), root=root, exists=True).cget("family") == fam_a,
      "шрифт виджета переключён на %s — Tk перерисовал его сам" % fam_a)

# ===== 5. apply_ui_font(""): откат в авто =====
check(I.apply_ui_font("", root), "apply_ui_font('') откатывает в авто")
check(I.ui_family(root) == auto, "ui_family() снова %s" % auto)
check(I.ui_font(9).cget("family") == auto, "ui_font(9) вернулся к авто")
lbl_probe.destroy()

# ===== 5a. «Default» живьём (v1.4.14): все общие шрифты переезжают на Segoe UI =====
check(I.apply_font_choice("default", root), "apply_font_choice('default') живьём")
check(I.ui_family(root) == "Segoe UI", "ui_family = Segoe UI в режиме Default")
check(I.ui_font(9).cget("family") == "Segoe UI", "ui_font(9) ПЕРЕКРАСИЛСЯ в Segoe UI (cget)")
check(I.ui_font(40).cget("family") == "Segoe UI", "новый ui_font(40) создаётся с Segoe UI")
check(I._FONT_MODE == "default", "режим Default активен после смены")
check(I.apply_font_choice("auto", root), "вернулись в «Авто» для UI-секций")

from tkinter import ttk  # noqa: E402


def _open_settings(mp):
    mp._open_settings()
    root.update()

    def descendants(w):
        out = []
        for c in w.winfo_children():
            out.append(c)
            out.extend(descendants(c))
        return out

    auto_lbl = mp.t("set_font_auto")
    best = None
    # звуковое окно (v1.4.2) и прочие Toplevel не мешают: ищем окно,
    # где лежит именно комбобокс шрифта (первая строка — «Авто»)
    for w in root.winfo_children():
        if isinstance(w, tk.Toplevel):
            kids = descendants(w)
            cmbs = [c for c in kids if isinstance(c, ttk.Combobox)
                    and auto_lbl in list(c.cget("values"))]
            if cmbs:
                best = (w, kids, cmbs[0])
    assert best, "окно настроек с комбобоксом шрифта не найдено"
    return best


# ===== 6. чистый старт (в конфиге шрифта нет): LRed на Default, комбобокс = «Default» =====
mp = M.LRed(root)
root.update()
check(mp.ui_family == I.DEFAULT_FAMILY,
      "LRed стартовал с Default (%s — вид до v1.4.12)" % I.DEFAULT_FAMILY)
status_name = mp.status_label.cget("font")
check(status_name in (str(I.ui_font(8)), str(I.ui_font(9))),
      "статусная строка держит общий именованный шрифт")
win, kids, font_cmb = _open_settings(mp)
check(list(font_cmb.cget("values"))[0] == mp.t("set_font_default"), "первая строка комбобокса — «Default» (v1.4.14)")
check(list(font_cmb.cget("values"))[1] == mp.t("set_font_auto"), "вторая строка — «Авто»")
check(len(list(font_cmb.cget("values"))) == len(fams) + 2,
      "в списке все %d семейств + «Default» + «Авто»" % len(fams))
check(font_cmb.get() == mp.t("set_font_default"), "текущее значение — «Default» (конфиг пуст)")
hints = [w for w in kids if isinstance(w, tk.Label) and "без перезапуска" in str(w.cget("text"))]
check(len(hints) == 1, "подсказка «применяется сразу, без перезапуска» на месте")

# ===== 7. живой предпросмотр: статус-строка перекрашивается без рестарта =====
font_cmb.set(fam_a)
font_cmb.event_generate("<<ComboboxSelected>>")
root.update()
check(I.ui_family(root) == fam_a, "предпросмотр: ui_family -> %s" % fam_a)
_status_f = tkfont.Font(name=mp.status_label.cget("font"), root=root, exists=True)
check(_status_f.cget("family") == fam_a, "статусная строка ПЕРЕКРАСИЛАСЬ на %s живьём" % fam_a)

# ===== 8. Cancel: откат предпросмотра =====
font_cmb.set(fam_b)
font_cmb.event_generate("<<ComboboxSelected>>")
root.update()
check(I.ui_family(root) == fam_b, "предпросмотр второго семейства: %s" % fam_b)
cancel_btns = [w for w in kids if isinstance(w, tk.Button)
               and str(w.cget("text")) == mp.t("set_cancel")]
check(len(cancel_btns) == 1, "кнопка «Отмена» найдена")
cancel_btns[0].invoke()
root.update()
check(I.ui_family(root) == I.DEFAULT_FAMILY,
      "Cancel вернул Default (%s — то, что было до окна)" % I.DEFAULT_FAMILY)
check(M.load_config().get("ui", {}).get("font") in (None, ""), "Cancel не пишет в конфиг")

# ===== 9. Save: config.ui.font записан =====
win, kids, font_cmb = _open_settings(mp)
font_cmb.set(fam_a)
font_cmb.event_generate("<<ComboboxSelected>>")
root.update()
save_btns = [w for w in kids if isinstance(w, tk.Button)
             and str(w.cget("text")) == mp.t("set_save")]
check(len(save_btns) == 1, "кнопка «Сохранить» найдена")
save_btns[0].invoke()
root.update()
check(M.load_config().get("ui", {}).get("font") == fam_a, "config.ui.font = %s" % fam_a)

# ===== 10. рестарт: сохранённый шрифт подхватывается и показан в комбобоксе =====
mp2 = M.LRed(root)
root.update()
check(mp2.ui_family == fam_a, "новый запуск LRed стартовал с %s" % fam_a)
_status2 = tkfont.Font(name=mp2.status_label.cget("font"), root=root, exists=True)
check(_status2.cget("family") == fam_a, "статусная строка нового запуска — %s" % fam_a)
win, kids, font_cmb2 = _open_settings(mp2)
check(font_cmb2.get() == fam_a, "комбобокс показывает сохранённый шрифт после рестарта")

# «Авто» сохраняется тоже: выбор сброса -> config.font = "auto"
font_cmb2.set(mp2.t("set_font_auto"))
font_cmb2.event_generate("<<ComboboxSelected>>")
root.update()
check(I.ui_family(root) == auto, "предпросмотр «Авто» вернул автоподбор")
save2 = [w for w in kids if isinstance(w, tk.Button)
         and str(w.cget("text")) == mp2.t("set_save")][0]
save2.invoke()
root.update()
check(M.load_config().get("ui", {}).get("font") == "auto",
      "сохранение «Авто» записало \"auto\" в config.ui.font")

# «Default» сохраняется: config.font очищается — вид до v1.4.12
win3, kids3, font_cmb3 = _open_settings(mp2)
font_cmb3.set(mp2.t("set_font_default"))
font_cmb3.event_generate("<<ComboboxSelected>>")
root.update()
check(I.ui_family(root) == I.DEFAULT_FAMILY, "предпросмотр «Default» вернул Segoe UI")
save3 = [w for w in kids3 if isinstance(w, tk.Button)
         and str(w.cget("text")) == mp2.t("set_save")][0]
save3.invoke()
root.update()
check(M.load_config().get("ui", {}).get("font") in (None, ""),
      "сохранение «Default» очистило config.ui.font")
win3, kids3, font_cmb3 = _open_settings(mp2)
check(font_cmb3.get() == mp2.t("set_font_default"), "комбобокс показывает «Default» после рестарта выбора")

# рестарт с конфигом "auto": честный автоподбор подхватывается
mp2.config.setdefault("ui", {})["font"] = "auto"
M.save_config(mp2.config)   # на диск: LRed при старте читает config.json заново
mp3 = M.LRed(root)
root.update()
check(mp3.ui_family == auto, "конфиг font=\"auto\": рестарт подхватил автоподбор (%s)" % auto)

# ===== 11. статические врата: старых кортежей больше нет, ui_font импортирован =====
import io
base = os.path.dirname(M.__file__)
for name in ("main.py", "wizard.py", "lyrics.py"):
    src = io.open(os.path.join(base, name), encoding="utf-8").read()
    check("font=(self.ui_family" not in src and "font=(ui_family" not in src
          and "font=(self._family" not in src,
          "%s: старых запекающих кортежей не осталось" % name)
wiz = io.open(os.path.join(base, "wizard.py"), encoding="utf-8").read()
check("from icons import load_font, ui_family, ui_font" in wiz, "wizard.py импортирует ui_font")
lyr = io.open(os.path.join(base, "lyrics.py"), encoding="utf-8").read()
check("from icons import ui_font" in lyr, "lyrics.py импортирует ui_font")
check('ui_font(13, "bold")' in lyr, "lyrics: шрифт текущей строки — общий именованный")
main_src = io.open(os.path.join(base, "main.py"), encoding="utf-8").read()
check('"set_font_default"' in main_src and "apply_font_choice" in main_src,
      "main.py: ключ «Default» и apply_font_choice на месте (v1.4.14)")
check("set_font_mode(" in main_src, "main.py: старт с режима Default при загрузке")

root.destroy()

# вернуть исходный config.json
if _CFG_BAK is not None:
    open(_CFG, "wb").write(_CFG_BAK)
elif os.path.exists(_CFG):
    os.remove(_CFG)
print("ALL FONT TESTS PASSED (%d)" % ok)
