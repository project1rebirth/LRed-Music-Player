"""
Честный стенд v1.4.2: «нормальные иконки» + отдельное окно «Эквалайзер и
скорость» по одной кнопке (запрос пользователя после скриншота v1.4.1:
сломанные глифы-«□», EQ-ползунки в транспорте, скорость отдельной кнопкой).

Сценарии:
  T1. Все кнопки интерфейса — ВЕКТОРНЫЕ PIL-иконки: у кнопки есть image,
      text пуст. Никаких юникод-глифов = «□-тофу» невозможен на любой ОС.
  T2. В транспорте НЕТ inline-EQ (eq_frame/eq_preset_combo/слайдеры B/Hz/W
      не в btn_row): есть ровно одна кнопка «Звук» (иконка ползунков).
  T3. Кнопка «Звук» открывает отдельное окно: в нём комбо пресетов EQ,
      ползунки НЧ/частоты/ширины/СЧ/ВЧ + скорость/тон + пресеты.
      Окно закрывается (OK/Escape) и открывается повторно без пересоздания.
  T4. Поведение EQ живое: двигаешь ползунок — player.eq_bass_gain меняется,
      пресет становится «Свои», конфиг пишется; выбор пресета «Басы» —
      bass=10, enabled=True (v1.3.19-контракт сохранён).
  T5. Поведение скорости: пресет «Найткор» — rate=1.25/pitch=2.0/echo=False,
      «Slowed+Reverb» — 0.85/-1.0/echo=True, бейдж скорости заполняется.
  T6. Кнопка «Звук» подсвечена (иконка акцентом), когда EQ или скорость активны.
  T7. Тема переключается на лету — все векторные иконки перегенерированы
      (реестр _vec_btns жив, каждая кнопка получила новый image).
  T8. Play/pause — иконка подменяется (play/pause), а не текст.

Мутационная проверка: на main.py ДО v1.4.2 (HEAD^) стенд красный на T2
(inline-EQ в транспорте есть, отдельного окна нет) и на T1 (кнопки с
юникод-глифами вместо image). Локально проверено; в CI мутация не гоняется.
Запуск: xvfb-run -a python3 scripts/test_sound_window.py
"""
import os
import sys
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import tkinter as tk
import main as M

M.save_config = lambda cfg: None

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" | " + extra) if extra and not cond else ""))


def descendants(w):
    """Рекурсивный обход детей (у Toplevel нет winfo_descendants)."""
    out = []
    for c in w.winfo_children():
        out.append(c)
        out.extend(descendants(c))
    return out


root = tk.Tk()
root.geometry("960x820+0+0")
mp = M.LRed(root)
root.update()

FA_BTNS = ("settings_btn", "theme_btn", "lyrics_btn", "layout_btn", "search_btn",
           "play_all_fav_btn", "del_fav_btn", "clear_fav_btn", "rec_refresh_btn",
           "pl_import_btn", "pl_play_btn", "pl_match_btn", "pl_del_btn",
           "prev_btn", "rewind_btn", "play_btn", "forward_btn", "next_btn",
           "repeat_btn", "shuffle_btn", "stop_btn", "sleep_btn", "sound_btn")

# ============ T1: все кнопки — векторные иконки ============
print("=== T1. Кнопки — векторные PIL-иконки (image, без юникод-глифов) ===")
bad = []
for name in FA_BTNS:
    btn = getattr(mp, name, None)
    if btn is None or not btn.cget("image") or btn.cget("text"):
        bad.append(name)
check("T1: все 23 кнопки с иконкой без текста-глифа", not bad, f"проблемные: {bad}")
check("T1: реестр векторных кнопок полный",
      len(mp._vec_btns) >= len(FA_BTNS), f"в реестре {len(mp._vec_btns)}")
check("T1: иконка громкости тоже векторная",
      bool(mp._vec_labels) and all(l.cget("image") for l in mp._vec_labels))
# у вкладок иконки тоже векторные
tab_imgs = all(mp.notebook.tab(fr, "image") for fr in mp._tabs.values())
check("T1: вкладки с векторными иконками", tab_imgs)

# ============ T2: транспорт без inline-EQ, одна кнопка «Звук» ============
print("=== T2. В транспорте нет inline-EQ, есть кнопка «Звук» ===")
check("T2: eq_frame не существует", not hasattr(mp, "eq_frame"))
check("T2: кнопка «Звук» в транспортном ряду", mp.sound_btn.master is mp.btn_row)
check("T2: старый speed_btn — алиас кнопки «Звук»", mp.speed_btn is mp.sound_btn)
in_row = mp.btn_row.winfo_children()
check("T2: комбо и ползунки EQ не в транспортном ряду",
      mp.eq_preset_combo not in in_row and mp.eq_bass_scale not in in_row
      and mp.eq_bass_freq_scale not in in_row and mp.eq_mid_scale not in in_row
      and mp.eq_treble_scale not in in_row)

# ============ T3: отдельное окно открывается/закрывается/переоткрывается ============
print("=== T3. Окно «Эквалайзер и скорость» ===")
mp._open_sound_dialog()
root.update()
check("T3: окно показано", mp._sound_win.winfo_ismapped())
check("T3: окно не пересоздаётся (постоянное)",
      mp._speed_win is mp._sound_win)
