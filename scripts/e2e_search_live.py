"""
ЖИВОЙ e2e бага пользователя v1.4.1 (реальная сеть, реальное приложение):
  «когда вбиваешь артиста (emoslut666) — дублируются песни в списке».

Никаких заглушек API: настоящий SoundCloud/Audius, настоящий дебаунс after(600),
настоящие сетевые потоки, настоящий TTL-кэш, настоящая отрисовка дерева.

Сценарии:
  L1. Набрал «emoslut666» -> Enter сразу (гонка с дебаунсом) на SoundCloud.
      Ждём живую сеть. В списке НЕТ дублей по (source,id) и по
      «артист+название», строки согласованы с current_results.
  L2. Тот же запрос повторно (кэш/повторный сетевой прогон) — дублей нет.
  L3. То же на Audius — дублей нет.

Запуск: Xvfb :98 + DISPLAY=:98 SDL_AUDIODRIVER=dummy MP_SETUP=0 \
        python3 scripts/e2e_search_live.py
Выход: rc=1, если хоть одна проверка провалена.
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

# Ничего не сохраняем в config пользователя
M.save_config = lambda cfg: None

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS " if cond else "FAIL ") + name + ((" | " + extra) if extra and not cond else ""))


root = tk.Tk()
root.geometry("960x780+0+0")
mp = M.LRed(root)          # НАСТОЯЩЕЕ приложение: настоящий AudioPlayer, сеть, кэш
root.update()


def pump(sec):
    """Настоящий цикл событий, чтобы after/_ui/сетевые потоки жили."""
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def wait_results(timeout):
    """Ждать, пока поиск реально отработает: статус уходит с «Ищу...»,
    в дереве появляются строки или статус сообщает результат/ошибку.
    После первой посадки даём окно 2с: на БАГОВАННОМ коде поздний поток
    встраивает вторую копию именно в этом окне (честная ловля гонки)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        root.update()
        if mp.tree.get_children() and not mp.status_label.cget("text").startswith(
                mp.t("searching").split("{")[0].strip()):
            pump(2.0)  # окно для «позднего» потока — ловим гонку, а не мгновенный срез
            return True
        time.sleep(0.05)
    return bool(mp.tree.get_children())


def rows():
    kids = mp.tree.get_children()
    vals = [mp.tree.item(k).get("values") for k in kids]
    return len(kids), vals


def no_dupes():
    """Полная проверка целостности выдачи: никаких дублей."""
    cnt, vals = rows()
    cur = mp.current_results
    ok = True
    extra = []
    # 1) строки == current_results 1:1
    if cnt != len(cur):
        ok = False
        extra.append(f"rows={cnt} cur={len(cur)}")
    # 2) дублей (source,id) нет
    keys = [(t.get("source"), str(t.get("id"))) for t in cur if t.get("id")]
    if len(keys) != len(set(keys)):
        ok = False
        extra.append(f"дубли (source,id): {[k for k in keys if keys.count(k) > 1]}")
    # 3) дублей «артист+название» нет (для записей без id и для всех)
    nt = [(str(t.get("artist", "")).strip().lower(),
           str(t.get("title", "")).strip().lower()) for t in cur]
    if len(nt) != len(set(nt)):
        ok = False
        extra.append(f"дубли артист+название: {[k for k in nt if nt.count(k) > 1]}")
    # 4) нумерация строк последовательна, тег == индексу (двойной клик корректен)
    for i, k in enumerate(mp.tree.get_children()):
        v = mp.tree.item(k).get("values")
        tags = mp.tree.item(k).get("tags")
        if int(v[0]) != i + 1 or str(tags[0]) != str(i):
            ok = False
            extra.append(f"нумерация сломана на строке {i}")
            break
        if str(v[2]) != str(cur[i]["title"]):
            ok = False
            extra.append(f"строка {i} не совпадает с current_results")
            break
    return ok, "; ".join(extra), cnt


ARTIST = "emoslut666"

# ============ честная эмуляция латентности ============
# На быстрой сети песочницы ответ приходит < 600 мс: второй поиск берёт
# ответ из TTL-кэша и перерисовывает список — гонка маскируется. У
# пользователя (домашний IP, мобильный) латентность выше окна дебаунса —
# поэтому он видит дубли. Замедляем РЕАЛЬНЫЙ вызов до 0.9 с (> 600 мс):
# сеть, выдача и код — настоящие, масштабируется только латентность.
_real_sc_search = mp.sc_api.search


def slow_real_search(q, limit=20):
    time.sleep(0.9)  # латентность пользователя: > окна дебаунса 600 мс
    return _real_sc_search(q, limit=limit)


mp.sc_api.search = slow_real_search
print("    (латентность SoundCloud масштабирована до 0.9с — окно гонки пользователя)")

# ============ L1: SoundCloud — набрал и сразу Enter (гонка с дебаунсом) ============
print("=== L1. SoundCloud: набрал '%s' -> сразу Enter (реальная сеть) ===" % ARTIST)
mp.source_var.set("SoundCloud")
mp._search_cache.clear()
mp.search_var.set("")
root.update()
mp.search_var.set(ARTIST)   # trace ставит дебаунс after(600)
mp.do_search()              # Enter раньше таймера — реальная гонка
if not wait_results(60):
    check("L1: живой SoundCloud вернул выдачу", False, "сеть не ответила за 60с")
else:
    ok, why, cnt = no_dupes()
    check("L1: выдача без дублей и согласованная", ok, why)
    check("L1: выдача непустая", cnt > 0, f"rows={cnt}")
    print("    SoundCloud строк: %d" % cnt)

# ============ L2: повтор того же запроса (кэш + второй сетевой прогон) ============
print("=== L2. Повторный поиск того же артиста (кэш/повтор) ===")
mp._search_after_id and root.after_cancel(mp._search_after_id)
mp.search_var.set(ARTIST)
mp.do_search()              # второй Enter: сначала кэш-путь, затем повтор
if not wait_results(60):
    check("L2: повторный поиск отработал", False, "сеть не ответила за 60с")
else:
    ok, why, cnt = no_dupes()
    check("L2: повторная выдача без дублей", ok, why)
    print("    строк: %d" % cnt)

# ============ L3: Audius — тот же артист, другой источник ============
print("=== L3. Audius: тот же артист (реальная сеть) ===")
mp.source_var.set("Audius")
mp._search_cache.clear()
mp.search_var.set(ARTIST)
mp.do_search()
if not wait_results(60):
    check("L3: живой Audius вернул выдачу", False, "сеть не ответила за 60с")
else:
    ok, why, cnt = no_dupes()
    check("L3: выдача Audius без дублей", ok, why)
    print("    Audius строк: %d" % cnt)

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
