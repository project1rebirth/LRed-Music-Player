"""
Чистый экспорт трека на диск (v1.4.0): MP3/OGG с тегами и обложкой.

ПКМ по треку -> «Сохранить на диск...»: закэшированный файл (или свежескачанный)
переносится на выбранное пользователем место (флешка для машины/телефона):
- MP3: теги ID3v2.3 (артист, название, альбом, год, жанр) + обложка APIC;
- OGG: Vorbis-комментарии + обложка METADATA_BLOCK_PICTURE;
- обложка берётся из кэша обложек плеера (jpg/png);
- если исходник уже в нужном формате — аудио копируется байт-в-байт,
  перекодирования и потери качества нет; иначе ffmpeg (imageio-ffmpeg).

Пайплайн: (аудио через ffmpeg/copy) -> (теги+обложка через mutagen).
mutagen отсутствует (нестандартная сборка) — теги пишет сам ffmpeg
(-metadata), обложка тогда только у MP3 (attached_pic).

Все функции потокобезопасны (зовутся из worker-потоков) и не трогают Tk.
"""
import os
import re
import shutil
import subprocess

# v1.4.3: экспорт/пробинг ffmpeg на Windows без вылезающего окна CMD
SUBPROC_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

from utils import log_info, log_error

try:
    from imageio_ffmpeg import get_ffmpeg_exe as _get_ffmpeg_exe
except Exception:  # pragma: no cover — imageio-ffmpeg в сборке всегда есть
    _get_ffmpeg_exe = None

# mutagen — мягкая зависимость (v1.4.0): пишет теги+обложку для MP3 и OGG.
try:
    import mutagen
    from mutagen.id3 import ID3, TIT2, TPE1, TALB, TDRC, TCON, APIC
    from mutagen.flac import Picture
    from mutagen.oggvorbis import OggVorbis
    _HAS_MUTAGEN = True
except Exception:
    _HAS_MUTAGEN = False


_SANITIZE = re.compile(r'[\\/:*?"<>|\r\n\t]+')
_MAX_TAGS = 120


def safe_name(text, fallback="track"):
    """Имя файла без символ-мусора; длина ограничена (флешки FAT32).
    v1.4.11 (аудит): с краёв срезаются и пробелы, и точки — «../../x»
    после вырезания слэшей не оставляет имени из одних точек/пробелов
    (Windows такие имена вообще не принимает)."""
    text = _SANITIZE.sub(" ", (text or "").strip())
    text = re.sub(r"\s+", " ", text).strip().strip(" .")
    return (text or fallback)[:_MAX_TAGS]


def _probe_duration(ffmpeg, path):
    """Длительность из контейнера (парсинг stderr) — для лога/проверки."""
    try:
        r = subprocess.run([ffmpeg, "-i", str(path)], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=20,
                           creationflags=SUBPROC_NO_WINDOW)
        m = None
        import re as _r
        m = _r.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)",
                      r.stderr.decode("utf-8", errors="replace"))
        if m:
            h, mn, s = int(m.group(1)), int(m.group(2)), float(m.group(3))
            return h * 3600 + mn * 60 + s
    except Exception:
        pass
    return None