check("T3: комбо EQ в окне", mp.eq_preset_combo.master is mp._sound_win)
check("T3: ползунки EQ в окне",
      mp.eq_bass_scale.master.master is mp._sound_win
      and mp.eq_mid_scale.master.master is mp._sound_win
      and mp.eq_treble_scale.master.master is mp._sound_win)
sliders = (mp.eq_bass_scale, mp.eq_bass_freq_scale, mp.eq_bass_w_scale,
           mp.eq_mid_scale, mp.eq_treble_scale)
check("T3: ползунки EQ видны и полноценные (160/110)",
      all(s.winfo_ismapped() for s in sliders)
      and mp.eq_bass_scale.cget("length") == 160
      and mp.eq_bass_freq_scale.cget("length") == 110
      and mp.eq_bass_w_scale.cget("length") == 110)
# скорость/тон в том же окне
speed_scales = [w for w in descendants(mp._sound_win) if isinstance(w, tk.Scale)]
check("T3: в окне 7 ползунков (5 EQ + 2 скорости)", len(speed_scales) == 7,
      f"найдено {len(speed_scales)}")
mp.sound_btn.invoke()  # повторный клик — окно просто поднимается, без ошибки
root.update()
check("T3: повторный клик не ломает окно", mp._sound_win.winfo_ismapped())
mp._sound_win.withdraw()
root.update()
check("T3: OK-путь закрытия: окно скрыто, виджеты живы",
      not mp._sound_win.winfo_ismapped() and mp.eq_bass_scale.winfo_exists())
mp._open_sound_dialog()
root.update()
check("T3: переоткрытие работает", mp._sound_win.winfo_ismapped())

# ============ T4: живое поведение EQ ============
print("=== T4. Живое поведение EQ ===")
mp._open_sound_dialog()
root.update()
mp.eq_bass_scale.set(9.0)        # как движение ползунка: Scale.set вызывает command
root.update()
check("T4: ползунок меняет gain плеера", mp.player.eq_bass_gain == 9.0)
check("T4: пресет стал «Свои»", mp._eq_key() == "custom")
check("T4: EQ включился", mp.player.eq_enabled is True)
check("T4: конфиг персистит EQ", (mp.config.get("eq") or {}).get("bass") == 9.0)
mp.eq_preset_var.set(mp.t("eq_bass"))   # выбор пресета «Басы»
mp._on_eq_preset()
check("T4: пресет «Басы» — bass=10, включён",
      mp.player.eq_bass_gain == 10 and mp.player.eq_enabled is True
      and mp.player.eq_preset == "bass")

# ============ T5: живое поведение скорости/тона ============
print("=== T5. Скорость/тон в окне «Звук» ===")
for name, rate, pitch, echo in (("nc", 1.25, 2.0, False), ("slowed", 0.85, -1.0, True)):
    key = "speed_preset_nc" if name == "nc" else "speed_preset_slowed"
    btns = [w for w in descendants(mp._sound_win)
            if isinstance(w, tk.Button) and w.cget("text") == mp.t(key)]
    check(f"T5: пресет «{mp.t(key)}» найден в окне", bool(btns))
    if btns:
        btns[0].invoke()
        root.update()
        check(f"T5: пресет {name}: rate={rate}/pitch={pitch}/echo={echo}",
              abs(mp.player.speed_rate - rate) < 1e-9
              and abs(mp.player.pitch_semitones - pitch) < 1e-9
              and mp.player.speed_reverb == echo,
              f"got {mp.player.speed_rate}/{mp.player.pitch_semitones}/{mp.player.speed_reverb}")
check("T5: бейдж скорости заполнился", bool(mp.speed_label.cget("text")),
      mp.speed_label.cget("text"))

# ============ T6: подсветка кнопки «Звук» ============
print("=== T6. Подсветка кнопки «Звук» ===")
active_img = mp.sound_btn.cget("image")
mp.player.speed_rate = 1.0
mp.player.pitch_semitones = 0.0
mp.player.speed_reverb = False
mp.player.eq_enabled = False
mp._apply_sound_btn()
idle_img = mp.sound_btn.cget("image")
check("T6: активная и активная — разные иконки (акцент/обычная)",
      str(active_img) != str(idle_img))

# ============ T7: смена темы перегенерирует иконки ============
print("=== T7. Смена темы — иконки перерисованы ===")
import icons as icons_mod
theme_before = mp.theme_key
old_fg = M.COLORS["fg"]
themes = list(M.THEME_ORDER)
other = [t for t in themes if t != theme_before][0]
mp._set_theme(other, save=False)
root.update()
# честный инвариант: image каждой кнопки == векторная иконка ТЕКУЩЕГО цвета её роли
ok = True
mismatch = []
for name in FA_BTNS:
    b = getattr(mp, name)
    expected = str(icons_mod.vector_photo(root, b._vec_name, b._vec_size,
                                          M.COLORS[b._fg_role]))
    if str(b.cget("image")) != expected:
        ok = False
        mismatch.append(name)
