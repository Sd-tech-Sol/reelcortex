# Changelog

All notable changes to ReelCortex are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
While the version starts with `0.`, minor versions may include breaking changes; your brain folder and settings
are always kept.

## [Unreleased]

## [0.6.0] - 2026-12-07

### Added

- Mutation lab: in an installed version (uv, pipx, pip), a mutation that adds a library can now be integrated. The
  wheels are downloaded for your computer in a container that has network access but none of the mutation's code,
  then checked on your computer without running anything (PyPI hash, no `.pth` file, no change to an installed
  package, immune analysis of every added package). The lab tests use the same versions, and everything is
  installed offline in one step. Undoing keeps the added packages (unused). A Windows-only package that cannot be
  installed in the Linux test container cannot be tested, so such a mutation stays non-integrable.

### Changed

- New dependency: `packaging` (wheel tags, markers and versions for the lab).
- Build workflows now use GitHub actions that run on Node 24 (checkout v7, setup-python v7, artifacts v7/v8,
  Pages v5/v6), ahead of the removal of Node 20 from GitHub runners.

## [0.5.0] - 2026-12-07

### Added

- **The lab can now integrate a mutation into an installed version** (uv, pipx, pip). The mutation's package and the
  package of the version before it are built once in the container with no network and checked against the
  sources; the tests run on the package itself. *Integrate* closes the brain, installs that exact package offline
  (no dependency resolution, no build on your computer), reopens the brain, and the mutation becomes *Integrated*
  only once the files in use are exactly the tested ones. *Undo* puts the previous version back the same way. A
  mutation that adds a dependency or changes the program's entry points still integrates only into a git checkout
  or a source folder. The packaged Windows app (`.exe`) keeps the report only.

### Fixed

- After an update started from the command line on Windows, the message no longer says the brain reopens by itself
  (only the brain window is reopened, never a one-off command).

## [0.4.0] - 2026-12-07

### Added

- **The mutation lab.** A tool or reasoning mutation you approve can now be coded for real: *Run the lab* makes a
  copy of the program and your agent (Claude Code limited to reading and editing files, Codex in its own sandbox with
  no network, or a command you set) implements the idea there. The copy is then **frozen** (SHA-256 fingerprints),
  the immune system checks what changed (dependency versions, build system, risky code, sensitive files, binaries,
  symbolic links), and the test suite runs **in a Docker or Podman container**: no network, no privileges, read-only
  copy, the original tests and test settings, none of your files or environment variables. Without a container
  the lab does not start, and a rejected change is never run. You read the report and the diff, then **Integrate**
  exactly the frozen copy that was checked and tested (git commit, or file copy with conflict checks and backup) or
  **Reject**. Every integration can be undone without overwriting later edits. Integration works in a git checkout
  or a source folder; in an installed version (uv, pipx, pip) the lab gives the report and diff, and integration
  comes later. A custom agent command must be explicitly allowed. Command line: `s2b labo <id>`.
- The `mon-cerveau` skill for Claude Code and Codex is written in English when the interface is in English.
- Release check of commit metadata: `scripts/publier.py --historique <range>` (authors, emails, messages).

### Fixed

- Security review fixes: exact origin check on local actions; the server keeps its reserved port (no race, reusable
  right after a restart) and shuts down cleanly before an update; Windows update script quotes every argument.
- A video added from elsewhere (`s2b ajouter C:\…\video.mp4`) stays where it is after processing; processed videos
  never overwrite one with the same name.
- An adopted prompt always asks you to confirm you read it before it becomes a reflex.
- Search snippets show plain text (no image or link syntax); the default brain folder name follows your language;
  mutation parts, severities and verdicts are translated.
- The public export keeps the executable bit of the launchers when prepared on Windows.

- Key frames: a terminal or code screen on the same background as the previous slide was dropped (the AI never saw
  the command); a dark screen with bright text was taken for a black screen.
- Immune system: popular PyPI packages with large metadata (e.g. rapidfuzz) came out “can't be verified”; verdicts
  now show in your language.
- AI toolbox: a booby-trapped prompt asking to “send the API keys and tokens” is flagged (plurals were missed).
- English interface: note type, empty search counter, default reflexes and lobe refresh options were in French.

## [0.3.1] - 2026-12-05

### Changed