def export_track(src_path, dest_path, meta=None, cover_path=None,
                 ffmpeg_exe=None, progress=None):
    """Экспорт закэшированного трека с тегами и обложкой.

    src_path: файл из кэша (mp3/m4a/webm/ogg/flac/wav);
    dest_path: куда сохранить (.mp3 или .ogg — выбирает пользователь);
    meta: {"artist","title","album","year","genre"} (что знаем — то пишем);
    cover_path: картинка обложки (jpg/png) из кэша обложек | None;
    ffmpeg_exe: путь к ffmpeg (по умолчанию imageio-ffmpeg);
    progress(stage) — колбэк со строкой стадии («copy»/«convert»/«tags»).

    Возвращает путь dest_path | None (не молчим — exception.log + returncode)."""
    meta = meta or {}
    src_path = os.path.abspath(src_path)
    dest_path = os.path.abspath(dest_path)
    if not os.path.exists(src_path):
        log_error(f"[EXPORT] Исходник не найден: {src_path}")
        return None
    ext = os.path.splitext(dest_path)[1].lower()
    if ext not in (".mp3", ".ogg"):
        log_error(f"[EXPORT] Поддерживаются только MP3/OGG, а не {ext!r}")
        return None
    if os.path.abspath(src_path) == dest_path:
        log_error("[EXPORT] Источник и назначение совпадают")
        return None

    if ffmpeg_exe is None and _get_ffmpeg_exe is not None:
        try:
            ffmpeg_exe = _get_ffmpeg_exe()
        except Exception as e:
            log_error("[EXPORT] ffmpeg недоступен", e)
            return None
    if ffmpeg_exe is None:
        return None

    os.makedirs(os.path.dirname(dest_path) or ".", exist_ok=True)
    tmp_path = dest_path + ".expart"

    src_ext = os.path.splitext(src_path)[1].lower()
    same_fmt = src_ext == ext

    # ---- ШАГ 1: аудио (copy без потерь, если формат совпал) ----
    try:
        if same_fmt:
            if callable(progress):
                progress("copy")
            shutil.copyfile(src_path, tmp_path)
            log_info(f"[EXPORT] Копия без перекодирования: {os.path.basename(src_path)}")
        else:
            if callable(progress):
                progress("convert")
            # -f обязателен: временный файл имеет суффикс .expart — по нему
            # ffmpeg не угадает муксер (mp3/ogg)
            cmd = [ffmpeg_exe, "-y", "-i", src_path, "-vn", "-f",
                   "mp3" if ext == ".mp3" else "ogg"]
            if ext == ".mp3":
                cmd += ["-ar", "44100", "-ac", "2", "-b:a", "192k"]
            else:
                cmd += ["-ar", "44100", "-ac", "2", "-q:a", "6"]
            # Теги сразу с ffmpeg — работает даже без mutagen
            tags = {
                "artist": (meta.get("artist") or "")[:_MAX_TAGS],
                "title": (meta.get("title") or "")[:_MAX_TAGS],
                "album": (meta.get("album") or "")[:_MAX_TAGS],
                "date": str(meta.get("year") or "")[:4],
                "genre": (meta.get("genre") or "")[:_MAX_TAGS],
            }
            for k, v in tags.items():
                if v:
                    cmd += ["-metadata", f"{k}={v}"]
            cmd += [tmp_path]
            r = subprocess.run(cmd, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, timeout=300,
                               creationflags=SUBPROC_NO_WINDOW)
            if r.returncode != 0:
                err = r.stderr.decode("utf-8", errors="replace")[:200]
                log_error(f"[EXPORT] ffmpeg: {err}")
                _safe_rm(tmp_path)
                return None
            log_info(f"[EXPORT] Конвертация {src_ext} -> {ext} готова")

        # ---- ШАГ 2: теги + обложка (mutagen) ----
        if callable(progress):
            progress("tags")
        if _HAS_MUTAGEN:
            _apply_tags_mutagen(tmp_path, ext, meta, cover_path)
        elif cover_path and ext == ".mp3" and ffmpeg_exe:
            # запасной путь без mutagen: обложка attached_pic прямо ffmpeg'ом
            _attach_cover_ffmpeg(ffmpeg_exe, tmp_path, cover_path)

        if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) < 10 * 1024:
            log_error("[EXPORT] Результат отсутствует/слишком мал")
            _safe_rm(tmp_path)
            return None

        os.replace(tmp_path, dest_path)
        dur = _probe_duration(ffmpeg_exe, dest_path)
        log_info(f"[EXPORT] Сохранено: {dest_path} "
                 f"({os.path.getsize(dest_path)/1024/1024:.2f} MB"
                 + (f", {int(dur)}s" if dur else "") + ")")
        return dest_path
    except Exception as e:
        log_error("[EXPORT] Ошибка", e)
        _safe_rm(tmp_path)
        return None


