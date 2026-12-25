#!/usr/bin/env python3
"""Оффлайн-стенд yt_alt_api + интеграции alt-бэкенда в youtube_api (v1.4.10).

Проверяет: извлечение video id, нормализацию баз, выбор лучшего аудио,
парсинг ответов Cobalt/Invidious/Piped (мок requests), диспетчер resolve_audio,
скачивание через _try_alt_download (мок сети/ffmpeg/отмена/заглушка/чистка),
наличие i18n-ключей и конфиг-ключей в main.py.
Запуск: python3 scripts/test_yt_alt.py
"""
import os
import sys
import tempfile
import unittest
from unittest import mock
from unittest.mock import MagicMock, patch

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "music_player")
sys.path.insert(0, os.path.abspath(REPO))

import yt_alt_api  # noqa: E402
import youtube_api  # noqa: E402
from utils import CANCELLED  # noqa: E402


class TestIdsAndBase(unittest.TestCase):
    def test_extract_video_id(self):
        vid = "dQw4w9WgXcQ"
        for u in (f"https://www.youtube.com/watch?v={vid}&t=42",
                  f"https://youtu.be/{vid}",
                  f"https://www.youtube.com/shorts/{vid}",
                  f"https://www.youtube.com/embed/{vid}",
                  f"https://music.youtube.com/watch?v={vid}",
                  vid):
            self.assertEqual(yt_alt_api.extract_video_id(u), vid, u)
        self.assertIsNone(yt_alt_api.extract_video_id("https://example.com/x"))
        self.assertIsNone(yt_alt_api.extract_video_id(""))
        self.assertIsNone(yt_alt_api.extract_video_id(None))

    def test_normalize_base(self):
        self.assertEqual(yt_alt_api.normalize_base("https://inst.example/"),
                         "https://inst.example")
        self.assertEqual(yt_alt_api.normalize_base("inst.example"),
                         "https://inst.example")
        self.assertEqual(yt_alt_api.normalize_base(""), "")
        self.assertEqual(yt_alt_api.normalize_base(None), "")


class TestBestAudio(unittest.TestCase):
    def test_prefers_mp4_then_bitrate(self):
        fmts = [
            {"mimeType": "audio/webm; codecs=\"opus\"", "bitrate": 160000, "url": "http://webm"},
            {"mimeType": "audio/mp4; codecs=\"mp4a\"", "bitrate": 128000, "url": "http://m4a-lo"},
            {"mimeType": "audio/mp4; codecs=\"mp4a\"", "bitrate": 192000, "url": "http://m4a-hi"},
        ]
        self.assertEqual(yt_alt_api._best_audio(fmts), "http://m4a-hi")

    def test_falls_back_to_non_mp4(self):
        fmts = [{"type": "audio/webm", "bitrate": 5000, "url": "http://webm"}]
        self.assertEqual(yt_alt_api._best_audio(fmts), "http://webm")

    def test_empty_and_noise(self):
        self.assertIsNone(yt_alt_api._best_audio([]))
        self.assertIsNone(yt_alt_api._best_audio([{"mimeType": "video/mp4", "url": "v"}]))
        self.assertIsNone(yt_alt_api._best_audio(None))


def _resp(json_data=None, status=200):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = json_data if json_data is not None else {}
    return r


