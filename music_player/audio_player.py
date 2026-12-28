"""
Аудио плеер — скачивание с маскировкой + JSON-редирект + кэш + 3-полосный EQ
v1.3.9: кэш больше не удаляется после каждого трека (повтор избранного/повтор трека
мгновенный, без повторной скачки), guard от ложного on_track_end при гонке
«конец трека + ручное переключение», LRU-подрезка кэша после скачивания.
v1.4.0: Скорость/Тон (Nightcore / Slowed+Reverb) через asetrate+aresample+atempo+aecho
(пайплайн поверх EQ, живая подмена файла с сохранением позиции), масштабирование
позиции в исходный таймлайн трека и prefetch_url — скачивание БЕЗ воспроизведения
(предзагрузчик следующего трека, v1.4.0).
v1.4.12: бесшовный луп без скипов — зеркало SDL-очереди (_sdl_queue_pending:
queue() ставит, load/unload/stop и потребление границы гасят; mixer.music.play()
очередь НЕ сбрасывает — проверено стендами), провал busy=False при живой очереди
— окно ожидания 3 с, а не «конец трека» (глитч-рестарт на каждом круге),
replay_current восстанавливает маркер очереди, rebuild_queue_for_mode — пересборка
очереди под новый режим повтора без потери позиции.
"""
import os
import re
import time
import threading
import requests
import subprocess
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
import pygame
from pygame import mixer
from utils import log_info, log_error, cleanup_cache, CANCELLED, safe_id

# v1.4.3: ffmpeg-бинарник резолвится лениво (первый реальный вызов), а не при
# импорте модуля: imageio_ffmpeg держит в ОЗУ ~6 MB, которые до первого
# воспроизведения не нужны. Дополнительно это экономит старт exe-сборки.
_FFMPEG_LOCK = threading.Lock()
_FFMPEG_RESOLVED = None

# v1.4.12: окно ожидания запуска queued-файла, когда опрос поймал провал
# busy=False на границе очереди. SDL на реальных бэкендах (WASAPI/Pulse)
# меняет файл через end-хук — провал может длиться несколько тиков опроса.
# 3 с — с запасом на GC/GUI-фриз; дольше — очередь реально мёртвая.
_QUEUE_GAP_GRACE_S = 3.0


def get_ffmpeg_exe():
    """Ленивый резолвер пути к ffmpeg (совместимое имя с imageio_ffmpeg)."""
    global _FFMPEG_RESOLVED
    if _FFMPEG_RESOLVED is None:
        with _FFMPEG_LOCK:
            if _FFMPEG_RESOLVED is None:
                from imageio_ffmpeg import get_ffmpeg_exe as _resolve
                _FFMPEG_RESOLVED = _resolve()
    return _FFMPEG_RESOLVED


# v1.4.3: у дочерних ffmpeg-процессов на Windows больше НЕ вылезает окно CMD
# (каждый subprocess.run открывал консоль — пользователь видел чёрные вспышки
# при каждом треке/конверте). На прочих ОС флаг 0 и всё как раньше.
SUBPROC_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

MIN_SIZE = 100 * 1024  # 30-сек превью (iTunes/Deezer) весят 200-950 KB — порог в 1 MB отбраковывал их легально!
CHUNK_SIZE = 4 * 1024 * 1024
# v1.3.34: ширина окна параллельной скачки HLS-сегментов. CDN душат каждое
# соединение по отдельности — восемь соединений вместо одного качают трек
# кратно быстрее; окно ограничивает память (8 сегментов × ~0.5 MB ≈ 4 MB).
HLS_WINDOW = 8
# Файлы больше этого размера НЕ декодируем через mixer.Sound: он распаковывает
# ВЕСЬ файл в ОЗУ (PCM в 10+ раз больше файла). 5 MB mp3 -> ~25 MB PCM — потолок.
# Всё остальное пробуем через ffmpeg (проб не грузит аудио в память).
MAX_SOUND_DURATION_BYTES = 5 * 1024 * 1024

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "audio/webm,audio/ogg,audio/wav,audio/*;q=0.9,application/ogg;q=0.7,video/*;q=0.6,*/*;q=0.5",
    "Accept-Language": "en-US,en;q=0.9,ru;q=0.8",
    "Accept-Encoding": "identity",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "audio",
    "Sec-Fetch-Mode": "no-cors",
    "Sec-Fetch-Site": "cross-site",
    "Range": "bytes=0-",
    "DNT": "1",
}

BANDCAMP_HEADERS = {
    **BROWSER_HEADERS,
    "Referer": "https://bandcamp.com/",
    "Origin": "https://bandcamp.com",
    "Sec-Fetch-Site": "same-origin",
}

SOUNDCLOUD_HEADERS = {
    **BROWSER_HEADERS,
    "Referer": "https://soundcloud.com/",
    "Origin": "https://soundcloud.com",
    "Sec-Fetch-Site": "same-site",
}

# ccMixter отдаёт mp3 только с реферером своего сайта (проверено живыми
# запросами: без Referer — 403 text/html, с ним — 206 audio/mpeg).
CCMIXTER_HEADERS = {
    **BROWSER_HEADERS,
    "Referer": "https://ccmixter.org/",
    "Sec-Fetch-Site": "same-origin",
}

def sniff_audio_format(header):
    """Определяет аудиоформат по магическим байтам.
    Возвращает 'mp3'|'m4a'|'ogg'|'wav'|'flac'|None."""
    if not header or len(header) < 4:
        return None
    if header[:3] == b"ID3":
        return "mp3"
    if header[0] == 0xFF and (header[1] & 0xE0) == 0xE0:  # MPEG/ADTS sync
        return "mp3"
    if header[:4] == b"OggS":
        return "ogg"
    if header[:4] == b"RIFF":
        return "wav"
    if header[:4] == b"fLaC":
        return "flac"
    if len(header) >= 8 and header[4:8] == b"ftyp":  # MP4/M4A контейнер (iTunes, Audius, YT m4a)
        return "m4a"
    return None