def _safe_rm(path):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def _cover_bytes(cover_path):
    """Байты обложки + mime (jpg/png/webp). None — не картинка."""
    try:
        with open(cover_path, "rb") as f:
            data = f.read()
    except Exception:
        return None, None
    if not data or len(data) < 100:
        return None, None
    head = data[:12]
    if head[:3] == b"\xff\xd8\xff":
        return data, "image/jpeg"
    if head[:4] == b"\x89PNG":
        return data, "image/png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return data, "image/webp"
    return None, None


def _apply_tags_mutagen(path, ext, meta, cover_path):
    """Теги и обложка через mutagen: MP3 -> ID3v2.3, OGG -> Vorbis-комментарии."""
    artist = (meta.get("artist") or "")[:_MAX_TAGS]
    title = (meta.get("title") or "")[:_MAX_TAGS]
    album = (meta.get("album") or "")[:_MAX_TAGS]
    year = str(meta.get("year") or "")[:4]
    genre = (meta.get("genre") or "")[:_MAX_TAGS]
    cdata, cmime = _cover_bytes(cover_path) if cover_path else (None, None)

    if ext == ".mp3":
        try:
            try:
                tags = ID3(path)
            except Exception:
                tags = ID3()
            if title:
                tags.setall("TIT2", [TIT2(encoding=3, text=title)])
            if artist:
                tags.setall("TPE1", [TPE1(encoding=3, text=artist)])
            if album:
                tags.setall("TALB", [TALB(encoding=3, text=album)])
            if year:
                tags.setall("TDRC", [TDRC(encoding=3, text=year)])
            if genre:
                tags.setall("TCON", [TCON(encoding=3, text=genre)])
            if cdata and cmime:
                tags.setall("APIC", [APIC(encoding=3, mime=cmime, type=3,
                                          desc="Cover", data=cdata)])
            tags.save(path, v2_version=3)
            log_info(f"[EXPORT] ID3-теги записаны (обложка: {'да' if cdata else 'нет'})")
            return True
        except Exception as e:
            log_error("[EXPORT] mutagen ID3", e)
            return False
    elif ext == ".ogg":
        try:
            audio = OggVorbis(path)
            if title:
                audio["title"] = [title]
            if artist:
                audio["artist"] = [artist]
            if album:
                audio["album"] = [album]
            if year:
                audio["date"] = [year]
            if genre:
                audio["genre"] = [genre]
            if cdata:
                pic = Picture()
                pic.data = cdata
                pic.mime = cmime or "image/jpeg"
                pic.type = 3  # front cover
                pic.width = pic.height = 0
                pic.depth = pic.colors = 0
                import base64
                audio["metadata_block_picture"] = [
                    base64.b64encode(pic.write()).decode("ascii")]
            audio.save()
            log_info(f"[EXPORT] Vorbis-теги записаны (обложка: {'да' if cdata else 'нет'})")
            return True
        except Exception as e:
            log_error("[EXPORT] mutagen OggVorbis", e)
            return False
    return False


def _attach_cover_ffmpeg(ffmpeg_exe, path, cover_path):
    """Запасное вшивание обложки в MP3 (нет mutagen): attached_pic."""
    tmp = path + ".cov.mp3"
    try:
        r = subprocess.run(
            [ffmpeg_exe, "-y", "-i", path, "-i", cover_path,
             "-map", "0:a", "-map", "1:0", "-c:a", "copy", "-c:v", "copy",
             "-id3v2_version", "3",
             "-metadata:s:v", "title=Album cover",
             "-metadata:s:v", "comment=Cover (front)",
             "-disposition:v", "attached_pic", tmp],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
            creationflags=SUBPROC_NO_WINDOW)
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 10 * 1024:
            os.replace(tmp, path)
            log_info("[EXPORT] Обложка вшита ffmpeg'ом")
            return True
        log_error("[EXPORT] ffmpeg cover attach не удался")
    except Exception as e:
        log_error("[EXPORT] cover attach", e)
    finally:
        _safe_rm(tmp)
    return False