class TestCobalt(unittest.TestCase):
    def test_tunnel_returns_mp3(self):
        with patch("requests.post", return_value=_resp(
                {"status": "tunnel", "url": "https://t/x.mp3"})) as p:
            ext, url = yt_alt_api.resolve_cobalt(
                "https://youtu.be/dQw4w9WgXcQ", base="cobalt.example", api_key="K1")
        self.assertEqual((ext, url), (".mp3", "https://t/x.mp3"))
        args, kwargs = p.call_args
        self.assertEqual(args[0], "https://cobalt.example/")
        self.assertEqual(kwargs["headers"].get("Authorization"), "Api-Key K1")
        self.assertEqual(kwargs["json"]["downloadMode"], "audio")
        self.assertEqual(kwargs["json"]["audioFormat"], "mp3")

    def test_redirect_and_stream(self):
        for st in ("redirect", "stream"):
            with patch("requests.post", return_value=_resp(
                    {"status": st, "url": "https://t/a"})):
                self.assertEqual(yt_alt_api.resolve_cobalt("u"), (".mp3", "https://t/a"))

    def test_error_and_local_processing(self):
        with patch("requests.post", return_value=_resp(
                {"status": "error", "error": {"code": "error.api.auth.jwt.missing"}})):
            self.assertEqual(yt_alt_api.resolve_cobalt("u"), (None, None))
        with patch("requests.post", return_value=_resp(
                {"status": "local-processing", "url": "x"})):
            self.assertEqual(yt_alt_api.resolve_cobalt("u"), (None, None))
        with patch("requests.post", side_effect=IOError("net down")):
            self.assertEqual(yt_alt_api.resolve_cobalt("u"), (None, None))


class TestInvidiousPiped(unittest.TestCase):
    def test_invidious(self):
        data = {"adaptiveFormats": [
            {"type": "audio/webm", "bitrate": 160000, "url": "http://w"},
            {"type": "audio/mp4", "bitrate": 129000, "url": "http://m"},
            {"type": "video/mp4", "bitrate": 900000, "url": "http://vid"},
        ]}
        with patch("requests.get", return_value=_resp(data)) as g:
            ext, url = yt_alt_api.resolve_invidious(
                "dQw4w9WgXcQ", "https://inv.example/")
        self.assertEqual((ext, url), (".m4a", "http://m"))
        self.assertEqual(g.call_args[0][0],
                         "https://inv.example/api/v1/videos/dQw4w9WgXcQ")

    def test_piped(self):
        data = {"audioStreams": [
            {"mimeType": "audio/mp4", "bitrate": 128000, "url": "http://m"},
            {"mimeType": "audio/webm", "bitrate": 160000, "url": "http://w"},
        ]}
        with patch("requests.get", return_value=_resp(data)) as g:
            ext, url = yt_alt_api.resolve_piped("dQw4w9WgXcQ", "https://piped.example")
        self.assertEqual((ext, url), (".m4a", "http://m"))
        self.assertEqual(g.call_args[0][0], "https://piped.example/streams/dQw4w9WgXcQ")

    def test_no_instance_url(self):
        self.assertEqual(yt_alt_api.resolve_invidious("id", ""), (None, None))
        self.assertEqual(yt_alt_api.resolve_piped("id", ""), (None, None))


class TestDispatcher(unittest.TestCase):
    def test_unknown_backend_raises(self):
        with self.assertRaises(ValueError):
            yt_alt_api.resolve_audio("u", "newpipe")

    def test_network_error_silent(self):
        with patch("requests.post", side_effect=IOError("down")):
            self.assertEqual(yt_alt_api.resolve_audio("u", "cobalt", "b"), (None, None))

    def test_bad_url_for_frontend(self):
        self.assertEqual(
            yt_alt_api.resolve_audio("https://example.com/x", "piped", "https://p"),
            (None, None))


