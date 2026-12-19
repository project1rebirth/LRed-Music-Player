LRed Music Player — прочти меня / read me first
================================================

РУССКИЙ
-------
LRed (LowRamed) — лёгкий музыкальный плеер для слабых ПК (~84 МБ ОЗУ).
Один поиск бьёт в 8 источников (SoundCloud, Bandcamp, YouTube, Audius,
HearThis, ccMixter, превью Deezer/iTunes). Ничего устанавливать не нужно:
распакуй папку целиком в любое место и запусти LRed.exe.

Windows SmartScreen: «Windows защитила ваш компьютер»
------------------------------------------------------
Сборка НЕ подписана сертификатом (подпись кода стоит денег, проект
бесплатный и некоммерческий). Это НЕ значит, что файл опасен — это значит,
что Windows не знает автора цифровой подписи.

  1. Если SmartScreen показывает синее окно — нажми «Подробнее».
  2. Появится кнопка «Выполнить в любом случае» — нажми её.
  3. Один раз на этот файл — дальше запускатся молча.

Антивирус может ругаться на LRed.exe или _internal\...: внутри exe лежит
yt-dlp (для YouTube) и ffmpeg — антивирусы часто дают ложные срабатывания
на такие сборщики. Если хочешь проверить — собери плеер сам из исходников
(github.com/project1rebirth/LRed-Music-Player, инструкция в README), это
тот же код.

Папку распаковывать ЦЕЛИКОМ: LRed.exe и папка _internal неразлучны.
Кэш аудио и config.json создаются рядом с exe.

ENGLISH
-------
LRed (LowRamed) is a lightweight music player for low-end PCs (~84 MB RAM).
One search hits 8 sources (SoundCloud, Bandcamp, YouTube, Audius, HearThis,
ccMixter, Deezer/iTunes previews). Nothing to install: unzip the whole
folder anywhere and run LRed.exe.

Windows SmartScreen: "Windows protected your PC"
-------------------------------------------------
The build is NOT code-signed (a signing certificate costs money; the
project is free and non-commercial). This does NOT mean the file is
malicious — it means Windows does not recognize the publisher.

  1. If SmartScreen shows a blue window — click "More info".
  2. Click "Run anyway".
  3. Once per file — after that it starts silently.

Antivirus may flag LRed.exe or _internal\...: the exe bundles yt-dlp
(for YouTube) and ffmpeg — false positives on such builds are common.
If you want to verify — build the player yourself from sources
(github.com/project1rebirth/LRed-Music-Player, see the README), it is
the same code.

Unzip the folder WHOLE: LRed.exe and the _internal folder belong together.
Audio cache and config.json are created next to the exe.

MIT License — https://github.com/project1rebirth/LRed-Music-Player
