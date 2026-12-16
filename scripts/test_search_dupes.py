"""
Честный стенд дублирования поиска (v1.4.1).
Баг пользователя: «когда вбиваешь артиста (emoslut666) — дублируются песни
в списке».

Механика бага: набор в поле поиска ставит дебаунс after(600мс) -> do_search.
Пользователь жмёт Enter раньше этого таймера — do_search зовётся ВТОРОЙ раз
по тому же запросу. Оба сетевых потока заканчиваются вразнобой, и каждый
встраивал результаты в дерево (_show_results не чистил список и не имел
поколения поиска) — весь список оказывался задвоен. Плюс сами источники
(SoundCloud/YouTube) возвращают один и тот же трек дважды в одной выдаче.

Сценарии стенда (реальная механика, не подогнанные моки):
  T1. Набрал «emoslut666» -> Enter раньше дебаунса: в списке каждый трек
      РОВНО один раз (на старом коде — 16 строк вместо 8: оба потока
      встраивали выдачу, т.к. do_search не глушил висящий дебаунс).
  T2. Дебаунс успел стартовать медленный поиск, пользователь жмёт Enter
      (кэш ещё пуст): старый поток не дописывает вторую копию
      (на старом коде — 16 строк из двух одинаковых выдач).
  T3. Источник отдал дубли в одной выдаче (повтор id + повтор без id):
      отрисовка — по одному разу, нумерация/теги согласованы с
      current_results (двойной клик -> play_track по правильному треку).
  T4. Кэш-путь (TTL) тоже проходит дедуп.

Мутационная проверка: на main.py до фикса v1.4.1 стенд красный на T1/T2
(задвоение всего списка) — тест ловит реальный баг, а не подогнан.
Запуск: xvfb-run -a python3 scripts/test_search_dupes.py
"""
import os
import sys
import time

PROJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "music_player")
sys.path.insert(0, PROJ)
os.chdir(PROJ)
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["MP_SETUP"] = "0"

import requests
from soundcloud_api import SoundCloudAPI
from audius_api import AudiusAPI


def _sc_stub(self):
    self.client_id = None
    self.s = requests.Session()


def _au_stub(self):
    self._active_endpoint = None


SoundCloudAPI._init_client_id = _sc_stub
AudiusAPI._select_endpoint = _au_stub

import tkinter as tk
import main as M

# Тест не пишет настоящий config.json
M.save_config = lambda cfg: None

PASS, FAIL = [], []


def check(name, cond, extra=""):
    (PASS if cond else FAIL).append(name + (f" | {extra}" if extra and not cond else ""))
    print(("PASS " if cond else "FAIL ") + name + (f" | {extra}" if extra and not cond else ""))


def tracks(prefix, n, src="soundcloud", dup_ids=()):
    """Треки вида prefix i; dup_ids — id, которые источник отдал дважды."""
    out = []
    for i in range(n):
        t = {"id": f"{src}_{i}", "source": src, "artist": "emoslut666",
             "title": f"{prefix} {i}", "url": f"https://ex/{i}",
             "duration": 100 + i, "duration_str": f"1:{i:02d}"}
        out.append(t)
        if i in dup_ids:
            out.append(dict(t))  # источник продублировал запись
    return out


# ============ GUI ============
class FakeAudioPlayer:
    def __init__(self):
        from audio_player import AudioPlayer as _Real
        real = object.__new__(_Real)
        self.__dict__.update({k: v for k, v in real.__dict__.items()})
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.cache_dir = os.path.join(PROJ, "cache", "audio")
        os.makedirs(self.cache_dir, exist_ok=True)
        self.on_track_end = None
        self.volume = 0.7
        self.stop_calls = 0

    def get_progress(self):
        return 0.0, 0.0

    def get_position(self):
        return 0.0

    def get_progress_str(self):
        return "0:00 / 0:00"

    def seek(self, pos):
        pass

    def pause(self):
        pass

    def stop(self):
        self.stop_calls += 1

    def set_volume(self, v):
        self.volume = v

    def play_file(self, path, track=None):
        return False

    def play_url(self, url, track=None, **kw):
        return False

    def trim_cache(self):
        pass

    def cleanup_all(self):
        pass

    def cleanup(self):
        pass


M.AudioPlayer = FakeAudioPlayer

root = tk.Tk()
root.geometry("960x780+0+0")
mp = M.LRed(root)
root.update()


def pump(sec):
    """Крутить настоящий цикл событий: дебаунс after(600), _ui-очередь,
    сетевые потоки — всё как у живого плеера."""
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def rows():
    """(количество строк, список заголовков) главного списка поиска."""
    kids = mp.tree.get_children()
    titles = [mp.tree.item(k).get("values")[2] for k in kids]
    return len(kids), titles


def each_row_once(count, titles, expect):
    """Каждый ожидаемый трек встречается ровно один раз, без дублей."""
    if count != len(expect):
        return False
    return sorted(titles) == sorted(expect)


# ---- фейковый «сеть»: латентность и выдача на каждый запрос ----
# ВАЖНО: латентность «emoslut666» ДОЛЖНА быть больше дебаунса (600мс) —
# только тогда второй поиск стартует ДО посадки первого и гонка честная
# (иначе второй поиск resolving'ся кэш-хитом и сам чинит список).
API_LATENCY = {"emoslut666": 0.9, "emo boy": 0.05}
API_RESULT = {"emoslut666": lambda: tracks("SLUT", 8),
              "emo boy": lambda: tracks("FAST", 5)}