class _FakeStream:
    """Мок requests.get(..., stream=True) с чанками и content-length."""

    def __init__(self, chunks, content_length):
        self._chunks = chunks
        self.headers = {"content-length": str(content_length)}
        self.status_code = 200

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        return iter(self._chunks)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestTryAltDownload(unittest.TestCase):
    def setUp(self):
        self.api = youtube_api.YouTubeAPI()
        self.api.alt_backend = "cobalt"
        self.api.alt_base = "https://cobalt.example"
        self.api.alt_key = ""
        self.tmp = tempfile.mkdtemp()
        self.base = os.path.join(self.tmp, "track")

    def tearDown(self):
        for f in os.listdir(self.tmp):
            os.remove(os.path.join(self.tmp, f))
        os.rmdir(self.tmp)

    def test_resolve_fail_returns_none(self):
        with patch("yt_alt_api.resolve_audio", return_value=(None, None)):
            self.assertIsNone(self.api._try_alt_download("u", self.base))

    def test_cobalt_mp3_downloaded(self):
        big = b"x" * (200 * 1024)
        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x.mp3")), \
             patch("requests.get", return_value=_FakeStream([big[:1024], big[1024:]], len(big))):
            res = self.api._try_alt_download("u", self.base)
        self.assertEqual(res, self.base + ".mp3")
        self.assertTrue(os.path.exists(res))
        self.assertEqual(os.path.getsize(res), len(big))

    def test_stub_file_rejected_and_cleaned(self):
        small = b"<html>error</html>"
        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x")), \
             patch("requests.get", return_value=_FakeStream([small], len(small))):
            self.assertIsNone(self.api._try_alt_download("u", self.base))
        self.assertEqual(os.listdir(self.tmp), [])

    def test_cancel_cleans_files(self):
        big = b"y" * (150 * 1024)
        calls = {"n": 0}

        def cancel():
            calls["n"] += 1
            return calls["n"] > 1   # отмена на втором чанке

        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x")), \
             patch("requests.get", return_value=_FakeStream([big[:1000], big[1000:]], len(big))):
            self.assertEqual(self.api._try_alt_download("u", self.base, cancel_check=cancel),
                             CANCELLED)
        self.assertEqual(os.listdir(self.tmp), [])

    def test_m4a_converted_to_mp3(self):
        raw = b"m" * (150 * 1024)
        mp3 = b"p" * (150 * 1024)

        def fake_ffmpeg(cmd, **kw):
            out = cmd[-1]
            with open(out, "wb") as f:
                f.write(mp3)
            m = MagicMock()
            m.returncode = 0
            m.stderr = b""
            return m

        with patch("yt_alt_api.resolve_audio", return_value=(".m4a", "http://d/x.m4a")), \
             patch("requests.get", return_value=_FakeStream([raw], len(raw))), \
             patch.object(youtube_api.subprocess, "run", side_effect=fake_ffmpeg) as ff:
            res = self.api._try_alt_download("u", self.base)
        self.assertEqual(res, self.base + ".mp3")
        self.assertFalse(os.path.exists(self.base + ".m4a"), "raw m4a должен быть снесён")
        self.assertEqual(os.path.getsize(res), len(mp3))
        self.assertIn("libmp3lame", ff.call_args[0][0])

    def test_ffmpeg_fail_cleans_everything(self):
        raw = b"m" * (150 * 1024)
        with patch("yt_alt_api.resolve_audio", return_value=(".m4a", "http://d/x.m4a")), \
             patch("requests.get", return_value=_FakeStream([raw], len(raw))), \
             patch.object(youtube_api.subprocess, "run",
                          return_value=MagicMock(returncode=1, stderr=b"boom")):
            self.assertIsNone(self.api._try_alt_download("u", self.base))
        self.assertEqual(os.listdir(self.tmp), [])

    def test_content_length_over_limit_refused(self):
        big = b"x" * (10 * 1024)   # реальных байт мало, заголовок врёт в большую сторону
        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x")), \
             patch.object(youtube_api, "ALT_MAX_DOWNLOAD_BYTES", 8 * 1024), \
             patch("requests.get", return_value=_FakeStream([big], 10 * 1024 * 1024)):
            self.assertIsNone(self.api._try_alt_download("u", self.base))
        self.assertEqual(os.listdir(self.tmp), [])

    def test_lying_content_length_aborts_midstream(self):
        # инстанс врёт: content-length маленький, а чанки идут сверх лимита
        chunk = b"l" * (100 * 1024)
        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x")), \
             patch.object(youtube_api, "ALT_MAX_DOWNLOAD_BYTES", 150 * 1024), \
             patch("requests.get", return_value=_FakeStream([chunk] * 10, len(chunk))):
            self.assertIsNone(self.api._try_alt_download("u", self.base))
        self.assertEqual(os.listdir(self.tmp), [], "частичный файл должен быть снесён")

    def test_progress_throttled(self):
        big = b"z" * (200 * 1024)
        prog = []

        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x")), \
             patch("requests.get", return_value=_FakeStream([big[:1024], big[1024:]], len(big))):
            self.api._try_alt_download("u", self.base, progress_callback=lambda d, t: prog.append((d, t)))
        # чанков 2, троттлинг 0.5с => не более 1 колбэка в первом проходе
        self.assertLessEqual(len(prog), 2)

    def test_no_backend_attr_by_default(self):
        api = youtube_api.YouTubeAPI()
        self.assertEqual(api.alt_backend, "")
        self.assertEqual(api.alt_base, "")
        self.assertEqual(api.alt_key, "")

    def test_download_track_end_to_end_alt(self):
        """Регрессия порядка кода: download_track с включённым бэкендом не
        должен падать NameError (base_path вычисляется ДО alt-блока) и
        возвращает файл ещё до запуска воркера yt-dlp."""
        big = b"e" * (200 * 1024)
        with patch("yt_alt_api.resolve_audio", return_value=(".mp3", "http://d/x.mp3")), \
             patch("requests.get", return_value=_FakeStream([big], len(big))), \
             patch.object(self.api, "_run_worker") as rw, \
             patch.object(self.api, "_run_inprocess") as ri:
            res = self.api.download_track(
                "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                self.base + ".mp3")
        self.assertEqual(res, self.base + ".mp3")
        self.assertTrue(os.path.exists(self.base + ".mp3"))
        rw.assert_not_called()   # yt-dlp не трогали — бэкенд справился
        ri.assert_not_called()

    def _ytdlp_ok(self):
        """Мок успешного воркера: файл реально на диске (download_track
        проверяет существование и размер >= 100 KB)."""
        p = self.base + ".mp3"
        with open(p, "wb") as f:
            f.write(b"w" * (150 * 1024))
        return ({"status": "ok", "path": p}, False)

    def test_download_track_alt_dead_falls_to_ytdlp(self):
        """Мёртвый бэкенд: download_track обязан дожить до yt-dlp-цепочки,
        а не упасть с NameError/Exception."""
        with patch("yt_alt_api.resolve_audio", return_value=(None, None)), \
             patch.object(self.api, "_run_worker", side_effect=lambda *a, **k: self._ytdlp_ok()) as rw:
            res = self.api.download_track(
                "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                self.base + ".mp3")
        self.assertEqual(res, self.base + ".mp3")
        rw.assert_called()       # фолбэк реально дошёл до воркера

    def test_download_track_unknown_backend_graceful(self):
        """Ручная правка config (backend='newpipe') — не крашит скачивание:
        resolve_audio бросит ValueError, alt-путь его гасит, идём в yt-dlp."""
        self.api.alt_backend = "newpipe"
        with patch.object(self.api, "_run_worker", side_effect=lambda *a, **k: self._ytdlp_ok()) as rw:
            res = self.api.download_track("https://youtu.be/dQw4w9WgXcQ",
                                          self.base + ".mp3")
        self.assertEqual(res, self.base + ".mp3")
        rw.assert_called()


class TestMainPyIntegration(unittest.TestCase):
    """main.py не импортируем (tkinter) — проверяем ключи регулярками."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(REPO, "main.py"), encoding="utf-8") as f:
            cls.src = f.read()

    def test_i18n_keys_both_langs(self):
        # каждый ключ: 2 словаря (RU/EN) + 1 self.t() в UI
        expected = {"set_yt_alt": 3, "set_yt_alt_off": 3, "set_yt_alt_hint": 3,
                    "set_yt_alt_instance": 3, "set_yt_alt_key": 3}
        for key, cnt in expected.items():
            self.assertEqual(self.src.count(f'"{key}"'), cnt, key)

    def test_config_keys(self):
        for key in ("alt_backend", "alt_instance", "alt_key"):
            self.assertIn(f'"{key}"', self.src)

    def test_version_bumped(self):
        self.assertIn('VERSION = "1.4.10"', self.src)

    def test_hook_in_download_track(self):
        with open(os.path.join(REPO, "youtube_api.py"), encoding="utf-8") as f:
            yt = f.read()
        self.assertIn("if self.alt_backend:", yt)
        self.assertIn("_try_alt_download", yt)
        self.assertIn("fallback на yt-dlp", yt)


def main():
    unittest.main(verbosity=2)


if __name__ == "__main__":
    main()