class AudioPlayer:
    def __init__(self):
        self.current_track = None
        self.is_playing = False
        self.is_paused = False
        self.volume = 0.7
        self.position = 0
        self.duration = 0
        self._progress_thread = None
        self._stop_progress = threading.Event()
        self._session = requests.Session()
        self._current_file = None
        self.on_track_end = None  # колбэк при естественном завершении трека
        # v1.4.6 gapless: колбэк в момент бесшовного перехода на файл из
        # queue(). Вызывается в потоке прогресса — main сам уводит в _ui().
        self.on_track_switched = None
        self._was_busy = False
        self.eq_enabled = False
        self.eq_preset = "Off"
        # EQ params
        self.eq_bass_gain = 5.0
        self.eq_bass_freq = 80
        self.eq_bass_width = 80
        self.eq_mid_gain = 0.0
        self.eq_treble_gain = 2.0
        self._ffmpeg = None  # v1.4.3: лениво через _ffmpeg_exe()

        # Поколение воспроизведения: растёт на каждый play_file/play_url.
        # Старый поток прогресса не должен вызывать on_track_end, если уже
        # начали играть другой трек (гонка «конец трека + ручной клик»).
        self._gen = 0
        # v1.4.6 gapless: следующая очередь mixer.music.queue() —
        # (файл, track_info, длительность_сек). None = очередь пуста.
        # Сбрасывается в начале каждого play_file/play_url/stop и при смене
        # файла микшером (детект в _track_progress).
        self._queued_next = None
        # v1.4.12: SDL-очередь НЕ видна снаружи (pygame не даёт «ун queue»),
        # поэтому держим зеркало: True = в микшере сидит queued-файл.
        # Стенды v1.4.12: очередь переживает mixer.music.play() (Mix_PlayMusic
        # не сбрасывает next-music) и стирается load()/unload()/stop().
        # Зеркало нужно replay_current() — без него повтор терял цепь лупа.
        self._sdl_queue_pending = False
        # Сколько секунд ТЕКУЩЕГО трека реально прозвучало (для скробблинга
        # Last.fm и истории): заполняется в _track_progress на границе/конце.
        self.last_played_seconds = 0.0
        # Граница очереди: сброс mixer.get_pos() при busy=True. Пользовательский
        # seek тоже даёт скачок позиции — отсекаем окном после seek().
        self._seek_guard_until = 0.0
        # Файл БЕЗ EQ (исходник кэша): живая смена EQ подменяет его за играющий
        # файл без перекачки из сети.
        self._current_original = None
        # v1.4.0: Скорость/Тон (Nightcore / Slowed+Reverb).
        # speed_rate — темп 0.75..1.5, pitch_semitones — сдвиг тона в полутонах
        # (-6..+6), speed_reverb — лёгкое эхо aecho (вкус «slowed + reverb»).
        # _speed_rate_active — темп ФАЙЛА, реально загруженного в микшер:
        # get_position()/seek() считают в исходном таймлайне трека
        # (текст песни и прогресс-бар не сходят с места при скорости != 1).
        self.speed_rate = 1.0
        self.pitch_semitones = 0.0
        self.speed_reverb = False
        self._speed_rate_active = 1.0

        self.cache_dir = os.path.join(os.path.dirname(__file__), "cache", "audio")
        os.makedirs(self.cache_dir, exist_ok=True)

        # v1.3.20: играющий файл регистрируется в CacheManager как защищённый
        # от LRU-вытеснения (mixer.music читает файл с диска — удаление под
        # ним ломает воспроизведение).
        self._cache = None  # лениво: utils -> cache_manager (без цикла импортов)

        try:
            # buffer 2048 (~46 мс): меньше пробуждений микшерного потока = ниже
            # нагрузка на CPU; при загруженном игрой CPU звук меньше заикается.
            mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
            mixer.music.set_volume(self.volume)
            log_info("AudioPlayer инициализирован")
        except Exception as e:
            log_error("Ошибка инициализации pygame.mixer", e)
            raise

    # ============================================================
    # EQ
    # ============================================================
    def _eq_chain(self, limiter):
        """Строка -af для EQ. limiter=True добавляет alimiter: защита от клиппинга,
        когда бас/высокие задраны вверх (+12дБ баса на тихом файле иначе перегружает
        микшер и хрипит). Чистые срезы (все гейны <= 0) клиппинг не создают."""
        af = (
            f"equalizer=f={self.eq_bass_freq}:width_type=h:width={self.eq_bass_width}:g={self.eq_bass_gain},"
            f"equalizer=f=1000:width_type=h:width=200:g={self.eq_mid_gain},"
            f"equalizer=f=8000:width_type=h:width=200:g={self.eq_treble_gain}"
        )
        if limiter:
            af += ",alimiter=level_in=1:level_out=1:limit=0.95:attack=3:release=60"
        return af

    def _needs_limiter(self):
        return (self.eq_bass_gain > 0 or self.eq_mid_gain > 0 or self.eq_treble_gain > 0)

    def _run_ffmpeg_af(self, input_path, output_path, af, timeout=90):
        cmd = [
            self.ffmpeg_exe(), "-y", "-i", input_path,
            "-af", af,
            "-vn", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            output_path
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=timeout, creationflags=SUBPROC_NO_WINDOW)
        return result

    def apply_eq(self, input_path):
        """Применяет 3-полосный EQ через ffmpeg equalizer. Возвращает путь к обработанному файлу.
        v1.3.19: 192k CBR (было ~128k VBR по умолчанию), alimiter против клиппинга
        при подъеме полос, с автопадением на версию без лимитера, если сборка
        ffmpeg его не знает (старые сборки Ubuntu). Формат имени не менялся —
        старый кэш остаётся валидным."""
        if not self.eq_enabled or not os.path.exists(input_path):
            return input_path

        base, ext = os.path.splitext(input_path)
        base = base.split("_eq")[0]
        sig = f"b{int(self.eq_bass_gain)}f{int(self.eq_bass_freq)}w{int(self.eq_bass_width)}m{int(self.eq_mid_gain)}t{int(self.eq_treble_gain)}"
        if self._needs_limiter():
            sig += "L"
        output_path = f"{base}_eq{sig}.mp3"

        if os.path.exists(output_path) and os.path.getsize(output_path) > MIN_SIZE:
            log_info(f"[EQ] Кэш: {output_path}")
            return output_path

        try:
            log_info(f"[EQ] Применяем: Bass {self.eq_bass_gain:+.0f}dB@{self.eq_bass_freq}Hz(w{self.eq_bass_width}), Mid {self.eq_mid_gain:+.0f}dB, Treble {self.eq_treble_gain:+.0f}dB")
            limiter = self._needs_limiter()
            result = self._run_ffmpeg_af(input_path, output_path, self._eq_chain(limiter))
            if result.returncode != 0 and limiter:
                # alimiter может отсутствовать в урезанных сборках ffmpeg —
                # пробуем без него, звук тот же, но пики не ограничены
                err = result.stderr.decode("utf-8", errors="replace")[:200]
                log_info(f"[EQ] alimiter недоступен ({err}), повтор без лимитера")
                result = self._run_ffmpeg_af(input_path, output_path, self._eq_chain(False))
            if result.returncode != 0:
                err = result.stderr.decode("utf-8", errors="replace")[:200]
                log_error(f"[EQ] ffmpeg ошибка: {err}")
                self._safe_remove(output_path)
                return input_path
            if os.path.exists(output_path) and os.path.getsize(output_path) > MIN_SIZE:
                log_info(f"[EQ] Готово: {output_path}")
                return output_path
            self._safe_remove(output_path)
            return input_path
        except Exception as e:
            log_error(f"[EQ] Ошибка: {e}")
            self._safe_remove(output_path)
            return input_path

    # ============================================================
    # СКОРОСТЬ / ТОН (v1.4.0) — Nightcore / Slowed+Reverb
    # ============================================================
    def speed_enabled(self):
        """Скорость/тон/эхо включены, если хоть один параметр не дефолтный."""
        try:
            rate = float(self.speed_rate or 1.0)
        except Exception:
            rate = 1.0
        try:
            pitch = float(self.pitch_semitones or 0.0)
        except Exception:
            pitch = 0.0
        return abs(rate - 1.0) > 1e-4 or abs(pitch) > 1e-4 or bool(self.speed_reverb)

    def _speed_sig(self):
        """Суффикс имени файла-варианта: параметры в сигнатуре, как у EQ.
        sp125 — темп 1.25, p+20 — тон +2 полутона, e — эхо."""
        try:
            rate = max(0.75, min(1.5, float(self.speed_rate or 1.0)))
        except Exception:
            rate = 1.0
        try:
            pitch = max(-6, min(6, float(self.pitch_semitones or 0.0)))
        except Exception:
            pitch = 0.0
        sig = f"sp{int(round(rate * 100))}_p{'+' if pitch >= 0 else '-'}{abs(int(round(pitch * 10)))}"
        if self.speed_reverb:
            sig += "e"
        return sig

    def _probe_sample_rate(self, path):
        """Реальный sample rate входа (asetrate считает от него). None — не узнали."""
        try:
            result = subprocess.run(
                [self.ffmpeg_exe(), "-i", str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
                creationflags=SUBPROC_NO_WINDOW
            )
            m = re.search(r"(\d{3,6})\s*Hz",
                          result.stderr.decode("utf-8", errors="replace"))
            if m:
                sr = int(m.group(1))
                if 8000 <= sr <= 192000:
                    return sr
        except Exception:
            pass
        return None

    def _speed_chain(self, input_path):
        """Строка -af для скорости/тона.

        Тон: asetrate=SR*pf (pf=2^(n/12)) играет быстрее в pf раз И выше на
        n полутонов; aresample возвращает каноничные 44100 Гц. Темп: atempo
        доводит общую скорость до speed_rate (rate/pf), не трогая тон.
        Итог: темп = speed_rate, тон = pitch_semitones; длительность файла =
        исходная / speed_rate при любом тоне. Проверено на ffmpeg 7.x:
        6.03с -> 4.83с (1.25x +2st), 6.01с при pitch+12 (длина не меняется)."""
        try:
            rate = max(0.75, min(1.5, float(self.speed_rate or 1.0)))
        except Exception:
            rate = 1.0
        try:
            pitch = max(-6.0, min(6.0, float(self.pitch_semitones or 0.0)))
        except Exception:
            pitch = 0.0
        pf = 2.0 ** (pitch / 12.0)
        parts = []
        if abs(pf - 1.0) > 1e-4:
            sr = self._probe_sample_rate(input_path) or 44100
            parts.append(f"asetrate={int(round(sr * pf))}")
            parts.append("aresample=44100")
        ratio = rate / pf
        if abs(ratio - 1.0) > 1e-4:
            ratio = max(0.5, min(2.0, ratio))  # лимит atempo старых сборок
            parts.append(f"atempo={ratio:.6f}")
        if self.speed_reverb:
            parts.append("aecho=0.8:0.88:60:0.4")
        return ",".join(parts)

    def apply_speed(self, input_path):
        """Обрабатывает файл цепочкой скорости/тона (кэш по сигнатуре).
        Возвращает путь к обработанному файлу или input_path при ошибке.
        Кладётся ПОВЕРХ результата EQ (EQ-выход — каноничный mp3 44100).
        Имя сохраняет суффикс родителя (_eq*) — при смене EQ не подхватится
        устаревший speed-файл, построенный от другого пресета EQ."""
        if not self.speed_enabled() or not input_path or not os.path.exists(input_path):
            return input_path

        stem = os.path.splitext(input_path)[0].split("_sp")[0]
        output_path = f"{stem}_{self._speed_sig()}.mp3"

        if os.path.exists(output_path) and os.path.getsize(output_path) > MIN_SIZE:
            log_info(f"[SPEED] Кэш: {os.path.basename(output_path)}")
            return output_path

        try:
            af = self._speed_chain(input_path)
            if not af:
                return input_path
            log_info(f"[SPEED] Применяем: rate={self.speed_rate}, pitch={self.pitch_semitones:+.1f}st, "
                     f"echo={'on' if self.speed_reverb else 'off'}")
            result = self._run_ffmpeg_af(input_path, output_path, af, timeout=300)
            if result.returncode != 0:
                err = result.stderr.decode("utf-8", errors="replace")[:200]
                log_error(f"[SPEED] ffmpeg ошибка: {err}")
                self._safe_remove(output_path)
                return input_path
            if os.path.exists(output_path) and os.path.getsize(output_path) > MIN_SIZE:
                log_info(f"[SPEED] Готово: {os.path.basename(output_path)}")
                return output_path
            self._safe_remove(output_path)
            return input_path
        except Exception as e:
            log_error(f"[SPEED] Ошибка: {e}")
            self._safe_remove(output_path)
            return input_path

    def _speed_active_for(self, applied):
        """Активный темп микшера: применённый speed_rate или 1.0."""
        try:
            rate = max(0.75, min(1.5, float(self.speed_rate or 1.0)))
        except Exception:
            rate = 1.0
        return rate if applied and self.speed_enabled() else 1.0

    # ============================================================
    # ЗАГРУЗКА / КОНВЕРТАЦИЯ
    # ============================================================
    def _transcode_to_mp3(self, input_path):
        """Конвертирует любой аудиофайл (m4a/webm/ogg/flac) в MP3 через ffmpeg.
        Нужен как fallback, если pygame не смог проиграть исходный формат."""
        base, _ = os.path.splitext(input_path)
        base = base.split("_eq")[0].split("_c")[0]
        output_path = f"{base}_c.mp3"
        # >10 КБ: короче может быть только мусор, а короткие превью валидны
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10 * 1024:
            log_info(f"[CONVERT] Кэш: {os.path.basename(output_path)}")
            return output_path
        try:
            log_info(f"[CONVERT] {os.path.basename(input_path)} -> MP3")
            cmd = [self.ffmpeg_exe(), "-y", "-i", input_path, "-vn",
                   "-ar", "44100", "-ac", "2", "-b:a", "192k", output_path]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    timeout=120, creationflags=SUBPROC_NO_WINDOW)
            if result.returncode != 0:
                err = result.stderr.decode("utf-8", errors="replace")[:200]
                log_error(f"[CONVERT] ffmpeg ошибка: {err}")
                self._safe_remove(output_path)
                return None
            if os.path.exists(output_path) and os.path.getsize(output_path) > 10 * 1024:
                log_info(f"[CONVERT] Готово: {os.path.basename(output_path)}")
                return output_path
            self._safe_remove(output_path)
            return None
        except Exception as e:
            log_error(f"[CONVERT] Ошибка: {e}")
            self._safe_remove(output_path)
            return None

    def _cleanup_current_file(self):
        """Останавливает текущий трек. ФАЙЛ НЕ УДАЛЯЕМ — он остаётся в кэше,
        чтобы повторное включение (избранное, повтор трека, перемотка списка)
        не качало заново. Размер кэша подрезает LRU (CacheManager v1.3.20:
        audio+covers+lyrics, лимит из config.cache_limit_mb), а при выходе
        кэш либо подрезается по лимиту (персистентный режим), либо стирается
        (настройка «не хранить кэш между запусками»)."""
        try:
            self._stop_progress.set()
            mixer.music.stop()
            mixer.music.unload()
            self.is_playing = False
            self.is_paused = False
            self.position = 0
        except:
            pass
        # v1.4.12: unload() стирает queued-файл SDL
        self._sdl_queue_pending = False
        self._current_file = None
        self._unprotect_current()

    def _load_and_play(self, file_path):
        """Грузит файл в pygame. Если формат не поддержан — конвертирует в MP3 и пробует снова."""
        if not file_path or not os.path.exists(file_path):
            log_error("[PLAY] Файл не найден")
            return False
        try:
            mixer.music.load(file_path)
            mixer.music.play()
            # v1.4.12: load() стирает queued-файл SDL — зеркало очереди гасим
            self._sdl_queue_pending = False
            return True
        except Exception as e:
            log_error(f"[PLAY] pygame не смог загрузить {os.path.basename(file_path)}: {e}")
            print(f"[AUDIO] Формат не поддержан напрямую, конвертируем в MP3...")

        converted = self._transcode_to_mp3(file_path)
        if not converted:
            return False
        try:
            mixer.music.load(converted)
            mixer.music.play()
            return True
        except Exception as e:
            log_error(f"[PLAY] Конвертированный файл тоже не загрузился: {e}")
            return False

    def ffmpeg_exe(self):
        """Путь к ffmpeg (ленивый резолв при первом вызове, v1.4.3).
        Явно подставленный self._ffmpeg (тесты/кастомная сборка) уважается."""
        if self._ffmpeg:
            return self._ffmpeg
        exe = get_ffmpeg_exe()
        self._ffmpeg = exe
        return exe

    def _probe_duration_ffmpeg(self, path):
        """Точная длительность из контейнера через ffmpeg (без перекодирования):
        парсит 'Duration: 00:03:20.36' из stderr. Работает для m4a/aac/webm/ogg,
        которые mixer.Sound не умеет."""
        try:
            result = subprocess.run(
                [self.ffmpeg_exe(), "-i", str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
                creationflags=SUBPROC_NO_WINDOW
            )
            m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                          result.stderr.decode("utf-8", errors="replace"))
            if m:
                h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
                return h * 3600 + mn * 60 + s
        except Exception as e:
            log_error("[DURATION] ffmpeg probe", e)
        return None

    def _get_duration(self, file_path, track_info):
        """Длительность трека: сначала метаданные API (быстро, без ОЗУ),
        mixer.Sound — только для небольших файлов (30-сек превью и т.п.).

        Для превью-источников (deezer/itunes) наоборот: реальная длина файла
        точнее метаданных — API возвращает длительность ПОЛНОГО трека,
        а качаем 30-секундный отрезок (прогресс-бар врал на 90%)."""
        source = (track_info or {}).get("source", "")
        if source in ("deezer", "itunes"):
            # 1) точный проб файла (m4a Sound не грузит)
            d = self._probe_duration_ffmpeg(file_path)
            if d and d > 0:
                return d
            # 2) Sound для маленьких mp3-превью
            try:
                if os.path.exists(file_path) and os.path.getsize(file_path) <= MAX_SOUND_DURATION_BYTES:
                    snd = mixer.Sound(file_path)
                    length = snd.get_length()
                    del snd
                    return length
            except Exception:
                pass
        dur = 0
        try:
            dur = int((track_info or {}).get("duration", 0) or 0)
        except Exception:
            dur = 0
        if dur > 0:
            if dur >= 10000:
                return dur / 1000.0        # миллисекунды (все API, кроме Bandcamp)
            return float(dur)              # секунды (Bandcamp отдаёт секунды)
        # Метаданных нет: сначала ffmpeg-проб (не грузит файл в ОЗУ),
        # и только для совсем мелких файлов — mixer.Sound (декодирует целиком!)
        d = self._probe_duration_ffmpeg(file_path)
        if d and d > 0:
            return d
        try:
            if os.path.exists(file_path) and os.path.getsize(file_path) <= MAX_SOUND_DURATION_BYTES:
                snd = mixer.Sound(file_path)
                length = snd.get_length()
                del snd
                return length
        except Exception:
            pass
        return 0

    # ============================================================
    # ВОСПРОИЗВЕДЕНИЕ
    # ============================================================
    def _cache_mgr(self):
        """CacheManager лениво (без цикла импортов utils <-> cache_manager)."""
        if self._cache is None:
            try:
                from cache_manager import cache_manager
                self._cache = cache_manager
            except Exception:
                self._cache = False  # менеджер недоступен — защита отключается тихо
        return self._cache or None

    def _protect_current(self):
        """Играющий файл + исходник + EQ/конверт-варианты не должны вытесняться
        LRU, пока звучат (mixer.music стримит файл с диска)."""
        cm = self._cache_mgr()
        if not cm:
            return
        try:
            cm.protect(self._current_file)
            cm.protect(self._current_original)
        except Exception:
            pass

    def _unprotect_current(self):
        """Трек снят с воспроизведения — защита больше не нужна."""
        cm = self._cache_mgr()
        if cm:
            try:
                cm.unprotect_all()
            except Exception:
                pass

    def trim_cache(self):
        """Подрезать кэш по лимиту, НЕ стирая всё (v1.3.20). Аудио-кэш по
        умолчанию переживает перезапуск (config.cache.keep_audio_on_exit =
        True) — повтор свежих треков и избранного мгновенный и после
        закрытия плеера. Полный wipe (cleanup_all) остаётся для настройки
        «не хранить» и кнопки очистки в настройках."""
        try:
            from utils import cleanup_cache
            cleanup_cache()
        except Exception as e:
            log_error("trim_cache", e)

    def queue_next(self, file_path, track_info=None):
        """v1.4.6 gapless: ставит следующий файл в очередь mixer.music.queue() —
        SDL-mixer начинает его сам, без паузы в момент конца текущего трека.

        Условия: что-то уже играет (mixer.music.load уже был), файл существует
        и не маленький, эффекты скорости/тона ВЫКЛ (обработанный файл следующего
        трека заранее не существует — бесшовность только у «чистого» пути).
        Возвращает True/False. Очередь живёт до первого play_file/play_url/stop
        (там mixer.music.load/unload её сбрасывает) или до срабатывания."""
        try:
            if self._queued_next is not None:
                return False
            if not self.is_playing or self.is_paused:
                return False
            if self.speed_enabled():
                log_info("[GAPLESS] выключен: активны Speed/Pitch/EQ")
                return False
            if not file_path or not os.path.exists(file_path):
                return False
            if os.path.getsize(file_path) < 100 * 1024:
                return False
            mixer.music.queue(file_path)
            duration = 0
            try:
                duration = self._get_duration(file_path, track_info or {})
            except Exception:
                duration = 0
            self._queued_next = (file_path, dict(track_info or {}), duration)
            self._sdl_queue_pending = True  # v1.4.12: зеркало SDL-очереди
            log_info(f"[GAPLESS] очередь: {os.path.basename(file_path)}")
            return True
        except Exception as e:
            log_error("queue_next", e)
            self._queued_next = None
            return False

    def play_file(self, file_path, track_info=None):
        """Локальный файл (YouTube кэш). Возвращает True/False."""
        try:
            self._gen += 1  # инвалидируем колбэки от предыдущего трека
            self._queued_next = None  # v1.4.6: новая загрузка сбрасывает очередь gapless
            self._cleanup_current_file()
            if not file_path or not os.path.exists(file_path):
                log_error("[ERROR] Локальный файл не найден")
                return False

            self.current_track = track_info or {}
            fsize = os.path.getsize(file_path)
            if fsize < 100 * 1024:
                log_error(f"[ERROR] Локальный файл слишком мал ({fsize} байт)")
                return False

            file_to_play = file_path
            self._current_original = file_path
            if self.eq_enabled:
                eq_file = self.apply_eq(file_path)
                if eq_file and eq_file != file_path:
                    file_to_play = eq_file
            # v1.4.0: скорость/тон поверх EQ. Длительность меряем ДО обработки
            # (обработанный файл короче в speed_rate раз) — таймлайн остаётся
            # исходным, прогресс/текст песни не съезжают.
            self.duration = self._get_duration(file_to_play, self.current_track)
            speed_applied = False
            if self.speed_enabled():
                sp_file = self.apply_speed(file_to_play)
                speed_applied = (sp_file != file_to_play)
                if speed_applied:
                    file_to_play = sp_file

            self._current_file = file_to_play
            self._speed_rate_active = self._speed_active_for(speed_applied)
            self._protect_current()
            log_info(f"[PLAY] Локальный файл: {file_to_play} ({os.path.getsize(file_to_play)/1024/1024:.2f} MB)")
            print(f"[AUDIO] Воспроизведение: {os.path.basename(file_to_play)} ({os.path.getsize(file_to_play)/1024/1024:.2f} MB)")

            if not self._load_and_play(file_to_play):
                self.is_playing = False
                return False

            self.is_playing = True
            self.is_paused = False
            self.position = 0
            self._seek_offset = 0.0

            self._start_progress()
            log_info(f"[PLAY] ▶ {self.current_track.get('artist','')} - {self.current_track.get('title','')}")
            return True

        except Exception as e:
            log_error(f"[ERROR] {e}")
            print(f"[AUDIO] ОШИБКА: {e}")
            self.is_playing = False
            return False

    def play_url(self, url, track_info=None, progress_callback=None, cancel_check=None):
        """Скачивает и играет поток. Возвращает True | False | CANCELLED.
        cancel_check: функция без аргументов -> True означает «отменить загрузку»,
        это позволяет мгновенно переключиться на другой трек, не дожидаясь конца."""
        file_path = None
        try:
            self._gen += 1  # инвалидируем колбэки от предыдущего трека
            self._queued_next = None  # v1.4.6: новая загрузка сбрасывает очередь gapless
            self._cleanup_current_file()
            if not url:
                log_error("Пустой URL")
                return False

            self.current_track = track_info or {}
            source = self.current_track.get("source", "unknown")
            # v1.4.11 (аудит): id может прийти из импортированного плейлиста —
            # санитайзим, иначе имя кэш-файла может выйти за пределы кэша
            tid = safe_id(self.current_track.get("id"), "no_id")

            if source == "bandcamp":
                headers = BANDCAMP_HEADERS
            elif source == "soundcloud":
                headers = SOUNDCLOUD_HEADERS
            elif source == "ccmixter":
                headers = CCMIXTER_HEADERS
            else:
                headers = BROWSER_HEADERS

            filename = f"{source}_{tid}.mp3"
            file_path = os.path.join(self.cache_dir, filename)
            self._current_file = file_path

            if os.path.exists(file_path):
                fsize = os.path.getsize(file_path)
                if fsize >= MIN_SIZE:
                    log_info(f"[CACHE] {filename} ({fsize/1024/1024:.2f} MB)")
                else:
                    log_error(f"[CACHE] Битый файл ({fsize} байт), удаляем: {filename}")
                    os.remove(file_path)

            # SoundCloud часть треков отдаёт ТОЛЬКО через HLS: stream URL —
            # медиа-плейлист m3u8 (сегменты mp3 или AAC/fMP4). Собираем его
            # в файл до обычной скачки; дальше общий путь (sniff -> play/convert).
            if ".m3u8" in url.lower() and not os.path.exists(file_path):
                hres = self._download_hls(url, file_path, headers, cancel_check, progress_callback)
                if hres == CANCELLED:
                    return CANCELLED
                if not hres:
                    return False
            elif not os.path.exists(file_path):
                title = self.current_track.get('title', 'Unknown')
                log_info(f"[DOWNLOAD] {title} | Source: {source}")
                print(f"\n[AUDIO] === НАЧАЛО СКАЧИВАНИЯ ===")
                print(f"[AUDIO] Трек: {title}")
                print(f"[AUDIO] Источник: {source}")
                print(f"[AUDIO] URL: {url[:100]}...")

                resp = self._session.get(url, headers=headers, timeout=120, stream=True)
                content_type = resp.headers.get("Content-Type", "").lower()
                content_length = resp.headers.get("Content-Length")

                print(f"[AUDIO] HTTP: {resp.status_code}")
                print(f"[AUDIO] Content-Type: {content_type}")
                print(f"[AUDIO] Content-Length: {content_length}")
                log_info(f"[DOWNLOAD] HTTP {resp.status_code}, Type={content_type}, Length={content_length}")

                if resp.status_code not in (200, 206):
                    log_error(f"[ERROR] HTTP {resp.status_code}")
                    print(f"[AUDIO] ОШИБКА: HTTP {resp.status_code}")
                    resp.close()
                    return False

                real_url = url
                if "json" in content_type:
                    try:
                        json_data = resp.json()
                        print(f"[AUDIO] Получен JSON-ответ: {json_data}")
                        log_info(f"[DOWNLOAD] JSON-ответ: {json_data}")
                        if "url" in json_data:
                            real_url = json_data["url"]
                            print(f"[AUDIO] Извлечен URL из JSON: {real_url[:100]}...")
                            log_info(f"[DOWNLOAD] Реальный URL: {real_url[:80]}...")
                        else:
                            log_error("[ERROR] В JSON нет поля 'url'")
                            print(f"[AUDIO] ОШИБКА: В JSON нет поля 'url'. Ключи: {list(json_data.keys())}")
                            resp.close()
                            return False
                        resp.close()
                        resp = self._session.get(real_url, headers=headers, timeout=120, stream=True)
                        content_type = resp.headers.get("Content-Type", "").lower()
                        content_length = resp.headers.get("Content-Length")
                        print(f"[AUDIO] Второй ответ — HTTP: {resp.status_code}, Type: {content_type}, Length: {content_length}")
                        log_info(f"[DOWNLOAD] Второй запрос: HTTP {resp.status_code}, Type={content_type}")
                        if resp.status_code not in (200, 206):
                            log_error(f"[ERROR] Второй запрос вернул HTTP {resp.status_code}")
                            print(f"[AUDIO] ОШИБКА: Второй запрос HTTP {resp.status_code}")
                            resp.close()
                            return False
                    except Exception as e:
                        log_error(f"[ERROR] Ошибка парсинга JSON: {e}")
                        print(f"[AUDIO] ОШИБКА парсинга JSON: {e}")
                        try:
                            resp.close()
                        except:
                            pass
                        return False

                if any(bad in content_type for bad in ["text/html", "text/plain", "text/javascript"]):
                    peek = resp.raw.read(500)
                    text_peek = peek.decode("utf-8", errors="replace")[:200]
                    log_error(f"[ERROR] Сервер вернул {content_type} вместо аудио!")
                    print(f"[AUDIO] ОШИБКА: Сервер вернул {content_type}, а не аудио!")
                    print(f"[AUDIO] Ответ: {text_peek}")
                    resp.close()
                    return False

                if content_length and int(content_length) < MIN_SIZE:
                    log_error(f"[ERROR] Content-Length={content_length} байт (< {MIN_SIZE}). Блокировка.")
                    print(f"[AUDIO] ОШИБКА: Content-Length слишком мал ({content_length} байт).")
                    resp.close()
                    return False

                downloaded = 0
                with open(file_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                        # Отмена: пользователь выбрал другой трек — не тащим остаток
                        if cancel_check is not None:
                            try:
                                if cancel_check():
                                    resp.close()
                                    log_info("[DOWNLOAD] Отменено (выбран другой трек)")
                                    print("[AUDIO] Загрузка отменена")
                                    self._safe_remove(file_path)
                                    return CANCELLED
                            except Exception:
                                pass
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_callback:
                                try:
                                    progress_callback(downloaded)
                                except Exception:
                                    pass
                resp.close()

                if not os.path.exists(file_path):
                    log_error("[ERROR] Файл не появился на диске")
                    return False

                actual_size = os.path.getsize(file_path)
                print(f"[AUDIO] На диске: {actual_size/1024/1024:.2f} MB ({actual_size:,} байт)")
                log_info(f"[SAVE] На диске: {actual_size/1024/1024:.2f} MB")

                if actual_size < MIN_SIZE:
                    log_error(f"[ERROR] Файл слишком мал ({actual_size} байт < {MIN_SIZE})")
                    print(f"[AUDIO] ОШИБКА: Файл слишком мал ({actual_size} байт). Удаляем.")
                    os.remove(file_path)
                    return False

                # Проверка формата: принимаем mp3/m4a/ogg/wav/flac (iTunes отдаёт M4A!)
                with open(file_path, "rb") as f:
                    header = f.read(12)
                fmt = sniff_audio_format(header)
                if fmt is None:
                    log_error(f"[ERROR] Не аудио. Header: {header[:12]!r}")
                    print(f"[AUDIO] ОШИБКА: Не аудио. Начало: {header[:50]!r}")
                    os.remove(file_path)
                    return False
                print(f"[AUDIO] ✅ Аудио ({fmt}): {actual_size/1024/1024:.2f} MB")
                print(f"[AUDIO] === СКАЧИВАНИЕ ЗАВЕРШЕНО ===\n")
                # Файл остаётся в кэше — подрезаем кэш по LRU (лимит cache_limit_mb)
                try:
                    cleanup_cache()
                except Exception:
                    pass

            # EQ-версию кладём рядом, но исходник НЕ удаляем:
            # смена пресета EQ не должна заставлять перекачивать трек из сети.
            self._current_original = file_path
            if self.eq_enabled:
                eq_file = self.apply_eq(file_path)
                if eq_file and eq_file != file_path:
                    file_path = eq_file
                    self._current_file = file_path
            # v1.4.0: скорость/тон поверх EQ (длительность — исходного таймлайна)
            self.duration = self._get_duration(file_path, self.current_track)
            speed_applied = False
            if self.speed_enabled():
                sp_file = self.apply_speed(file_path)
                speed_applied = (sp_file != file_path)
                if speed_applied:
                    file_path = sp_file
                    self._current_file = file_path
            self._speed_rate_active = self._speed_active_for(speed_applied)
            self._protect_current()

            log_info(f"[PLAY] Загружаем: {file_path}")
            if not self._load_and_play(file_path):
                self.is_playing = False
                return False

            self.is_playing = True
            self.is_paused = False
            self.position = 0
            self._seek_offset = 0.0

            self._start_progress()
            log_info(f"[PLAY] ▶ {self.current_track.get('artist','')} - {self.current_track.get('title','')}")
            return True

        except Exception as e:
            log_error(f"[ERROR] {e}")
            print(f"[AUDIO] ОШИБКА: {e}")
            self.is_playing = False
            if file_path and os.path.exists(file_path):
                self._safe_remove(file_path)
            return False

    # ============================================================
    # ПРЕДЗАГРУЗКА (v1.4.0): скачать в кэш БЕЗ воспроизведения
    # ============================================================
    def prefetch_url(self, url, track_info=None, cancel_check=None, progress_callback=None):
        """Скачивает трек в кэш, НЕ трогая микшер (умный предзагрузчик следующего
        трека за N секунд до конца текущего). Файл кладётся атомарно (.pfpart ->
        os.replace), поэтому играющий/скачивающий параллельно процесс не видит
        мусор. Возвращает путь файла | CANCELLED | False."""
        if not url:
            return False
        track_info = track_info or {}
        source = track_info.get("source", "unknown")
        # v1.4.11 (аудит): санитайзим id — путь кэша не выходит наружу
        tid = safe_id(track_info.get("id"), "no_id")

        if source == "bandcamp":
            headers = BANDCAMP_HEADERS
        elif source == "soundcloud":
            headers = SOUNDCLOUD_HEADERS
        elif source == "ccmixter":
            headers = CCMIXTER_HEADERS
        else:
            headers = BROWSER_HEADERS

        file_path = os.path.join(self.cache_dir, f"{source}_{tid}.mp3")
        try:
            if os.path.exists(file_path) and os.path.getsize(file_path) >= MIN_SIZE:
                return file_path

            part_path = file_path + ".pfpart"

            # SoundCloud HLS-only треки: сегменты собирает _download_hls
            # (своя атомарная сборка через .part) — pfpart не нужен.
            if ".m3u8" in url.lower():
                res = self._download_hls(url, file_path, headers, cancel_check, progress_callback)
                return res if res is not True else file_path

            real_url = url
            resp = self._session.get(url, headers=headers, timeout=120, stream=True)
            try:
                if resp.status_code not in (200, 206):
                    log_error(f"[PREFETCH] HTTP {resp.status_code}: {url[:80]}")
                    resp.close()
                    return False
                content_type = resp.headers.get("Content-Type", "").lower()
                # JSON-редирект (тот же контракт, что в play_url)
                if "json" in content_type:
                    try:
                        real_url = resp.json().get("url")
                    except Exception:
                        real_url = None
                    resp.close()
                    if not real_url:
                        log_error("[PREFETCH] В JSON нет поля 'url'")
                        return False
                    resp = self._session.get(real_url, headers=headers, timeout=120, stream=True)
                    if resp.status_code not in (200, 206):
                        log_error(f"[PREFETCH] Второй запрос HTTP {resp.status_code}")
                        resp.close()
                        return False
                    content_type = resp.headers.get("Content-Type", "").lower()
                if any(bad in content_type for bad in ["text/html", "text/plain", "text/javascript"]):
                    log_error(f"[PREFETCH] Сервер отдал {content_type} вместо аудио")
                    resp.close()
                    return False
                content_length = resp.headers.get("Content-Length")
                if content_length and int(content_length) < MIN_SIZE:
                    log_error(f"[PREFETCH] Content-Length={content_length} — блокировка")
                    resp.close()
                    return False

                downloaded = 0
                with open(part_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                        if cancel_check is not None:
                            try:
                                if cancel_check():
                                    resp.close()
                                    log_info("[PREFETCH] Отменено (сменился трек)")
                                    self._safe_remove(part_path)
                                    return CANCELLED
                            except Exception:
                                pass
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_callback:
                                try:
                                    progress_callback(downloaded)
                                except Exception:
                                    pass
            finally:
                try:
                    resp.close()
                except Exception:
                    pass

            if not os.path.exists(part_path):
                return False
            size = os.path.getsize(part_path)
            if size < MIN_SIZE:
                log_error(f"[PREFETCH] Файл слишком мал ({size} байт)")
                self._safe_remove(part_path)
                return False
            with open(part_path, "rb") as f:
                header = f.read(12)
            if sniff_audio_format(header) is None:
                log_error(f"[PREFETCH] Не аудио. Header: {header[:12]!r}")
                self._safe_remove(part_path)
                return False

            # Атомарная публикация: если финальный файл появился параллельно
            # (пользователь кликнул трек и качает play_url) — не перетираем,
            # наша копия больше не нужна.
            if os.path.exists(file_path) and os.path.getsize(file_path) >= MIN_SIZE:
                self._safe_remove(part_path)
                return file_path
            try:
                os.replace(part_path, file_path)
            except OSError:
                # Windows: файл открыт mixer.music (играет параллельно) — ок
                self._safe_remove(part_path)
                return file_path if os.path.exists(file_path) else False
            log_info(f"[PREFETCH] Готово: {os.path.basename(file_path)} ({size/1024/1024:.2f} MB)")
            try:
                cleanup_cache()
            except Exception:
                pass
            return file_path
        except Exception as e:
            log_error("[PREFETCH] Ошибка", e)
            self._safe_remove(file_path + ".pfpart")
            return False

    def _safe_remove(self, path):
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception as e:
            log_error(f"[CLEANUP] Не удалось удалить {path}: {e}")

    # ============================================================
    # HLS-плейлисты (SoundCloud HLS-only треки)
    # ============================================================
    def _download_hls(self, playlist_url, file_path, headers, cancel_check=None, progress_callback=None):
        """Скачивает HLS-плейлист (m3u8) и склеивает сегменты в file_path.

        SoundCloud всё чаще не даёт прямой mp3 (progressive) — только
        media-плейлист: init-сегмент (#EXT-X-MAP) + сегменты (AAC/fMP4 или
        mp3-чанки). Склеиваем подряд: mp3-чанки играют сразу, fMP4 проходит
        обычный путь (sniff -> m4a -> конвертация в mp3 при загрузке).
        Возвращает True | False | CANCELLED."""
        try:
            print("[AUDIO] === СКАЧИВАНИЕ HLS ===")
            log_info(f"[HLS] Плейлист: {playlist_url[:90]}...")
            pl_text = self._hls_fetch_text(playlist_url, headers)
            if not pl_text:
                return False

            # master-плейлист: выбираем вариант с максимальным BANDWIDTH
            if "#EXT-X-STREAM-INF" in pl_text:
                variant = self._hls_pick_variant(pl_text, playlist_url)
                if not variant:
                    log_error("[HLS] master-плейлист без вариантов")
                    return False
                pl_text = self._hls_fetch_text(variant, headers)
                if not pl_text or "#EXT-X-STREAM-INF" in pl_text:
                    log_error("[HLS] не удалось получить media-плейлист")
                    return False

            segments = self._hls_parse_segments(pl_text, playlist_url)
            if not segments:
                log_error("[HLS] плейлист без сегментов")
                return False

            total = len(segments)
            log_info(f"[HLS] Сегментов: {total} (окно {HLS_WINDOW} параллельно)")
            written = 0
            cancelled = False

            # v1.3.34: сегменты качаются ПАРАЛЛЕЛЬНО окном из HLS_WINDOW,
            # в файл пишутся СТРОГО ПО ПОРЯДКУ (executor.map сохраняет порядок).
            # Раньше сегменты шли по одному: перегруженный/придушенный CDN
            # на каждое соединение — трек собирался часами.
            def _fetch_segment(seg_url):
                r = self._session.get(seg_url, headers=headers, timeout=30, stream=True)
                if r.status_code not in (200, 206):
                    r.close()
                    return None
                data = r.content      # сегмент мал (сотни KB) — целиком в память
                r.close()
                return data

            # Атомарная сборка: пишем в .part и переименовываем только при
            # успехе — если процесс убит посреди сборки (диспетчер задач,
            # выключение), в кэше не останется битого «готового» файла.
            part_path = file_path + ".part"
            with open(part_path, "wb") as f:
                with ThreadPoolExecutor(max_workers=HLS_WINDOW) as pool:
                    for start in range(0, total, HLS_WINDOW):
                        # Отмена между окнами: пользователь выбрал другой трек
                        if cancel_check is not None:
                            try:
                                if cancel_check():
                                    cancelled = True
                                    break
                            except Exception:
                                pass
                        window = segments[start:start + HLS_WINDOW]
                        datas = list(pool.map(_fetch_segment, window))
                        bad = next((i for i, d in enumerate(datas) if d is None), None)
                        if bad is not None:
                            log_error(f"[HLS] сегмент {start + bad + 1}/{total}: HTTP ошибка")
                            self._safe_remove(part_path)
                            return False
                        for d in datas:
                            f.write(d)
                            written += len(d)
                            if progress_callback:
                                try:
                                    progress_callback(written)
                                except Exception:
                                    pass
                        if cancel_check is not None:
                            try:
                                if cancel_check():
                                    cancelled = True
                                    break
                            except Exception:
                                pass

            if cancelled:
                log_info("[HLS] Отменено (выбран другой трек)")
                print("[AUDIO] Загрузка HLS отменена")
                self._safe_remove(part_path)
                return CANCELLED

            size = os.path.getsize(part_path) if os.path.exists(part_path) else 0
            if size < MIN_SIZE:
                log_error(f"[HLS] Файл слишком мал ({size} байт)")
                self._safe_remove(part_path)
                return False

            with open(part_path, "rb") as f:
                header = f.read(12)
            fmt = sniff_audio_format(header)
            if fmt is None:
                log_error(f"[HLS] Собранное не аудио. Header: {header[:12]!r}")
                self._safe_remove(part_path)
                return False

            os.replace(part_path, file_path)

            print(f"[AUDIO] ✅ HLS собран ({fmt}): {size / 1024 / 1024:.2f} MB")
            print("[AUDIO] === СКАЧИВАНИЕ ЗАВЕРШЕНО ===\n")
            log_info(f"[HLS] Готово: {os.path.basename(file_path)} ({fmt})")
            try:
                cleanup_cache()
            except Exception:
                pass
            return True
        except Exception as e:
            log_error(f"[HLS] Ошибка: {e}")
            print(f"[AUDIO] ОШИБКА HLS: {e}")
            self._safe_remove(file_path)
            self._safe_remove(file_path + ".part")
            return False

    def _hls_fetch_text(self, url, headers):
        """Скачивает текст плейлиста. None при ошибке."""
        try:
            r = self._session.get(url, headers=headers, timeout=30)
            if r.status_code != 200:
                log_error(f"[HLS] плейлист HTTP {r.status_code}")
                return None
            return r.text
        except Exception as e:
            log_error("[HLS] плейлист недоступен", e)
            return None

    def _hls_pick_variant(self, master_text, master_url):
        """Из master-плейлиста берёт URI варианта с максимальным BANDWIDTH."""
        best_uri, best_bw = None, -1
        lines = master_text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("#EXT-X-STREAM-INF"):
                m = re.search(r"BANDWIDTH=(\d+)", line)
                bw = int(m.group(1)) if m else 0
                for j in range(i + 1, len(lines)):
                    nxt = lines[j].strip()
                    if not nxt:
                        continue
                    if not nxt.startswith("#"):
                        if bw > best_bw:
                            best_bw, best_uri = bw, nxt
                        break
                    break  # атрибуты тега в одной строке: пустые строки пропускаем, комменты — нет
        if not best_uri:
            return None
        return urljoin(master_url, best_uri)

    def _hls_parse_segments(self, pl_text, base_url):
        """Сегменты плейлиста в порядке воспроизведения; init (#EXT-X-MAP) первым."""
        segments = []
        m = re.search(r'#EXT-X-MAP:URI="([^"]+)"', pl_text)
        if m:
            segments.append(m.group(1))
        for line in pl_text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                segments.append(line)
        return [u if u.startswith("http") else urljoin(base_url, u) for u in segments]

    def _start_progress(self):
        # v1.4.11: старый поток прогресса гасится поколением _gen в цикле
        # _track_progress (без join — тот мог бы подвесить GUI на полсекунды).
        self._stop_progress.clear()
        self._progress_thread = threading.Thread(target=self._track_progress, args=(self._gen,), daemon=True)
        self._progress_thread.start()

    def _track_progress(self, gen):
        self._was_busy = False
        ended_naturally = False
        prev_raw = None  # v1.4.6: сырая позиция микшера — детект границы очереди
        gap_since = None  # v1.4.12: момент первого busy=False при живой очереди
        # v1.4.11: gen == self._gen в условии — мгновенный повтор (replay_current)
        # поднимает поколение, и старый поток тихо уходит на следующем же тике,
        # не мешая новому (раньше два потока опрашивали один микшер)
        while not self._stop_progress.is_set() and gen == self._gen:
            if self.is_playing and not self.is_paused:
                if mixer.music.get_busy():
                    gap_since = None
                    self._was_busy = True
                    raw = mixer.music.get_pos()  # мс без учёта скорости
                    # v1.4.6 gapless: резкий сброс get_pos() при busy=True —
                    # SDL-mixer перешёл на файл из queue() БЕЗ паузы. Пользовательский
                    # seek даёт такой же скачок — отсекается окном _seek_guard_until.
                    if (self._queued_next is not None and prev_raw is not None
                            and raw < prev_raw - 500
                            and time.time() >= self._seek_guard_until):
                        qpath, qinfo, qdur = self._queued_next
                        self._queued_next = None
                        self._sdl_queue_pending = False  # v1.4.12: очередь потреблена
                        # сколько прозвучало предыдущего трека (сырое время в его
                        # собственном темпе — скорость тут всегда 1, gapless
                        # ставится только без эффектов)
                        self.last_played_seconds = prev_raw / 1000.0
                        self.current_track = qinfo
                        self._current_file = qpath
                        self._current_original = qpath
                        self.duration = qdur or 0
                        self._speed_rate_active = 1.0
                        self._seek_offset = 0.0
                        self.position = raw / 1000.0
                        prev_raw = raw
                        log_info("[GAPLESS] переход на файл из очереди")
                        cb = getattr(self, "on_track_switched", None)
                        if callable(cb):
                            try:
                                cb()
                            except Exception as e:
                                log_error("on_track_switched", e)
                        continue
                    self.position = raw / 1000.0 * getattr(self, "_speed_rate_active", 1.0) + self._seek_offset
                    prev_raw = raw
                else:
                    # Музыка не играет, но флаг is_playing ещё стоит и это не пауза —
                    # трек завершился сам. _was_busy отсекает паузу до старта и паузу.
                    if self._was_busy:
                        # v1.4.12 FIX «loop скипается»: на границе очереди SDL-mixer
                        # даёт короткий провал busy=False (end-хук -> запуск queued
                        # файла) — на реальных аудио-бэкендах он дольше одного тика
                        # опроса. Объявлять «конец трека» в этот момент нельзя:
                        # on_track_end перезапускал песню посреди бесшовного перехода
                        # (слышимый глитч), а при неудаче replay гнал полный конвейер
                        # заново. Ждём: миксер сам заведёт файл из очереди, и на
                        # следующем тике сработает штатный детект перехода выше.
                        if self._queued_next is not None:
                            if gap_since is None:
                                gap_since = time.time()
                            if time.time() - gap_since < _QUEUE_GAP_GRACE_S:
                                time.sleep(0.05)
                                continue
                            # очередь так и не завелась за окно — считаем честным
                            # концом и гасим зеркала, чтобы не зациклить ожидание
                            log_info("[GAPLESS] queued-файл не завёлся за окно ожидания — конец трека")
                            self._queued_next = None
                            self._sdl_queue_pending = False
                            gap_since = None
                        self.is_playing = False
                        self.is_paused = False
                        if self._queued_next is None:
                            self.position = 0
                        self.last_played_seconds = self.position or self.last_played_seconds
                        ended_naturally = True
                        log_info("[PLAY] Трек завершен")
                        break
            time.sleep(0.5)

        # Уведомляем GUI о завершении трека (автопереход к следующему).
        # gen-проверка: если после естественного конца уже начали другой трек
        # (гонка «конец + ручной клик»), старый колбэк должен молчать.
        if ended_naturally and gen == self._gen and callable(getattr(self, "on_track_end", None)):
            try:
                self.on_track_end()
            except Exception as e:
                log_error("on_track_end", e)

    def replay_current(self):
        """v1.4.11: мгновенный повтор уже загруженного файла (🔁 повтор трека).

        mixer.music.play() перезапускает текущий стрим с нуля — без выгрузки,
        без повторного EQ/ffprobe и без полного конвейера play_file. Раньше
        повтор трека гонял весь путь заново (кэш-проверки, обработка, загрузка)
        и между кругами стояла пауза — «словно песня перекачивается».
        False = файл не загружен, вызывающий откатывается на play_track.
        v1.4.12: play() НЕ сбрасывает queued-файл SDL (стенд: Mix_PlayMusic
        оставляет next-music висеть), поэтому если очередь была — маркер
        восстанавливается, иначе цепь бесшовного повтора терялась: SDL заводил
        queued-файл «молча», детект перехода его не видел, а следующий конец
        трека объявлялся концом очереди (скип/стоп через несколько повторений)."""
        if not self._current_file or not os.path.exists(self._current_file):
            return False
        try:
            self._gen += 1               # колбэки и старый поток прогресса гаснут
            mixer.music.play()           # rewind + play того же стрима (очередь SDL живёт)
            self.position = 0
            self._seek_offset = 0.0
            self.last_played_seconds = 0.0
            self._was_busy = True
            self.is_playing = True
            self.is_paused = False
            # v1.4.12: очередь в SDL осталась (play() её не трогает) — восстанавливаем
            # python-маркер под тот же файл, чтобы детект границы продолжил цепь
            if self._sdl_queue_pending and self._queued_next is None:
                self._queued_next = (self._current_file,
                                     dict(self.current_track or {}),
                                     self.duration or 0)
            self._protect_current()
            self._start_progress()
            log_info("[PLAY] Повтор трека (мгновенный, файл уже в микшере)")
            return True
        except Exception as e:
            log_error("Replay", e)
            return False

    @property
    def loaded_file(self):
        """Файл, загруженный в микшер прямо сейчас (для бесшовного повтора
        трека в gapless-очереди — тот же обработанный EQ файл, v1.4.11)."""
        return self._current_file

    def rebuild_queue_for_mode(self, queue_path=None, queue_info=None):
        """v1.4.12: пересобрать очередь gapless БЕЗ потери позиции.

        Зачем: queued-файл SDL не заменить без перезагрузки микшера
        (Mix_PlayMusic его даже не сбрасывает). Если пользователь сменил режим
        повтора в середине трека, а очередь уже стояла — по концу трека SDL
        честно завёл бы СТАРЫЙ файл: «🔁 повтор трека» играл следующий трек
        списка («песня скипается»), и наоборот.

        Как: stop -> unload -> load(тот же файл) -> play(start=pos) ->
        queue(новый файл). Подмена ~ десятки мс, ухо слышит только нулевой
        щелчок; позиция сохраняется через play(start=). Пауза восстанавливается.
        """
        try:
            cur = self._current_file
            if not cur or not os.path.exists(cur):
                return False
            pos = self.get_position()
            was_paused = self.is_paused
            self._gen += 1                  # старый поток прогресса гаснет
            self._queued_next = None
            self._sdl_queue_pending = False
            mixer.music.stop()
            mixer.music.unload()
            mixer.music.load(cur)
            mixer.music.play(start=max(0.0, pos))
            if queue_path and os.path.exists(queue_path):
                try:
                    mixer.music.queue(queue_path)
                    try:
                        dur = self._get_duration(queue_path, queue_info or {})
                    except Exception:
                        dur = 0
                    self._queued_next = (queue_path, dict(queue_info or {}), dur)
                    self._sdl_queue_pending = True
                except Exception as e:
                    log_error("rebuild queue", e)
                    self._queued_next = None
                    self._sdl_queue_pending = False
            # play(start=) обнуляет get_pos() — как после seek(): окно отсекает
            # ложный детект «перехода очереди» на следующем тике
            self._seek_guard_until = time.time() + 1.0
            self._seek_offset = 0.0
            self.position = pos
            self._was_busy = True
            self.is_playing = True
            self.is_paused = False
            if was_paused:
                mixer.music.pause()
                self.is_paused = True
            self._protect_current()
            self._start_progress()
            log_info(f"[GAPLESS] очередь пересобрана: "
                     f"{os.path.basename(queue_path) if queue_path else '—'} (pos={pos:.1f}s)")
            return True
        except Exception as e:
            log_error("rebuild_queue_for_mode", e)
            return False

    def pause(self):
        if not self.is_playing:
            return
        try:
            if self.is_paused:
                mixer.music.unpause()
                self.is_paused = False
                log_info("[PLAY] Возобновлено")
            else:
                mixer.music.pause()
                self.is_paused = True
                log_info("[PLAY] Пауза")
        except Exception as e:
            log_error("Pause", e)

    def stop(self):
        try:
            self._stop_progress.set()
            self._queued_next = None  # v1.4.6: очередь gapless умирает вместе с воспроизведением
            self._sdl_queue_pending = False  # v1.4.12: unload() стирает её и в SDL
            mixer.music.stop()
            mixer.music.unload()
            self.is_playing = False
            self.is_paused = False
            self.position = 0
            self._seek_offset = 0.0
            # Файл выгружен из микшера — его снова можно вытеснять из кэша (v1.3.20)
            self._unprotect_current()
            log_info("[PLAY] Остановлено")
        except Exception as e:
            log_error("Stop", e)

    def set_volume(self, vol):
        self.volume = max(0.0, min(1.0, vol))
        try:
            mixer.music.set_volume(self.volume)
        except Exception as e:
            log_error("Volume", e)

    def seek(self, pos_sec):
        try:
            if not self.is_playing:
                return
            new_pos = max(0.0, float(pos_sec))
            # v1.4.0: seek() получает позицию в ИСХОДНОМ таймлайне трека;
            # SDL стримит обработанный файл (короче в _speed_rate_active раз).
            rate = getattr(self, "_speed_rate_active", 1.0)
            mixer.music.set_pos(new_pos / rate)
            self._seek_offset = new_pos - (mixer.music.get_pos() / 1000.0) * rate
            self.position = new_pos
            # v1.4.6 gapless: скачок позиции после seek не есть переход очереди —
            # детект границы очереди замолчит секунду после перемотки
            self._seek_guard_until = time.time() + 1.0
            log_info(f"[PLAY] Перемотка на {new_pos:.1f} сек (offset={self._seek_offset:.2f}, rate={rate})")
        except Exception as e:
            log_error("Seek", e)

    def get_position(self):
        """Точная позиция БЕЗ ожидания тика прогресс-потока (v1.3.19).

        Раньше UI читал self.position, который фоновый поток обновлял раз в
        0.5 сек — текст песни отставал до ~1 сек (0.5 поток + 0.5 тик UI).
        Пока музыка играет, mixer.music.get_pos() читается напрямую: это
        дешёвый вызов SDL (счётчик микшера), потокобезопасный как уже
        используемый в _track_progress; пауза его замораживает, поэтому при
        паузе/тишине возвращаем накопленное self.position."""
        if self.is_playing and not self.is_paused:
            try:
                if mixer.music.get_busy():
                    # v1.4.0: позиция микшера — в таймлайне обработанного файла;
                    # масштабируем в исходный таймлайн трека (текст песни/прогресс).
                    # getattr: поле появилось в v1.4.0 — старые экземпляры/стабы
                    # без него означают rate 1.0
                    rate = getattr(self, "_speed_rate_active", 1.0)
                    return max(0.0, mixer.music.get_pos() / 1000.0 * rate + self._seek_offset)
            except Exception:
                pass
        return self.position

    def swap_file(self, new_file, rate=None):
        """Подмена файла на лету (смена EQ или скорости во время игры)
        С СОХРАНЕНИЕМ ПОЗИЦИИ в исходном таймлайне.

        rate=None — темп играющего файла не меняется (живая смена EQ);
        число — новый темп микшера (смена скорости/тона): старт в
        обработанном таймлайне pos/rate, offset компенсирует разницу.
        Декодер SDL при play(start=) сам ставит стрим на нужный фрейм,
        get_pos() обнуляется — offset работает как после seek()."""
        if not new_file or not os.path.exists(new_file):
            return False
        pos = self.get_position()
        was_paused = self.is_paused
        if rate is None:
            rate = self._speed_rate_active
        try:
            mixer.music.stop()
            mixer.music.unload()
            mixer.music.load(new_file)
            mixer.music.play(start=max(0.0, pos / max(0.01, rate)))
            self._speed_rate_active = max(0.01, rate)
            self._seek_offset = pos
            self.position = pos
            if was_paused:
                mixer.music.pause()
            self._current_file = new_file
            log_info(f"[SPEED/EQ] Подмена файла на лету с {pos:.1f} сек (rate={self._speed_rate_active}, пауза={was_paused})")
            return True
        except Exception as e:
            log_error("Swap file", e)
            return False

    def swap_eq_file(self, new_file):
        """Совместимая обёртка: подмена EQ-варианта с сохранением позиции."""
        return self.swap_file(new_file, rate=None)

    def get_progress(self):
        # живая позиция (v1.3.19): перемотка ±10 с и прогресс-бар больше не
        # пляшут по 0.5-секундному устареванию фонового потока
        return self.get_position(), self.duration

    def get_progress_str(self):
        def fmt(s):
            m = int(s) // 60
            sec = int(s) % 60
            return f"{m}:{sec:02d}"
        # живая позиция: пока играет — без устаревания полсекундного потока
        return f"{fmt(self.get_position())} / {fmt(self.duration)}"

    def cleanup_all(self):
        try:
            self.stop()
            removed = 0
            total_mb = 0
            for f in os.listdir(self.cache_dir):
                fpath = os.path.join(self.cache_dir, f)
                if os.path.isfile(fpath):
                    size = os.path.getsize(fpath)
                    os.remove(fpath)
                    removed += 1
                    total_mb += size / (1024 * 1024)
            log_info(f"[CLEANUP] Удалено {removed} файлов ({total_mb:.1f} MB) из кэша")
            print(f"[AUDIO] Очистка кэша: удалено {removed} файлов ({total_mb:.1f} MB)")
        except Exception as e:
            log_error(f"[CLEANUP] Ошибка очистки кэша: {e}")

    def cleanup(self):
        self.stop()
        try:
            mixer.quit()
            pygame.quit()
        except:
            pass
        log_info("AudioPlayer очищен")
