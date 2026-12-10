<div align="center">

<img src="reelcortex/web/logo-256.png" alt="ReelCortex logo" width="120">

# ReelCortex

**The open-source second brain for short videos.** ReelCortex turns the Instagram Reels, TikToks and YouTube
Shorts you save “for later” into searchable Markdown notes, shown as a glowing 3D knowledge graph you can explore.

Recipes with quantities, step-by-step techniques with pictures, tips with the exact commands: no need to watch the
video again. Local-first, private, Obsidian-friendly, powered by Whisper and the AI of your choice (Ollama, Claude,
Codex).

[![CI](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml/badge.svg)](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-9b7bff.svg)](LICENSE)

[Website](https://sd-tech-sol.github.io/reelcortex/) ·
[Install](#install) ·
[Features](#features) ·
[FAQ](#faq) ·
**English** · [Français](README.fr.md)

![ReelCortex: your short videos as a glowing, rotating 3D knowledge graph](docs/images/demo.webp)

</div>

## Why

You send yourself a recipe, a camping knot, a security trick or a new AI tool “for later”… and never find it again.
ReelCortex watches those videos for you, writes a clean note for each one, files it in the right place and
deletes the video. A note weighs 5–200 KB instead of 5–30 MB, so a thousand videos fit in about 100 MB.

Everything stays on your computer as plain Markdown files with small WebP images: readable in any editor, in
[Obsidian](https://obsidian.md), on your phone, or by an AI coding agent.

## Screenshots

| | |
|---|---|
| ![The brain in 3D: each glowing point is a note](docs/images/brain_3d.png) | ![The same brain in 2D](docs/images/brain_2d.png) |
| **The brain.** Each neuron is a note, regions are categories, synapses link related notes. | **2D view.** Lighter, clearer, great on small computers. |
| ![A note: ingredients with quantities and steps](docs/images/note.png) | ![The space atlas: one star per category](docs/images/atlas.png) |
| **A note.** Ingredients with quantities, steps, source; estimated values marked ≈. | **The space atlas.** Your categories as stars in a deep sky, around your brain's central star. |
| ![A category as a solar system](docs/images/atlas_system.png) | ![Land on a planet: a block world with the tree of knowledge](docs/images/atlas_planet.png) |
| **A category as a solar system.** Each planet is a subcategory. | **Land on a planet.** A block world: walk into a building to enter its world; the tree of knowledge opens portals to your other categories. |
| ![The opening: your brain as a far-away star](docs/images/opening.png) | ![50 sky styles for the atlas](docs/images/atlas_styles.png) |
| **The opening.** Your brain as a far-away star: click or zoom in to dive into the atlas. | **50 sky styles.** Realistic, nebula, galaxy, constellation or brain, in 10 palettes. |
| ![The kitchen world](docs/images/world_kitchen.png) | ![The forest world](docs/images/world_forest.png) |
| **Kitchen world.** Stations unlock as you learn recipes. | **Forest.** Fire, shelter, water, knots: your outdoor skills. |
| ![The server room world](docs/images/world_server_room.png) | ![The lab world](docs/images/world_lab.png) |
| **Server room.** Your cybersecurity notes come alive. | **Lab.** AI and tech notes, each with its own station. |
| ![Ambiences and scenes](docs/images/appearance.png) | ![Linked devices: pair a phone or another computer](docs/images/devices.png) |
| **50+ ambiences and scenes.** Make the brain yours. | **Linked devices.** Pair a phone or another PC on your Wi-Fi. |
| ![Settings](docs/images/settings.png) | <img src="docs/images/phone.png" alt="The phone companion" width="260"> |
| **Settings.** AI engine, language, updates. | **Phone companion.** Browse your brain, send videos from your phone. |

## Features

- **Notes that fit the video.** *Recipes* get an ingredient list with quantities (estimated ones are marked **≈**).
  *Techniques* (a knot, a shelter, a repair) get numbered steps, each with its own picture. *Tips, tools and facts*
  get the key points, the exact commands and names, and a **“To verify”** box when a claim is doubtful.
- **Search that understands you.** Ignores accents and simple plurals, and searches titles, keywords, synonyms
  (“tarp” finds “shelter”), typical questions and the full text.
- **A brain that grows.** It starts as a single cell and grows with every video: regions, synapses, growth stages, an
  evolution timeline, and new neurons appearing live while videos are processed.
- **Worlds and atlas.** Each category gets a 3D room (kitchen, forest, server room, lab, workshop, garden…) and a
  planet in the space atlas.
- **Screensaver.** A full-screen brain that dances to the music playing on your computer.
- **Easy learning queue.** Paste links or drop video files and Messenger exports anywhere on the page. Parallel lanes,
  quick sort, duplicate detection, clear error messages with a *Retry* button.
- **Linked brains.** Show another brain or folder as a read-only *lobe* of yours.
- **Phone companion.** Pair your phone with a QR code on your home network.
- **Choose your AI.** Claude Code, Codex, the Anthropic API, or a 100% local Ollama model.
- **Self-improvement, safely.** When a video shows a useful tool or idea, the brain can suggest a *mutation*. Linked
  repositories and packages are first checked by an *immune system*. A visual mutation can be previewed and undone;
  a tool mutation goes to the **lab**: your AI agent (Claude Code, Codex) codes it in a copy of the program, the
  changes are checked, and the test suite runs in an isolated container (Docker Desktop or Podman, no network). You
  read the diff before you integrate it (or undo it later), in a git checkout, a source folder, or an installed
  version (uv, pipx, pip). Nothing is ever installed or run on your computer without you.
- **English and French**, following your system language.

## How it works

```mermaid
flowchart LR
    A["Video link or file"] --> B["yt-dlp<br/>temporary download"]
    B --> C["Whisper<br/>speech → text, on your computer"]
    B --> D["Keyframes<br/>1 per second, duplicates removed"]
    C --> E["AI engine of your choice<br/>Claude Code · Codex · API · Ollama"]
    D --> E
    E --> F["Markdown note + WebP images"]
    F --> G[("Your brain folder")]
    G --> H["Search index"]
    G --> I["3D brain · atlas · worlds"]
```

The video is deleted once the note is written. Each note keeps the link to the original video and its creator.

## Install

ReelCortex is a full app on **Windows, macOS and Linux**. Phones are companions of a computer (see
[Phones](#phones)).

You need: a 64-bit computer, about **2 GB** of free disk space (the speech-recognition model is downloaded once,
about 500 MB) and, ideally, 8 GB of RAM. Python and ffmpeg are handled for you.

### Windows

**Option 1: installer.** Download `ReelCortex-<version>-setup.exe` from the
[latest release](https://github.com/Sd-tech-Sol/reelcortex/releases/latest) and run it (no administrator rights
needed).

**Option 2: one command.** Open **PowerShell** and paste:

```powershell
irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex
```

> The app is not code-signed yet. If Windows shows *“Windows protected your PC”*, click **More info → Run anyway**.
> You can check the downloaded file against `SHA256SUMS.txt` in the release.

### macOS

Open **Terminal** and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh
```

> Not code-signed yet: if macOS blocks the launcher, right-click it → **Open**, or allow it in
> *System Settings → Privacy & Security*.

### Linux

```bash
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh
```

Tested on Ubuntu. Other distributions with a recent glibc should work.

<details>
<summary><b>Prefer to read a script before running it?</b> (recommended habit)</summary>

```bash
curl -fsSLO https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh
less install.sh
sh install.sh
```

On Windows: `irm …/install.ps1 -OutFile install.ps1`, read it, then `powershell -ExecutionPolicy Bypass -File install.ps1`.
</details>

<details>
<summary><b>From source</b> (developers)</summary>

```bash
git clone https://github.com/Sd-tech-Sol/reelcortex.git
cd reelcortex
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
s2b demo ./demo-brain && s2b --cerveau ./demo-brain open
```

See [CONTRIBUTING.md](CONTRIBUTING.md).
</details>

### Updates

The app shows its version and can check this repository's latest release. Click **Update** when one is available.
An update replaces the program only: **your brain and your settings are never touched**. You can turn the check off
in Settings.

## Getting started

1. Open **ReelCortex** (desktop shortcut or Start menu, or `s2b open` in a terminal). Your browser opens on
   `http://127.0.0.1:8765`.
2. The first time, a short assistant asks where to keep your brain and which AI engine to use (with a **Test**
   button).
3. Click **+ Learn**, paste links (or drop video files), and watch the queue: each video becomes a note and a new
   neuron.
4. Search from the top bar, click a neuron to read its note, explore the atlas and the worlds.

Just curious? `s2b demo` creates a brain with 60 synthetic notes to explore.

<details>
<summary><b>Command line</b></summary>

```text
s2b open                    open the visual brain in your browser
s2b add <link or file>…     add videos to the queue
s2b run [--limite 5]        process what is waiting
s2b search tarp knot        search your notes
s2b import <export.zip>     import video links from a Facebook/Messenger data export
s2b demo [folder]           create a synthetic demo brain
s2b --help                  all commands
```

</details>

<details>
<summary><b>Screensaver: computer sound and fullscreen on every screen</b></summary>

The screensaver can follow the music playing on your computer: on Windows (WASAPI) and Linux (PulseAudio/PipeWire).
On macOS, use the microphone or a browser tab's sound. To let it go truly fullscreen on all your screens at once,
apply the Chrome/Edge policy for your system from `outils/chrome/` (`.reg` on Windows, `linux/`, `macos/`).
</details>

## Phones

Phones (iPhone and Android) are **companions** of a computer at home. The heavy work (download, transcription,
AI) needs a computer.

1. On the computer: **Settings → Devices**, turn on **Linked devices**.
2. Scan the **QR code** with your phone, on the same Wi-Fi network.
3. Add the page to your home screen: it works like an app.

From the phone you can browse and search your brain, read notes, and send videos to the computer
(Android: the *Share* menu; iPhone: an iOS Shortcut). Linked devices are **off by default**, limited to your local
network and to paired devices, and pairing can be revoked at any time.

## AI engines and cost

ReelCortex is free. It uses **your own** AI subscription or key, or a fully local model. You choose in Settings.

| Engine | What you need | Cost | Where your data goes |
|---|---|---|---|
| **Claude Code** (default) | A Claude plan that includes Claude Code, and Claude Code installed | Included in your plan's usage | Selected frames, transcript and metadata go to Anthropic |
| **Codex** | A ChatGPT plan that includes Codex, and Codex installed | Included in your plan's usage | Same, to OpenAI |
| **Anthropic API** | An API key | Pay as you go (billed by Anthropic) | Same, to Anthropic |
| **Ollama** | [Ollama](https://ollama.com) and a vision model | Free | **Nothing leaves your computer** |

Transcription (Whisper) always runs on your computer. When a subscription hits its usage limit, the queue can
pause and resume later on its own.

## Privacy

- **Local-first.** Your notes are files on your computer. No account, no cloud, no server of ours.
- **No telemetry, no analytics.** The only automatic request is the optional update check, which you can turn off.
- **Only the AI engine you choose** receives the content needed to write a note. With Ollama, nothing leaves your
  machine.
- **Your secrets stay yours.** API keys and cookies are stored in your user settings, never inside the brain.
- **Closed by default.** The app listens on `127.0.0.1` only, unless you turn on linked devices.

Details and the threat model: [SECURITY.md](SECURITY.md).

## Platform support

| Feature | Windows | Linux | macOS | Phone |
|---|---|---|---|---|
| 3D/2D brain, atlas, worlds, search | ✅ | ✅ | ✅ | ✅ 2D by default, 3D if the device can |
| Add videos | ✅ | ✅ | ✅ | Share → sent to the paired computer |
| AI engine (Claude Code, Codex, API, Ollama) | ✅ | ✅ | ✅ | Through the paired computer |
| Screensaver dancing to the computer's sound | ✅ (WASAPI) | ✅ (PulseAudio/PipeWire) | Microphone or browser tab only, unless you add a tool such as BlackHole | Microphone only |
| Full-screen screensaver on several screens | ✅ (`.reg` policy) | ✅ (Chrome JSON policy, needs `sudo`) | ✅ (profile / `defaults`), untested | One screen |
| Share directly from the video app | — | — | — | Android: *Share* menu · iPhone: iOS Shortcut |
| Install | `.exe` installer or one command | One command | One command | Link or QR code from the computer |

macOS and iPhone have not been tested by the maintainers on real devices yet (tests run on macOS in CI). Feedback is
very welcome.

## Language

ReelCortex speaks **English** and **French**. By default it follows your operating system's language (English
otherwise); change it anytime in **Settings → Language**. Notes are written in the language you choose, separately
from the interface. Existing notes are never translated or modified without your request.

## FAQ

<details>
<summary><b>Is it really free?</b></summary>

Yes, the app is free and open source (MIT). The AI part uses your own subscription or key, or Ollama for free on your
own computer.
</details>

<details>
<summary><b>Which platforms can I learn from?</b></summary>

Anything [yt-dlp](https://github.com/yt-dlp/yt-dlp) can download for your account: Facebook and Instagram reels,
YouTube Shorts, TikTok… You can also drop video files you already have. Platforms change often: when downloads start
failing, update the downloader with `s2b maj` (or update the app).
</details>

<details>
<summary><b>Some videos say “log in to see this”.</b></summary>

In Settings you can let yt-dlp use your browser's session (Firefox works best on Windows) or a `cookies.txt` file.
Cookies stay in your user settings, never in the brain.
</details>

<details>
<summary><b>Can I get back the reels I sent myself on Messenger?</b></summary>

Yes. Download your Facebook data (Messages, JSON format), then drop the ZIP into the app or run
`s2b import export.zip`. Every video link is added to the queue, without duplicates.
</details>

<details>
<summary><b>Does it work with Obsidian?</b></summary>

Yes. A brain is a folder of Markdown notes with front matter and relative image links. Open it as an Obsidian vault,
sync it with Syncthing or a cloud drive, or ask Claude Code / Codex questions inside the folder (it includes an
`AGENTS.md` that explains how to search it).
</details>

<details>
<summary><b>How heavy is it?</b></summary>

A note weighs 5–200 KB. The app itself, its Python environment and the speech model take about 2 GB.
</details>

<details>
<summary><b>Does it work on an old computer?</b></summary>

Yes: transcription is slower, and you can use the 2D view (`?2d`) or turn off the glow (`?sanslueur`). The `base`
Whisper model is faster than the default `small`.
</details>

<details>
<summary><b>Will an update erase my notes?</b></summary>

No. The program and the brain are separate: updates and uninstalling never touch your brain folder or your settings.
</details>

## Legal notice

ReelCortex is a personal tool to **remember what you learned**. You are responsible for how you use it:

- **Respect the terms of service** of the platforms you use. Some platforms do not allow downloading their videos.
- **Respect creators' rights.** Every note keeps the link and the name of the original creator. Do not republish
  notes, transcripts or images as your own content.
- **Personal use.** The app is meant for private, personal note-taking.
- ReelCortex is an independent project. It is **not affiliated with, endorsed by or sponsored by** Meta (Facebook,
  Instagram, Messenger), TikTok, YouTube or Google, Anthropic, OpenAI, or Ollama. Product names belong to their
  owners.
- AI-generated notes can be wrong. Check anything important (health, safety, law, money) at the source.
- Nothing here is legal advice.

The software is provided “as is”, without warranty of any kind (see the [license](LICENSE)).

## Contributing

Bug reports, translations, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md). Found a security issue? Please follow [SECURITY.md](SECURITY.md).

Changes are listed in the [CHANGELOG](CHANGELOG.md).

## License

[MIT](LICENSE) © 2026 Sd-tech-Sol
