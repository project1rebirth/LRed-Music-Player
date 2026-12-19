# Winget manifests — Project1Rebirth.LRed

> **Status:** version 1.4.5 is submitted — PR
> [microsoft/winget-pkgs#511595](https://github.com/microsoft/winget-pkgs/pull/511595)
> is under review. For future releases follow the "How to submit the PR"
> steps below with a new version folder.

Ready-to-submit manifests for the Microsoft community package repository
([microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs)). The folder
`manifests/p/Project1Rebirth/LRed/1.4.5/` contains all three files the repository
expects (ManifestVersion 1.28.0 — the current format used by upstream packages):

| File | Role |
|---|---|
| `Project1Rebirth.LRed.yaml` | version manifest |
| `Project1Rebirth.LRed.locale.en-US.yaml` | default locale (description, tags, release notes) |
| `Project1Rebirth.LRed.installer.yaml` | installer manifest (zip + nested portable exe, SHA256) |

Pre-validated locally: all three parse as YAML, the SHA256 matches the published
`LRed_v1.4.5_win64_portable.zip` byte-for-byte, `dist/LRed/LRed.exe` exists inside
the zip, and the installer URL responds with HTTP 200.

> [Русское резюме — см. ниже](#инструкция-по-сабмиту-5-минут)

## How to submit the PR (5 minutes)

The maintainer's GitHub token only covers `project1rebirth/*` repositories, so the
PR has to be opened from a personal account (any GitHub account works — yours or
a maintainer's).

1. **Fork** [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs)
   (green "Fork" button, top right; uncheck "Copy the main branch only" is fine either way).
2. **Create a branch**, e.g. `add-project1rebirth-lred`:
   on your fork page → branch dropdown → type the name → create from `master`.
3. **Add the folder**. On your fork, navigate to `manifests/p/` — the path
   `manifests/p/Project1Rebirth/LRed/1.4.5/` does not exist yet. The easiest way:
   "Add file → Upload files" **in the new branch**, then recreate the folder by
   dragging all three YAML files and typing the path prefix
   `manifests/p/Project1Rebirth/LRed/1.4.5/` before each filename in the
   "Commit new file" box (GitHub creates the folders automatically if you type
   the full path in the filename field). Alternatively push with git:

   ```bash
   git clone https://github.com/<your-account>/winget-pkgs.git
   cd winget-pkgs
   git checkout -b add-project1rebirth-lred
   # copy the folder here:
   #  <repo>/packaging/winget/manifests/p/Project1Rebirth/LRed/1.4.5/*.yaml
   #  ->  manifests/p/Project1Rebirth/LRed/1.4.5/
   git add manifests/p/Project1Rebirth
   git commit -m "Add Project1Rebirth.LRed version 1.4.5"
   git push -u origin add-project1rebirth-lred
   ```
4. **Open the PR** to `microsoft/winget-pkgs` (`master` ← `add-project1rebirth-lred`).
   Title: `Add Project1Rebirth.LRed version 1.4.5`. Ready body text:

   ```markdown
   ### New package

   - **PackageIdentifier:** Project1Rebirth.LRed
   - **PackageName:** LRed Music Player
   - **Version:** 1.4.5
   - **Installer type:** zip (nested portable exe, `dist/LRed/LRed.exe`, alias `lred`)
   - **Installer source:** official GitHub release of the publisher
     (https://github.com/project1rebirth/LRed-Music-Player/releases/tag/v1.4.5)

   **What it is:** LRed (LowRamed) is a lightweight portable music player for low-end
   PCs (~84 MB RAM). One search hits 8 audio sources (SoundCloud, Bandcamp, YouTube,
   Deezer/iTunes previews, Audius, HearThis, ccMixter); features include synced lyrics
   with automatic provider fallback (LRCLIB/NetEase/Lyrics.ovh), EQ + speed & pitch
   (Nightcore / Slowed+Reverb), track radio, clickable YouTube chapters, playlist
   import, 9 themes and three interface shells. MIT licensed, no API keys required.

   - Homepage: https://github.com/project1rebirth/LRed-Music-Player
   - Manifests were validated locally (`winget validate` equivalent: YAML schema 1.28.0,
     SHA256 recomputed from the published asset, nested exe path verified in the zip).
   - I am the author of the project (GitHub account `project1rebirth`, matches the
     publisher segment of the package identifier).
   ```

5. **What happens next**: the winget-pkgs bot runs automatic validation
   (manifests + SHA + binaries scan) within minutes; a human reviewer merges it —
   first-time packages usually take 1–7 days. If the bot complains about the
   "Open Publisher Verification" — that is optional for GitHub-hosted installers
   whose account name matches the publisher segment (`project1rebirth` ↔
   `Project1Rebirth`, case-insensitive), just answer the reviewer.
6. **After the merge** every Windows user can run `winget install Project1Rebirth.LRed`.
   Update the README lines ("Via winget — once the PR lands") in both languages to
   drop the caveat, and for future releases just add a new folder
   `manifests/p/Project1Rebirth/LRed/<new version>/` (copy the three files, bump
   `PackageVersion`, `ReleaseDate`, `InstallerUrl` tag, recompute `InstallerSha256`)
   with the PR title `Add Project1Rebirth.LRed version <new>`.

## Инструкция по сабмиту (5 минут)

Токен мейнтейнера имеет доступ только к репозиториям `project1rebirth/*`, поэтому
PR в `microsoft/winget-pkgs` открывается из обычного аккаунта GitHub:

1. Форкните [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs) (кнопка Fork).
2. Создайте ветку `add-project1rebirth-lred` от `master`.
3. Положите все три YAML из `packaging/winget/manifests/p/Project1Rebirth/LRed/1.4.5/`
   в ту же папку внутри форка (`manifests/p/Project1Rebirth/LRed/1.4.5/`) — через
   «Upload files» (в поле имени файла пропишите полный путь, папки создадутся сами)
   либо через git (команды выше).
4. Откройте PR, заголовок `Add Project1Rebirth.LRed version 1.4.5`, тело — готовый
   текст из шага 4 английской секции (скопировать как есть).
5. Бот проверит манифесты за минуты, ревьюер смёржит за 1–7 дней; после мержа
   работает `winget install Project1Rebirth.LRed`.
6. Для будущих версий: копия папки с новой версией + новые SHA256 (команда:
   `certutil -hashfile LRed_vX.Y.Z_win64_portable.zip SHA256` на Windows или
   `sha256sum` на Linux) + PR `Add Project1Rebirth.LRed version X.Y.Z`.