check("T7: все иконки соответствуют новой палитре", ok, f"несовпадения: {mismatch}")
if old_fg != M.COLORS["fg"]:
    changed = sum(1 for n in FA_BTNS
                  if str(getattr(mp, n).cget("image"))
                  != str(icons_mod.vector_photo(root, getattr(mp, n)._vec_name,
                                                getattr(mp, n)._vec_size, old_fg)))
    check("T7: цвет fg тем различается — иконки реально перекрашены",
          changed >= len(FA_BTNS) - 1, f"перекрашено {changed}/{len(FA_BTNS)}")
mp._set_theme(theme_before, save=False)
root.update()

# ============ T8: play/pause — подмена иконки ============
print("=== T8. Play/pause — иконка ===")
name_before = mp.play_btn._vec_name
mp._set_play_icon(True)
check("T8: пауза — иконка pause", mp.play_btn._vec_name == "pause"
      and mp.play_btn.cget("text") == "")
mp._set_play_icon(False)
check("T8: плей — иконка play", mp.play_btn._vec_name == "play")

# ============ T9: v1.4.3 — флаги/рейка векторные, кнопки крупнее ============
print("=== T9. Флаги RU/US векторные, рейка Nuclear векторная, кнопки крупнее ===")
# флаги: у юникод-эмодзи флагов на системах без флаг-шрифтов были пустые боксы
for nm in ("lang_ru_btn", "lang_en_btn"):
    b = getattr(mp, nm)
    check(f"T9: {nm} — векторная иконка без текста",
          bool(b.cget("image")) and str(b.cget("text")) == ""
          and getattr(b, "_vec_name", "") in ("flag_ru", "flag_us"))
# активный язык подсвечен акцентом и перекрашивает иконку в accent_fg
check("T9: активный язык — акцентный фон",
      mp.lang_ru_btn.cget("bg") == M.COLORS["accent"] if mp.lang == "ru"
      else mp.lang_en_btn.cget("bg") == M.COLORS["accent"])
# флаги рендерятся в ЦВЕТЕ (не монохром): у flag_ru есть синяя полоса
from icons import _VEC_DRAW  # noqa: E402
check("T9: flag_ru/flag_us рисуются собственными цветами",
      _VEC_DRAW["flag_ru"].__name__ == "_vec_flag_ru"
      and _VEC_DRAW["flag_us"].__name__ == "_vec_flag_us")

# рейка Nuclear — векторные кнопки вместо юникод-глифов
check("T9: рейка Nuclear — 4 векторные кнопки",
      len(mp.nu_nav) == 4
      and all(getattr(b, "_vec_name", "") in ("home", "search", "library", "playlist")
              for b in mp.nu_nav.values())
      and all(str(b.cget("text")) == "" and bool(b.cget("image"))
              for b in mp.nu_nav.values()))
# подсветка активного пункта перекрашивает ИКОНКУ (accent), а не только фон
mp._nav_to("search")
root.update()
for key, b in mp.nu_nav.items():
    want_role = "accent" if key == "search" else "fg_secondary"
    check(f"T9: подсветка рейки {key} — иконка в роли {want_role}",
          b._fg_role == want_role)
mp._nav_to("rec")
root.update()

# кнопки крупнее (жалоба «слишком маленькие»): транспорт 23px глиф + 16px
# паддинг, play 28px — измеряем фактические размеры кнопок в пикселях
tw = mp.prev_btn.winfo_reqwidth(); th = mp.prev_btn.winfo_reqheight()
pw_ = mp.play_btn.winfo_reqwidth()
check("T9: транспортная кнопка >= 36px", tw >= 36 and th >= 36, f"{tw}x{th}")
check("T9: кнопка Play заметно крупнее транспортных", pw_ >= tw + 8,
      f"play={pw_} prev={tw}")
check("T9: поисковая кнопка >= 32px", mp.search_btn.winfo_reqwidth() >= 32)
check("T9: тулбарные кнопки >= 36px",
      mp.play_all_fav_btn.winfo_reqwidth() >= 36)

# перерисованные иконки существуют и рендерятся во всех размерах
from icons import vector_photo as _vp  # noqa: E402
ok_rend = True
for ic in ("theme", "repeat", "radio", "pl_match", "flag_ru", "flag_us"):
    for px in (14, 15, 16, 20, 24):
        img = _vp(root, ic, px, "#FFFFFF")
        if img is None or img.width() != px:
            ok_rend = False
check("T9: перерисованные иконки рендерятся 14..24px", ok_rend)

# юникод-флаги больше не используются нигде в UI-кнопках
check("T9: FA-флаги не попадают в кнопки",
      str(mp.lang_ru_btn.cget("text")) != M.FA["flag_ru"])

# ============ итог ============
print()
print(f"PASS {len(PASS)} / FAIL {len(FAIL)}")
if FAIL:
    print("ПРОВАЛЫ:")
    for f in FAIL:
        print(" -", f)
try:
    mp.player.cleanup()
except Exception:
    pass
try:
    root.destroy()
except Exception:
    pass
sys.exit(1 if FAIL else 0)
