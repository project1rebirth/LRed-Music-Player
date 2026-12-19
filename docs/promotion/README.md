# Promotion kit — awesome list submissions

The maintainer GitHub token covers only `project1rebirth/*` repositories
(verified live: `POST /repos/mahmoud/awesome-python-applications/forks` → **403
"Resource not accessible by personal access token"**), so PRs to external
awesome lists must be opened from a personal GitHub account. Everything below
is copy-paste ready.

> [Русская версия инструкции — ниже](#инструкция-рус)

---

## Target 1 (main): mahmoud/awesome-python-applications — Audio section

[github.com/mahmoud/awesome-python-applications](https://github.com/mahmoud/awesome-python-applications)
is the canonical list (13k+ stars). It already has an [**Audio** section](https://github.com/mahmoud/awesome-python-applications#tag-audio)
(Beets, Exaile, Mopidy, Quod Libet, MusicBrainz Picard…). Entries are
alphabetical, the format is fixed:

```
1. **Name** - ([Repo](...), [Home](...)) One-sentence description. `(platforms, toolkit)`
```

**The ready line** (insert alphabetically — after **GNU Solfege**, before
**Mopidy**):

```
1. **LRed** - ([Repo](https://github.com/project1rebirth/LRed-Music-Player)) Lightweight portable music player built for low-end PCs (~84 MB RAM): one search hits 8 audio sources (SoundCloud, Bandcamp, YouTube, Audius, HearThis, ccMixter plus Deezer/iTunes previews), streams with Spotify-style synced lyrics and automatic provider fallback, EQ + speed & pitch, track radio, playlist import, 9 themes. `(linux, windows, mac, tkinter)`
```

**Steps:**

1. Fork `mahmoud/awesome-python-applications`, branch `add-lred`.
2. In `README.md` find the `## Audio` section, insert the line above between
   `GNU Solfege` and `Mopidy` (both the list in the section body **and** the
   `*(17)*` counter in the ToC near `tag-audio` must be bumped to `*(18)*` —
   check the top of the README).
3. PR title: `Add LRed to the Audio section`. Body text (copy as is):

```markdown
### What is this?

Adding **LRed** (https://github.com/project1rebirth/LRed-Music-Player) to the
Audio section.

**Why it fits the list:**

- A real end-user desktop application, fully open source (MIT), Tkinter +
  pygame, installs from a portable zip without dependencies.
- Distinctive engineering: yt-dlp runs in a separate worker process so the main
  process never imports it (45–70 MB saved); lazy ffmpeg/mutagen imports;
  ~84 MB RSS on a full UI launch (paired measurement); atomic config/history
  writes with .bak backups.
- User-facing features: one search across 8 audio sources (SoundCloud, Bandcamp,
  YouTube, Audius, HearThis, ccMixter, Deezer/iTunes previews), synced lyrics
  with automatic provider fallback (LRCLIB → NetEase → Lyrics.ovh), EQ +
  speed & pitch (Nightcore / Slowed+Reverb) through a bundled ffmpeg, track
  radio, clickable YouTube chapters, playlist import (links / M3U / PLS / XSPF /
  CSV / TXT / JSON), 9 themes, three interface shells.
- Maintained: the repo has a CI bench of 800+ checks (unit + UI under Xvfb +
  live e2e + mutation protocols) and detailed per-release changelogs.

I am the project author. Screenshot-ready README in English and Russian;
winget manifests are prepared in `packaging/winget/`.
```

## Target 2 (secondary): Miraj50/Awesome-Tkinter-Apps

[github.com/Miraj50/Awesome-Tkinter-Apps](https://github.com/Miraj50/Awesome-Tkinter-Apps)
(115 stars) — a curated collection of Tkinter applications. LRed is one of the
largest live Tkinter apps around, this is an easy fit. The list is maintained
via issues/PRs; fastest path — **open an issue** titled
`Suggestion: LRed Music Player`:

```markdown
Hi! Suggesting **LRed** for the collection — a full-featured music player
written in Tkinter (one of the bigger live Tkinter apps out there).

- Repo: https://github.com/project1rebirth/LRed-Music-Player
- Highlights: searches 8 audio sources at once (SoundCloud, YouTube, Audius,
  Bandcamp, HearThis, ccMixter, Deezer/iTunes previews), synced lyrics panel
  (Canvas-based karaoke highlighting with auto provider fallback), custom
  PIL-drawn vector icon set (no font-dependent glyphs), 9 themes with a WCAG
  contrast validator, three interface shells, playlist import, ~84 MB RAM.
- MIT, portable builds for Windows/Linux/macOS, CI bench 800+ checks.
- Screenshots: https://github.com/project1rebirth/LRed-Music-Player#screenshots

Happy to send a PR against the README if you want it in the list.
```

If the maintainer answers positively, send a PR adding one bullet in the same
style the list uses.

## Not recommended

- `noteflakes/awesome-music` — the list has no "players" category (DSP/notation/
  programming focused); an entry would be off-topic there.
- `vinta/awesome-python` — requires substantial community traction
  (stars/articles) that the project does not have yet; revisit after the
  project gains traction.

---

## Инструкция (рус)

Токен мейнтейнера не может создавать форки вне `project1rebirth/*` (проверено:
403), поэтому PR открывается из обычного аккаунта GitHub. Всё ниже — готовый
копипаст.

### Основная цель: awesome-python-applications (13k звёзд, секция Audio)

1. Форкните `mahmoud/awesome-python-applications`, ветка `add-lred`.
2. В `README.md` секция `## Audio` — вставьте готовую строку (из секции
   «The ready line» выше) по алфавиту: между **GNU Solfege** и **Mopidy**.
   Не забудьте счётчик `*(17)*` → `*(18)*` у `tag-audio` в начале README.
3. PR: заголовок `Add LRed to the Audio section`, тело — английский текст из
   шага 3 основной секции (скопировать как есть).
4. Ревьюер может попросить поправить формулировку под стиль списка — в базе
   стиль: одна фраза, `(платформы, тулкит)` в конце.

### Вторичная: Awesome-Tkinter-Apps

Открыть issue с заголовком `Suggestion: LRed Music Player`, текст — из шага
«Target 2» основной секции. Если ответят «давайте PR» — добавить строку в
README их стилем.

### Куда НЕ стоит

- `noteflakes/awesome-music` — нет категории плееров (там DSP/нотация/программирование).
- `vinta/awesome-python` — порог входа по звёздам/упоминаниям пока не пройден.