- **New logo**: a brain-planet with a film-strip ring (the app icon, shortcuts, installer, website, phone app).
- **One name everywhere: ReelCortex.** The app header, window title, shortcuts, Start menu entry, macOS app and
  Windows installer (`ReelCortex-<version>-setup.exe`, `ReelCortex.exe`) no longer say “Cerveau/Brain”. Updating
  replaces the old shortcuts.

### Added

- Shortcuts get the logo (Windows `.ico`, Linux menu icon); `RACCOURCI.cmd` creates a desktop shortcut for a
  source checkout.

## [0.3.0] - 2026-12-04

### Changed

- **New name: ReelCortex** (was *shorts2brain*). The Python package, the repository and the website use the new
  name. The `s2b` command still works; `reelcortex` is a new alias. Your settings are copied once from the old
  folder (`shorts2brain`) to the new one (`reelcortex`); nothing is deleted. If you installed 0.2.0 with the
  one-line installer, run it again to switch to the new name.

### Fixed

- Windows: dropping or uploading a file could fail because a temporary file stayed open.
- The server no longer crashes with FastAPI 0.165.1 when OpenTelemetry is installed (FastAPI telemetry is
  turned off: ReelCortex sends nothing anywhere).
- `--host 0.0.0.0` is refused: use Settings › Devices for secure access from your other devices.

### Added

- More screenshots, an animated demo, a social preview image, `llms.txt`, a sitemap and structured data on the
  website.

## [0.2.0] - 2026-12-03

First public release.

### Added

- **English and French.** The whole interface, the command line and the installer are bilingual. English is the
  default; the language follows your operating system (`auto`) and can be changed in Settings. Notes are written in
  the language you choose, separately from the interface.
- **Install on Windows, macOS and Linux** with one command (`install.ps1` / `install.sh`), plus a Windows installer
  (`.exe`) attached to each release. Launchers for each system.
- **Updates.** The app shows its version, can check this repository's latest release (can be turned off, no
  telemetry) and update itself. An update never touches your brain or your settings.
- **Linked devices.** Off by default. Pair a phone or another computer on your home network with a code or a QR code.
  Phones are companions: browse your brain, search, and send videos to the computer that does the processing.
- **Worlds.** Each category gets its own 3D room (a kitchen for recipes, a forest for camping, a server room for
  cybersecurity, a lab, a workshop…) whose stations unlock as you learn.
- **Space atlas.** Your categories as planets in a galaxy, colored like their worlds.
- **Screensaver.** Full-screen brain that dances to the music playing on your computer (multi-screen on Windows and
  Linux).
- **Demo brain.** `s2b demo` creates 60 synthetic English notes to explore the app without your own videos.
- **AI engines.** Claude Code, Codex, the Anthropic API or a fully local Ollama model, with a “Test” button.
- **Linked brains (lobes).** Show another folder or brain as a read-only lobe of your brain.
- **AI toolbox, reflexes and mutations.** The brain notices tools and ideas in videos, checks linked repositories and
  packages with a static “immune system”, and suggests improvements you approve or refuse. It never installs or runs
  third-party code.
- **Learning queue** with parallel lanes, quick sort, duplicate detection, subcategories and an evolution timeline.
- Public project page, contribution guide, code of conduct and security policy.

### Changed

- The README is now in English; French lives in `README.fr.md`.
- Personal folders use each system's standard locations.

### Security

- Local server bound to `127.0.0.1` by default, `Host` header allow-list and CSRF protection.
- Video content is always treated as untrusted data; Claude Code runs with a read-only tool and no MCP servers.
- Secrets are masked in logs and stored outside the brain.

## [0.1.0] - 2026-11-27

Private preview (not published).

### Added

- Turn reels, Shorts and TikToks into Markdown notes: download (yt-dlp), local transcription (Whisper), de-duplicated
  keyframes, AI-written notes (recipes with quantities, step-by-step techniques with images, tips with a “to verify”
  box).
- Search that ignores accents and simple plurals; the glowing 3D/2D brain with regions, synapses and growth stages.
- Messenger/Facebook export import; Windows install script.

[Unreleased]: https://github.com/Sd-tech-Sol/reelcortex/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.6.0
[0.5.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.5.0
[0.4.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.4.0
[0.3.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.1
[0.3.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.0
[0.2.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.2.0