def fake_search(q, limit=20):
    time.sleep(API_LATENCY.get(q, 0.2))
    return API_RESULT[q]()[:limit]


mp.source_var.set("SoundCloud")
mp.sc_api.search = fake_search
mp._search_cache.clear()

# ============ T1: вбил артиста -> Enter раньше дебаунса ============
print("=== T1. Набрал 'emoslut666' и сразу Enter (гонка с дебаунсом 600мс) ===")
mp.search_var.set("")            # сброс
root.update()
mp._search_cache.clear()
mp.search_var.set("emoslut666")  # trace: debaunc after(600, do_search)
mp.do_search()                   # Enter в тот же момент — дебаунс ещё висит
pump(2.5)
cnt, titles = rows()
check("T1: строк ровно 8, а не 16", cnt == 8, f"rows={cnt}")
check("T1: каждый трек ровно один раз",
      each_row_once(cnt, titles, [f"SLUT {i}" for i in range(8)]), str(titles))
check("T1: current_results согласован", len(mp.current_results) == cnt,
      f"cur={len(mp.current_results)}")
check("T1: дублей (source,id) нет",
      len({(t.get('source'), str(t.get('id'))) for t in mp.current_results}) == cnt)

# ============ T2: дебаунс стрелял первым, потом Enter (тот же запрос) ============
print("=== T2. Медленный поиск уже в полёте -> Enter (сеть не ответила) ===")
mp._search_cache.clear()
mp.search_var.set("")            # сброс
root.update()
mp.search_var.set("emoslut666")  # дебаунс...
pump(0.75)                       # ...успел выстрелить: медленный поток (0.9с) В ПОЛЁТЕ
mp.do_search()                   # Enter — второй поиск того же запроса, кэш ещё пуст
pump(2.5)
cnt2, titles2 = rows()
check("T2: строк ровно 8, а не 16", cnt2 == 8, f"rows={cnt2}")
check("T2: старый поток не дописал вторую копию",
      each_row_once(cnt2, titles2, [f"SLUT {i}" for i in range(8)]), str(titles2))
check("T2: current_results согласован", len(mp.current_results) == cnt2,
      f"cur={len(mp.current_results)}")

# ============ T3: дубли внутри одной выдачи + целостность маппинга ============
print("=== T3. Источник отдал дубли в одной выдаче ===")
res = tracks("DUP", 6, dup_ids=(1, 4))          # ids 1 и 4 продублированы
noid1 = {"source": "soundcloud", "artist": "emoslut666", "title": "NoID Track",
         "duration": 10, "duration_str": "0:10"}
res.append(noid1)
res.append({"source": "soundcloud", "artist": " EMOSLUT666 ", "title": "noid track",  # тот же трек без id
            "duration": 10, "duration_str": "0:10"})
mp._search_cache.clear()
for item in mp.tree.get_children():      # как делает do_search перед выдачей
    mp.tree.delete(item)
mp._show_results(list(res), "SoundCloud")
root.update()
kids = mp.tree.get_children()
uniq_expect = 7  # 6 треков + 1 без id (дубль без id отсечён)
check("T3: отрисовано уникальных строк", len(kids) == uniq_expect,
      f"rows={len(kids)} expect={uniq_expect}")
check("T3: current_results без дублей", len(mp.current_results) == uniq_expect)
mapping_ok = True
for i, k in enumerate(kids):
    vals = mp.tree.item(k).get("values")
    tags = mp.tree.item(k).get("tags")
    if int(vals[0]) != i + 1 or str(tags[0]) != str(i):
        mapping_ok = False
        break
    if mp.current_results[i]["title"] != vals[2]:
        mapping_ok = False
        break
check("T3: нумерация и теги согласованы с current_results (двойной клик корректен)",
      mapping_ok)
# дубль без id реально отсечён (первое вхождение выигрывает)
no_noid_dup = sum(1 for t in mp.current_results
                  if str(t.get("title", "")).lower() == "noid track")
check("T3: повтор без id отсечён по артисту+названию", no_noid_dup == 1)

# ============ T4: кэш-путь тоже дедупится ============
print("=== T4. TTL-кэш: выдача с дублями отрисовывается чисто ===")
mp._search_cache.clear()
mp._search_cache_put(mp._search_cache_key("SoundCloud", "emoslut666", mp._get_limit()),
                     tracks("CACHED", 5, dup_ids=(2,)))
mp.search_var.set("")            # сброс, чтобы trace не назначил поиск
root.update()
if mp._search_after_id:
    root.after_cancel(mp._search_after_id)
    mp._search_after_id = None
mp.search_var.set("emoslut666")
mp.do_search()                   # мгновенный кэш-путь, без сети
root.update()
cnt4, titles4 = rows()
check("T4: кэш отрисован без дублей (5 строк)",
      cnt4 == 5 and sorted(titles4) == sorted([f"CACHED {i}" for i in range(5)]),
      f"rows={cnt4}")

# ============ итог ============
print()
print(f"PASS {len(PASS)} / FAIL {len(FAIL)}")
if FAIL:
    print("ПРОВАЛЫ:")
    for f in FAIL:
        print(" -", f)
try:
    root.destroy()
except Exception:
    pass
sys.exit(1 if FAIL else 0)
