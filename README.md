<div align="center">

<img src="reelcortex/web/logo-256.png" alt="ReelCortex logo" width="96">

# ReelCortex

### Everything you meant to learn, without finding the time.

The open-source second brain that watches and reads for you. Save a Reel, a two-hour course or a PDF “for later”:
ReelCortex writes a clear, searchable note and lights it up as a point in a 3D brain you can explore.
Local-first and private: plain Markdown files, on your computer.

[![Download](https://img.shields.io/github/v/release/Sd-tech-Sol/reelcortex?label=Download&style=for-the-badge&color=7c5cff&logo=github)](https://github.com/Sd-tech-Sol/reelcortex/releases/latest)
[![Live demo](https://img.shields.io/badge/Live_demo-no_install-2dd4bf?style=for-the-badge&logo=googlechrome&logoColor=white)](https://sd-tech-sol.github.io/reelcortex/demo/?lang=en)
[![Trailer](https://img.shields.io/badge/Trailer-1:36-ec4899?style=for-the-badge&logo=youtube&logoColor=white)](https://sd-tech-sol.github.io/reelcortex/tutorials/#ep-trailer)

[![CI](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml/badge.svg)](https://github.com/Sd-tech-Sol/reelcortex/actions/workflows/ci.yml)
![Python 3.11–3.13](https://img.shields.io/badge/python-3.11_|_3.12_|_3.13-3776ab?logo=python&logoColor=white)
![Windows · macOS · Linux](https://img.shields.io/badge/Windows_·_macOS_·_Linux-555)
[![License: MIT](https://img.shields.io/badge/license-MIT-9b7bff.svg)](LICENSE)
![English · Français](https://img.shields.io/badge/EN_·_FR-555)

<img src="docs/images/brain_preview.webp" alt="ReelCortex opening: the 3D brain grows point by point, one point per note, then turns to show its regions" width="100%">

[Website](https://sd-tech-sol.github.io/reelcortex/) ·
[Tutorials](https://sd-tech-sol.github.io/reelcortex/tutorials/) ·
[Install](#install) ·
[Features](#features) ·
[Under the hood](#under-the-hood) ·
[FAQ](#faq) ·
**English** · [Français](README.fr.md)

</div>

<table>
<tr>
<td width="33%" valign="top"><b>🎬 Any video, any length</b><br>Reels, TikToks, Shorts, YouTube, documentaries, courses, or the MP4 you already have. Long ones are read in full, part by part.</td>
<td width="33%" valign="top"><b>📄 Documents too</b><br>PDF, Word and OpenDocument, page by page, with the useful pictures and page markers.</td>
<td width="33%" valign="top"><b>🧠 A brain you can explore</b><br>Every note is a point of light in a real 3D human brain, one region per topic. A dashboard, a graph and an atlas are one click away.</td>
</tr>
<tr>
<td valign="top"><b>🔒 Yours, and private</b><br>Plain Markdown on your disk, no account, no telemetry. Transcription runs locally; the AI is yours to choose, down to 100% offline.</td>
<td valign="top"><b>🔗 Your other second brains</b><br>Link an Obsidian vault or any folder: read in place, never changed, searched with the rest.</td>
<td valign="top"><b>☁️ Phone, laptop, cloud</b><br>A phone companion that works offline, a second computer kept in sync, and an encrypted backup in your own cloud.</td>
</tr>
</table>

**New here?** Watch the [1:36 trailer and 18 short guides](https://sd-tech-sol.github.io/reelcortex/tutorials/) (English
and French subtitles), try the [live demo](https://sd-tech-sol.github.io/reelcortex/demo/?lang=en) in your browser, or
take the [guided tour of the Atlas](https://sd-tech-sol.github.io/reelcortex/atlas-immersive.html).

## Why

You save a recipe, a camping knot, a security trick, a two-hour documentary, a course or a PDF “for later”… and never
find it again. ReelCortex watches and reads them for you, writes one clear note for each, files it in the right place
and lets you find it in seconds. A note usually weighs under 200 KB instead of 5–30 MB for a short video (or
hundreds of MB for a documentary), so a thousand notes fit in about 100 MB.

## What you can give it

| You give it | What ReelCortex does | What the note keeps |
|---|---|---|
| A link to a short video (Reel, TikTok, Short) | Downloads it for a moment, transcribes the speech on your computer, picks keyframes, has your AI write the note | The link in plain sight, the creator, the length |
| A link to a long video (YouTube, documentary, course, talk) | Same, in 480p at most after 20 minutes; a long transcript is read in parts, then one note is written from all of them, with more pictures | The link, the creator, the length, the publication date; sections with time markers like `[12:30]` |
| A video file (MP4, AVI, MKV, MOV…) | Same, without downloading anything | The file name, its length and size, the date it was added |
| A document (PDF, Word, OpenDocument) | Reads the text page by page and the pictures inside a PDF; a long document is read in parts | The file name, the number of pages, the date; markers like `[p. 4]` |
| A prompt or a skill of your own (pasted text, `.md`, `.prompt`, a `SKILL.md`, a `.skill` package) | Your AI picks its type and domain in the AI toolbox (an existing one or a new one) and writes a short how-to; the text itself is never rewritten, installed or run | What it's for, when and how to use it, what to fill in first, an example, and the exact text |
| A Messenger or Facebook export | Finds every video link inside and adds them to the queue | (each link becomes its own note) |
| A folder you already have (Obsidian vault, notes, documents) | Links it as a read-only *linked brain*: indexed and searchable, never moved or changed | (your files stay as they are) |

## Everything stays on your computer

- **Your notes are plain files in a folder you choose.** Markdown with small WebP pictures, one folder per topic. Open
  them in any editor or in [Obsidian](https://obsidian.md), back them up by copying the folder, sync them however you
  like. Uninstalling ReelCortex leaves them where they are.
- **A copy in your own cloud, if you want one.** Settings › Essentials › *Cloud backup*: pick your OneDrive,
  Google Drive, Dropbox or iCloud Drive folder (or a USB drive). Only what changed is copied, nothing is ever deleted
  from the backup, and it can be encrypted with a password so the cloud can't read it. *Restore a backup* rebuilds the
  brain on a new computer. Your cloud service does the uploading: nothing goes through a server of ours.
- **Reading, searching and browsing work offline.** The app runs on your own computer (`127.0.0.1`); the dashboard,
  the search, the graph and the atlas need no Internet.
- **Learning can be fully local too.** Speech is transcribed on your computer by Whisper. With the free
  [Ollama](https://ollama.com) engine, the note is written on your computer as well: drop in video files or PDFs and
  nothing leaves the machine. A link needs the Internet only to download its video; Claude and Codex are online
  services you choose to use.
- **No account, no server of ours, no telemetry.** On its own, the app only checks for updates once a day (you can
  turn it off) and, when a video suggests a tool, reads that repository or package without running it. The full list
  is in the [FAQ](#faq).
- **Your phone and your guests reach your brain only if you turn linked devices on**, over your home Wi-Fi after
  pairing (or through Tailscale if you set it up yourself). Your computer serves everything; nothing is copied to a
  cloud.

## Your other second brains

Already keep notes somewhere? In Settings › Brains, link any folder: an Obsidian vault, a folder of
Markdown or text notes, PDFs, Word documents, e-mails (`.eml`) or web pages. ReelCortex reads it **in place**: nothing
is moved, renamed or changed, and new files are picked up automatically. Its documents are searched together with
your video notes, listed under *Linked brains* in Notes, and shown in the graph. Unlinking only removes the index;
your folder stays untouched.

## Let your other AIs use your brain

In Settings › 🤝 AI, tick what another AI may see: subject by subject (**Read**, or **Read** and **Add**), and
linked brains whole or folder by folder. Nothing is ticked at first. Then click **Connect to Claude Desktop**, or
copy the command shown for Claude Code. Claude can then search your brain before looking elsewhere, read what you
shared, and add new notes when you ask. They follow the same writing guide as ReelCortex's own notes, duplicates are
refused, and *Evolution* says which AI added them. Unticking cuts access at once. This
connector runs on your computer only (`s2b mcp`): nothing is opened on the network.

One more tick lets it **edit** notes when you ask, in the topics you opened for adding. The previous version is always
kept: open the note, look at the bottom, compare, and put it back. An AI can never delete a note. Only you can: at the
bottom of a note, **Move to bin** sends it with its images to your computer's Recycle Bin or Trash, where you can get them back.

**Claude on the web and on your phone, or ChatGPT:** the same page can open remote access, closed at first. It uses
[Tailscale](https://tailscale.com) Funnel (free) to give your computer a secure address. Paste that address in your AI,
then type the code shown on your computer: without it, knowing the address is useless. Your AI sees only the topics you
ticked, and you can remove it, or close everything, at any time. Your computer must be on, and the notes an AI reads go
through its maker's servers. What ChatGPT may change depends on your ChatGPT plan.

## From a link to a note

Paste a link to a cooking Short. ReelCortex turns it into a note with ingredients, quantities and steps, and the link
to the video at the top. Later, search for “noodles” to find the recipe without replaying the video. A two-hour
documentary or a 60-page PDF works the same way and gives one structured note, part by part.

## Your brain, at a glance

ReelCortex opens on **Brain**: a real human brain in 3D, seen from the front, translucent and softly glowing. Each
topic lives in its own region and each note is a point of light there. Names appear only when you hover; click a note
to open it, or click a region to dive into it and list its notes. While videos are being learned, you see the
activity travel live from region to region, step by step. Everything else is in seven options around the brain:
**Learn**, Notes, Toolbox, Evolution, Self-improvement, Settings and **More** (linked brains, devices, appearance, other views).

| | |
|---|---|
| ![The opening: the notes leave a single point of light](docs/images/brain_opening.webp) | ![Learn: recently learned notes at the top, with Open the note](docs/images/learn_recent.webp) |
| **The opening.** One point of light, then the notes light up and link to each other. | **Learn.** Paste a link; when it is learned, open the note right from the top of the list. |
| ![Appearance: colors, scenery, glow and rotation](docs/images/appearance.webp) | ![The brain pulsing with music](docs/images/music.webp) |
| **Appearance.** Jellyfish, abyss or coral, scenery, detail, glow, rotation, names. | **Music.** The brain follows the beat; nothing is recorded. |

Brain settings (More › Appearance): jellyfish, abyss or coral colors, light or rich detail, glow, gentle rotation,
the opening animation (a single point of light, then the notes light up one by one and link to each other), region
names on hover or always, resting activity, following the music, and the options shown or hidden.

**Notes** shows what you learned by topic and subtopic, newest first, with a search that reads inside every note and
a full table with filters and an A–Z index. The microphone button writes your search as you speak; your voice stays on
your computer. The other views are under **More**: the graph of notes and the space
Atlas.

![Notes: every note by topic, with search](docs/images/notes.webp)

<details>
<summary>See it in motion: the brain forms, a note opens, a search, the Atlas (no audio)</summary>

![In motion: the brain forms, a note opens, a search, the Atlas](docs/images/demo.webp)

</details>

## Gallery

*Captured in ReelCortex with sample notes. No mock graphics. The 18 video guides show all of it in motion:
[watch the tutorials](https://sd-tech-sol.github.io/reelcortex/tutorials/).*

| | |
|---|---|
| ![A recipe note with estimated quantities and steps](docs/images/note.webp) | <img src="docs/images/phone_offline.webp" alt="The phone app, offline, with its copy of the brain" width="230"> |
| **A recipe note.** Estimated quantities are marked ≈. | **Phone.** Browse, search and send videos; it keeps a copy you can read offline. |
| ![Quick sort: decide one video at a time](docs/images/quick_sort.webp) | ![Learning settings: several AI engines in parallel](docs/images/learn_night.webp) |
| **Quick sort.** Hundreds of links? Decide before learning. | **All night.** Several AI engines side by side; it resumes automatically. |
| ![A topic: new short videos suggested every day](docs/images/learn_topic.webp) | ![The AI toolbox: prompts and skills from your videos](docs/images/toolbox.webp) |
| **Learn a topic.** It suggests new videos every day; you approve them. | **AI toolbox.** Prompts and skills your videos teach, to try and adopt. |
| ![Linked brains: other folders of notes beside your brain](docs/images/linked_brains.webp) | ![Search finds a note from a word inside it](docs/images/search.webp) |
| **Linked brains.** An Obsidian vault or any folder, read in place. | **Search.** Finds a note from any word inside it. |
| ![A second computer linked to the main ReelCortex](docs/images/second_computer.webp) | ![Devices: pair a phone or a computer with a QR code](docs/images/devices.webp) |
| **A second computer.** Its own copy, updated every few minutes. | **Devices.** Pair with a QR code or a six-digit code. |
| ![The Atlas: one star per topic](docs/images/atlas.webp) | ![A topic as a solar system of subtopics](docs/images/atlas_system.webp) |
| **The Atlas.** Your topics as stars. | **A topic as a solar system.** Each planet is a subtopic. |
| ![Self-improvement: ideas to improve the app](docs/images/mutations.webp) | ![New brain: a brain of notes or a code project from a template](docs/images/new_project.webp) |
| **Self-improvement.** Ideas to improve the app; nothing changes without your OK. | **New brains and projects.** From your templates. |

## Features

- **A real 3D brain as home.** A translucent human brain where each topic has its region and each note is a point of
  light. Hover for names, click to open a note or dive into a topic; live activity while videos are learned.
- **Your notes at a glance.** The Notes view sorts everything you learned by topic and subcategory, as cards or
  an A–Z index, with recent notes first, filters by type and its own search.
- **Notes that fit the video.** *Recipes* get an ingredient list with quantities (estimated ones are marked **≈**).
  *Techniques* (a knot, a shelter, a repair) get numbered steps, each with its own picture. *Tips, tools and facts*
  get the key points, the exact commands and names, and a **“To verify”** box when a claim is doubtful.
- **Search that understands you.** Ignores accents and simple plurals, and searches titles, keywords, synonyms
  (“tarp” finds “shelter”), typical questions and the full text. Check one box in Settings and it also searches **by
  meaning**: “get ready to meet an employer” finds your notes on job interviews. The free model (about 235 MB) is
  downloaded once and runs on your computer.
- **A brain that grows, for years.** It starts as a single cell and grows with every video: there is always a next level, and
  milestones follow what you learn (topics, depth, months of learning…). Nothing is lost when you take a break.
- **Other views, if you want them.** Under **More**, the same notes as a 2D/3D graph of neurons or as the space Atlas (stars and planets).
- **Screensaver.** The 3D brain, full screen, glowing with the music playing on your computer.
- **Easy learning queue.** Paste links or drop video files, documents and Messenger exports anywhere on the page.
  Parallel lanes, quick sort, duplicate detection, clear error messages with a *Retry* button.
- **Long videos and documents, read in full.** Past about 20 minutes of speech or a few pages of text, the content is
  read part by part and one note is written from all the parts, with time or page markers.
- **The source, always.** Every note shows where it comes from: the video's link in plain sight, or the file's name,
  length, size and date.
- **Linked brains.** Show another brain, an Obsidian vault or any folder inside yours, read-only. Text in its photos,
  screenshots and scanned PDFs is read on your computer, so you can search it too.
- **Open what you just learned.** Notes appear at the top of Learn as soon as they are written, with *Open the note*.
- **Learns all night, automatically.** Several AI engines side by side, resuming automatically after a usage limit or a
  restart; give it a topic and it suggests new videos every day, for you to approve.
- **AI toolbox.** Prompts and skills your videos teach, kept to try and adopt; add your own by pasting them in Learn.
- **Phone companion.** Pair your phone with a QR code; it browses, searches, sends videos and keeps a copy you can
  read and search in airplane mode.
- **Cloud backup.** An automatic copy in your OneDrive, Google Drive, Dropbox or iCloud Drive folder, optionally
  encrypted, and restored in one step on a new computer.
- **A second computer.** Link a laptop to your main ReelCortex: its own copy, updated every few minutes.
- **Choose your AI.** Claude Code, Codex, the Anthropic API, or a 100% local Ollama model.
- **Self-improvement, safely.** When a video shows a useful tool or idea, the brain can suggest an improvement. Linked
  repositories and packages are first checked by a *security check*. A visual improvement can be previewed and undone;
  a tool improvement goes to the **lab**: your AI agent (Claude Code, Codex) codes it in a copy of the program, the
  changes are checked, and the test suite runs in an isolated container (Docker Desktop or Podman, no network). You
  read the diff before you integrate it (or undo it later), in a git checkout, a source folder, or an installed
  version (uv, pipx, pip). Nothing is ever installed or run on your computer without you.
- **English and French**, following your system language.

## Under the hood

ReelCortex is a local web app: a Python server on `127.0.0.1` and a browser interface, packaged for Windows, macOS
and Linux.

```mermaid
flowchart LR
    subgraph In["What you give it"]
        A["Video link or file"]
        P["PDF, Word, OpenDocument"]
    end
    subgraph Local["On your computer"]
        B["yt-dlp<br/>temporary download"]
        C["Whisper<br/>speech → text"]
        D["Keyframes<br/>duplicates removed"]
        Q["Text page by page<br/>+ pictures"]
        F["Markdown note<br/>+ WebP images"]
        G[("Your brain folder")]
        H["Search index<br/>SQLite"]
        I["3D brain · graph · atlas<br/>WebGL"]
    end
    E["AI engine of your choice<br/>Ollama (local) · Claude · Codex · API"]
    A --> B --> C & D
    P --> Q
    C & D & Q --> E --> F --> G
    G --> H & I
    G -. "optional, encrypted" .-> K["Your cloud folder"]
    G -. "paired devices, local network" .-> L["Phone · second computer"]
```

A downloaded video is deleted once the note is written (videos and documents you drop in are moved to a "processed"
folder). A note made from a link shows that link in plain sight and, when the platform provides it, the creator's name;
a note made from a file shows the file's name, its length or number of pages, its size and the date it was added. When a
transcript or a document is too long to be read at once, the AI first takes reading notes on each part, then writes
the note from all of them.

| | |
|---|---|
| **Stack** | Python 3.11+ · FastAPI · SQLite · faster-whisper · yt-dlp · ffmpeg · three.js (WebGL) · vanilla JavaScript, no build step |
| **Quality** | 500+ automated tests, run on every push on Windows, macOS and Linux with Python 3.11, 3.12 and 3.13; JavaScript syntax checks; a CLI smoke test |
| **Security** | Listens on `127.0.0.1` only by default; DNS-rebinding and CSRF protection; file access confined to the brain folder; video content treated as data, never as instructions; secrets kept outside the brain; no telemetry. See the [threat model](SECURITY.md#threat-model-summary) |
| **Devices** | Phone and second computer paired by one-time code or QR, over the local network or Tailscale, with revocable tokens; the phone keeps an offline copy |
| **Backup** | Incremental copy to a cloud-synced folder; optional AES-256-GCM encryption with a scrypt-derived key, file names hidden too; never deletes |
| **Self-improvement** | Suggested improvements go through a static *security check*, then built and tested in an isolated container before you review the diff |
| **Languages** | English and French, interface and notes |
| **Releases** | Windows installer, install scripts and Python packages built by CI, with `SHA256SUMS.txt`; updates never touch your notes |

## Install

ReelCortex is a full app on **Windows, macOS and Linux**. Phones are companions of a computer (see
[Phones](#phones)).

You need: a 64-bit computer, about **2 GB** of free disk space (the speech-recognition model is downloaded once,
about 500 MB) and, ideally, 8 GB of RAM. Python and ffmpeg are handled for you.

### Not technical? Let an AI assistant install it with you

Copy one of these prompts into your AI assistant. It works the same on Windows, macOS and Linux: the assistant
first finds out which system you have.

<details>
<summary><b>Prompt 1: for an assistant that can use your computer</b> (Claude Code, Codex, Claude with computer access…)</summary>

```text
Please install ReelCortex on this computer for me. I am not technical: before each step, tell me in one
simple sentence what you are about to do.

Rules:
- Use ONLY the official project: https://github.com/Sd-tech-Sol/reelcortex (see the "Install" section of its README).
  Never download it from anywhere else.
- Never ask for my passwords and never use sudo or administrator rights: the install goes into my user folder.
- Never turn off a security setting of my computer.
- If something fails, show me the exact message and explain it simply before trying anything else.

Steps:
1. Find out my operating system (Windows, macOS or Linux) and check it is 64-bit.
2. Download the official install script for my system into a temporary folder:
   - Windows: https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1
   - macOS or Linux: https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh
   Read it and tell me in plain words what it will do. Wait for my OK.
3. Run it:
   - Windows: powershell -ExecutionPolicy Bypass -File install.ps1   (the bypass applies to this one script only)
   - macOS or Linux: sh install.sh
   If it says a package must first be installed with sudo (on Linux), stop and tell me: I will decide.
4. Check the install with "s2b check". If "s2b" is not found, open a new terminal and try again.
   "brain — not created yet" is normal at this point: the next step creates it.
5. Start ReelCortex with "s2b open". My browser opens on http://127.0.0.1:8765 and a short assistant asks where
   to keep my brain and which AI engine to use. Explain the choices simply (Claude Code or Codex if I have
   that plan, an Anthropic API key, or Ollama: free and 100% on my computer) and help me click "Test the chosen engine".
6. To finish, tell me how to open ReelCortex next time (the "ReelCortex" shortcut) and how to update it
   later ("s2b update").
```
</details>

<details>
<summary><b>Prompt 2: for a chat assistant that guides you step by step</b> (ChatGPT, Claude, Gemini, Copilot…)</summary>

```text
I want to install ReelCortex (https://github.com/Sd-tech-Sol/reelcortex) on my computer, and I am not
technical. Please be my patient guide.

How to guide me:
- First ask which computer I have: Windows, Mac or Linux. If I don't know, tell me how to find out.
- Give me ONE step at a time, then wait until I say it worked or paste what I see on screen.
- Tell me exactly which program to open, where to click, and how to copy and paste.
- Never ask for my passwords, and never tell me to turn off a security setting.

Use only these official methods (from the project's README):
- Windows, simplest: download "ReelCortex-<version>-setup.exe" from
  https://github.com/Sd-tech-Sol/reelcortex/releases/latest and run it (no administrator rights needed).
  Other way: open PowerShell and paste
  irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex
- macOS or Linux: open Terminal and paste
  curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | sh

Warn me BEFORE these messages appear: the app is not code-signed yet.
- Windows "Windows protected your PC": click "More info", then "Run anyway".
- macOS, if it refuses to open the app: right-click it, then "Open" (or allow it in System Settings >
  Privacy & Security).
If I want to be extra careful, show me how to compare the downloaded file with SHA256SUMS.txt on the
release page.

At the end, help me open ReelCortex. There are two cases:
- If I used the Windows installer (.exe): the "ReelCortex" shortcut opens it in its own window (or in my
  browser if that window cannot open).
- If I used the one-line command (any system): the "ReelCortex" shortcut, or "s2b open" in a new terminal,
  opens my browser on http://127.0.0.1:8765.
Either way, a short assistant asks where to keep my brain and which AI engine to use.
Explain the choices simply (Claude Code or Codex if I have that plan, an Anthropic API key, or Ollama: free
and 100% on my computer).
```
</details>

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

**Going back to the previous version.** Close ReelCortex, then reinstall the version you want from the
[releases page](https://github.com/Sd-tech-Sol/reelcortex/releases): its `ReelCortex-X.Y.Z-setup.exe` on Windows, or, if
you used the one-line command, the same command with the version you want (the file is checked before it is installed):

```powershell
# Windows (PowerShell)
$env:S2B_VERSION="X.Y.Z"; irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex; Remove-Item Env:S2B_VERSION
```

```bash
# Linux and macOS
curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | S2B_VERSION=X.Y.Z sh
```

Your brain and settings stay as they are: older versions can open a brain made by a newer one.

## Getting started

1. Open **ReelCortex** (desktop shortcut or Start menu, or `s2b open` in a terminal). Installed with the Windows
   installer, it opens in its own window (or in your browser if that window cannot open); installed with the
   one-line command, your browser opens on `http://127.0.0.1:8765`.
2. The first time, a short assistant asks where to keep your brain and which AI engine to use (with a **Test the
   chosen engine** button).
3. Click **+ Learn**, paste links (or drop video files or documents), and watch the queue: each video or document
   becomes a note in **Notes** (and a new neuron in the **Graph**).
4. Browse **Notes** by topic or as an A–Z index, search, and click a note to read it. **Graph** and **Atlas** show the
   same notes as a brain and as stars and planets.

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

1. On the computer: **Settings → Devices**, turn on **Link my devices**, then click **Pair a device**.
2. Scan the **QR code** with your phone, on the same Wi-Fi network (away from home: Tailscale).
3. Add the page to your home screen: it works like an app.

From the phone you can browse and search your brain, read notes, and send videos to the computer
(Android: the *Share* menu; iPhone: an iOS Shortcut).

**In airplane mode too.** Android and iPhone refuse to open a page offline from a computer they don't recognize, so there is one
step first. On the computer, **Settings → Devices → Read in airplane mode** gives it an address phones recognize, thanks to
Tailscale: you agree to the computer's Tailscale name being listed in the public certificate log (only the name, never your notes),
and nothing is opened to the Internet. Then, on the phone, touch the badge at the top and **Open the new address**: no code to
type. Without Tailscale, you can still install your computer's certificate by hand. ReelCortex then shows how much space the copy
takes, with one image per note or with all of them, and copies nothing until you agree. After that you can browse, open notes
and search their full text without a connection, and links you send wait on the phone until the computer is back. For
about 1,200 notes, expect 40 to 60 MB with one image each. The browser hides your phone's free space from us: check
it in the phone's settings, under *Storage*. The copy is tied to the address you opened: always use the same one.

Linked devices are **off by default**, limited to your local network (or your Tailscale network)
and to paired devices, and pairing can be revoked at any time.

**A second computer** (a laptop, say) can link the same way: on its first launch, choose *I already have a
ReelCortex on another device*. It keeps its own copy of the brain, updated every few minutes and readable offline;
links pasted there are learned by the main computer.

## AI engines and cost

ReelCortex is free. It uses **your own** AI subscription or key, or a fully local model. You choose in Settings.

| Engine | What you need | Cost | Where your data goes |
|---|---|---|---|
| **Claude Code** (default) | A Claude plan that includes Claude Code, and Claude Code installed | Included in your plan's usage | Selected frames, transcript and metadata go to Anthropic |
| **Codex** | A ChatGPT plan that includes Codex, and Codex installed | Included in your plan's usage | Same, to OpenAI |
| **Anthropic API** | An API key | Pay as you go (billed by Anthropic) | Same, to Anthropic |
| **Ollama** | [Ollama](https://ollama.com) and a vision model | Free | **Nothing leaves your computer** (as long as Ollama runs on it) |

Transcription (Whisper) always runs on your computer. When a subscription hits its usage limit, the queue can
pause and resume later on its own.

**Ollama without a terminal:** choose Ollama in Settings. If it is not installed, a button opens its official download
page; once it runs, another button downloads the vision model (about 6 GB) with a progress bar. Notes are less good
than with Claude or Codex, and an NVIDIA card with 8 GB is ideal (**Test my computer** tells you).

## Privacy

- **Local-first.** Your notes are files on your computer. No account, no cloud, no server of ours.
- **No telemetry, no analytics.** Besides your AI engine and the video platforms, the app only contacts GitHub to
  check for updates (you can turn it off) and to read a tool a video suggests, without running it. See the
  [FAQ](#faq) for the full list.
- **Only the AI engine you choose** receives the content needed to write a note. With Ollama, nothing leaves your
  machine.
- **Your secrets stay yours.** API keys and cookies are stored in your user settings, never inside the brain.
- **Closed by default.** The app listens on `127.0.0.1` only, unless you turn on linked devices.

Details and the threat model: [SECURITY.md](SECURITY.md).

## Platform support

| Feature | Windows | Linux | macOS | Phone |
|---|---|---|---|---|
| 3D brain, graph, atlas, search | ✅ | ✅ | ✅ | ✅ 2D by default, 3D if the device can |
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

Every answer below describes what the current version actually does. If you find a gap between this FAQ and the
app, please [open an issue](https://github.com/Sd-tech-Sol/reelcortex/issues).

### The basics

<details>
<summary><b>What exactly happens to a video?</b></summary>

1. [yt-dlp](https://github.com/yt-dlp/yt-dlp) downloads it to a temporary folder (720p at most, 480p for a video
   longer than 20 minutes).
2. Whisper turns the speech into text **on your computer**. It detects the language automatically.
3. About one picture per second is taken (fewer on long videos), near-duplicates are removed, and up to 16 are kept
   for the AI (one every 3 minutes or so on a long video, up to 32).
4. Your AI engine receives the transcript, the title, author, description and link, those pictures and your list
   of categories. It returns the note. A transcript longer than about 20 minutes of speech is first read in parts:
   the AI takes reading notes on each, then writes the note from all of them.
5. The note is saved as a Markdown file in the right category folder, with up to 8 pictures (12 for a long video or
   a document; WebP, 480 px wide). If no category fits, the AI creates one (you can turn that off).
6. The temporary download is deleted.
</details>

<details>
<summary><b>And a PDF or a Word document?</b></summary>

Drop it on the page (or in the drop box folder). ReelCortex reads its text page by page and, for a PDF, the pictures
it contains (diagrams, photos; tiny icons and repeated logos are skipped), all on your computer. Your AI engine
receives that text, with `[p. N]` page markers, and up to 16 of those pictures, and writes one note (in parts when the
document is long). The document is not copied into the note: one you drop on the page is moved to the processed
folder afterwards, like a video, and the note says which file and how many pages it came from. A scanned PDF without real text cannot be read yet.
</details>

<details>
<summary><b>Does each note keep the link to its video?</b></summary>

Yes. The link appears in plain sight at the top of the note in the app and at the bottom of the Markdown file, with
the creator, the length and the publication date when the platform provides them. For a file you gave, the note
shows its name, its length or number of pages, its size and the date it was added.
</details>

<details>
<summary><b>Is it really free?</b></summary>

Yes, the app is free and open source ([MIT license](LICENSE)). The note-writing step uses your own AI: a Claude or
ChatGPT plan you already have (Claude Code, Codex), an Anthropic API key (pay as you go), or
[Ollama](https://ollama.com) on your own computer, which costs nothing. See [AI engines and cost](#ai-engines-and-cost).
</details>

<details>
<summary><b>Do I need an account?</b></summary>

Not with us: there is no ReelCortex account and no ReelCortex server. You only need what your AI engine needs
(none for Ollama), and for private videos, to be logged in to the platform in your browser.
</details>

<details>
<summary><b>Which platforms can I learn from?</b></summary>

Anything [yt-dlp](https://github.com/yt-dlp/yt-dlp) can download for your account: Facebook and Instagram reels,
YouTube Shorts and full YouTube videos, TikTok, Vimeo… short or long. You can also drop video files you already have
(MP4, AVI, MKV, MOV, WebM…) and documents (PDF, Word, OpenDocument). Platforms change often: when downloads start
failing, update the downloader with `s2b update` (or update the app).
</details>

<details>
<summary><b>How long does one video take?</b></summary>

It depends on your computer, the video's length and your AI engine. On the maintainer's Windows PC, with Claude Code
and Codex working in parallel, the last 218 real videos produced a new note every 58 seconds (median; half of them
between 48 and 71 seconds). Ollama on a computer without a graphics card is slower.
</details>

### Privacy and safety

<details>
<summary><b>What leaves my computer?</b></summary>

- **To the AI engine you chose:** for each video, the transcript, title, author, description, link, up to 16
  pictures (32 for a long video) and your category names; for a document, its text, its name and up to 16 of its
  pictures. With Ollama, this stays on your computer.
- **To the video platforms:** the download itself, and the video's details and thumbnail for the quick sort.
- **To Hugging Face:** the download of the voice and search models, once each. What you say into the microphone is
  transcribed on your computer and then deleted: it never goes out.
- **To GitHub:** the update check, at most once a day. It only asks for the latest release. You can turn it off in
  Settings.
- **To GitHub, PyPI or npm:** when a video shows a tool and the AI suggests it as an improvement for your
  brain, the security check downloads that repository or package to read it. It is never run or installed. With Ollama as the engine,
  this check waits until you approve the improvement.

Nothing else goes out unless you turn it on: linked devices, self-learning topics (a daily YouTube search on a
subject you choose), or fetching the full source of a toolbox item (off by default, one click per item). There is no
telemetry and no analytics. The interface loads nothing from the Internet.
</details>

<details>
<summary><b>Can it run completely offline?</b></summary>

Yes, for video files and documents you drop in, with the Ollama engine: after the speech model (about 480 MB) and your Ollama
model are downloaded once, a note can be written with no Internet connection. Links obviously need the Internet to
download the video.
</details>

<details>
<summary><b>Will my videos and notes be used to train AI models?</b></summary>

ReelCortex has no server and collects nothing. What your AI provider does with what it receives depends on its own
terms and your account settings (Anthropic for Claude Code and the API, OpenAI for Codex). If you want no provider
at all, use Ollama: nothing leaves your computer.
</details>

<details>
<summary><b>Can the AI change files or run commands on my computer?</b></summary>

Not when writing notes. Claude Code is started with the **Read** tool only, Codex in its **read-only** sandbox, and
the API and Ollama only receive text and pictures. They return the note as text, and ReelCortex writes the file.

The optional improvements the brain suggests never apply without your click. Tool improvements
are coded in a copy of the program, and their tests run in a container with no network. You read the changes before
you integrate them, and you can undo them.
</details>

<details>
<summary><b>What happens to the videos?</b></summary>

- **Links:** the download is temporary and deleted once the note is written. To keep a copy, set
  `garder_video = true` in the brain's settings (`s2b config --open`); copies go to `.s2b/videos`.
- **Files dropped in the brain's drop box:** moved to `00_BOITE_DEPOT/03_VIDEOS_TRAITEES` once processed, never deleted unless you
  set `supprimer_videos_deposees = true`.
- **Files added from anywhere else:** left exactly where they are.

A note made from a link keeps that link and, when the platform provides it, the creator's name. A note made from a
video file keeps the file's name as its source.
</details>

<details>
<summary><b>Where are my API key and cookies kept?</b></summary>

In your user settings folder (`%APPDATA%\reelcortex` on Windows, `~/.config/reelcortex` on Linux,
`~/Library/Application Support/reelcortex` on macOS), never in the brain. The app never sends them back
to the browser page: it only shows whether one is saved.
</details>

### Using it

<details>
<summary><b>Some videos say “log in to see this”.</b></summary>

In Settings you can let yt-dlp use your browser's session (Firefox works best on Windows) or a `cookies.txt` file.
Cookies stay in your user settings, never in the brain.
</details>

<details>
<summary><b>Can I get back the reels I sent myself on Messenger?</b></summary>

Yes. Download your Facebook data (Messages, JSON or HTML format), then drop the ZIP into the app or run
`s2b import export.zip`. Every video link is added to the queue, without duplicates.
</details>

<details>
<summary><b>What if I add the same video twice?</b></summary>

A link that was already processed is never processed again, even written differently (share link, mobile link…).
If a *different* video teaches the same thing, the AI compares the two notes:

- nothing new: no new note, and the video is added as a second source of the existing note;
- something new: both notes are kept and linked;
- more complete: the new note replaces the old one, which is moved to an archive folder.
</details>

<details>
<summary><b>The AI got something wrong. Can I fix a note?</b></summary>

Yes, and you should check anything important (health, safety, law, money) at the source. Doubtful claims go into a
**“To verify”** box, and estimated quantities are marked **≈**. Notes are plain Markdown files: edit or move them in
any editor, then run `s2b reindex` so search sees the change.
</details>

<details>
<summary><b>Does it work with Obsidian?</b></summary>

Yes. A brain is a folder of Markdown notes with front matter and relative image links. Open it as an Obsidian vault,
sync it with Syncthing or a cloud drive, or ask Claude Code / Codex questions inside the folder (it includes an
`AGENTS.md` that explains how to search it).
</details>

<details>
<summary><b>Which languages does it understand?</b></summary>

The interface is in English and French. Videos can be in any language Whisper understands; it detects the language
by itself. Notes are written in your brain's note language (the interface language when the brain was created);
you can change it with `langue_fiches` in the brain's settings (`s2b config --open`).
</details>

<details>
<summary><b>Can I have several brains?</b></summary>

Yes. Switch in **Settings → Brain → Change folder…**, or open one directly with `s2b --cerveau <folder> open`. You
can also show another brain or folder inside yours, read-only.
</details>

<details>
<summary><b>Can I use it on my phone?</b></summary>

As a companion of your computer: browse, search and read your brain, and send videos to the computer, on your home
Wi-Fi after pairing with a QR code. The download, transcription and AI need the computer. See [Phones](#phones).
</details>

### Install and computers

<details>
<summary><b>I'm not technical. How do I install it?</b></summary>

Use the ready-made prompts at the top of the [Install](#install) section: copy one into your AI assistant
(ChatGPT, Claude, Gemini, Copilot, Claude Code, Codex…). It finds out whether you have Windows, macOS or Linux and
guides you, one step at a time, with the official commands only.
</details>

<details>
<summary><b>How much disk space does it take?</b></summary>

Measured on a real install: the program and its Python environment take about 475 MB, and the speech model about
480 MB, downloaded once. In a real brain of 210 notes, a note with its pictures weighs 68 KB at the median, 95% of
notes are under 190 KB, and the largest is 530 KB.
</details>

<details>
<summary><b>Do I need a graphics card?</b></summary>

No. Whisper runs on the processor; if an NVIDIA card with CUDA is available, it is used automatically. The 3D views need WebGL
in your browser; without it, the brain is shown in 2D.
</details>

<details>
<summary><b>Does it work on an old computer?</b></summary>

Yes: transcription is slower, and you can use the 2D view (`?2d`) or turn off the glow (`?sanslueur`). The `base`
Whisper model (Settings) is faster than the default `small`.
</details>

<details>
<summary><b>Does it work on Mac and Linux?</b></summary>

Yes, with the same features except one: on macOS the screensaver cannot follow the computer's sound without a
virtual audio device such as BlackHole, so it uses the microphone or a browser tab's sound instead (see
[Platform support](#platform-support)). The automatic tests run on Windows, macOS
and Linux, but the maintainers have not yet tried it on a real Mac. Feedback is very welcome.
</details>

<details>
<summary><b>Will an update erase my notes?</b></summary>

No. The program and the brain are separate: updates and uninstalling never touch your brain folder or your settings.
</details>

<details>
<summary><b>How do I uninstall it?</b></summary>

- **Windows installer:** Settings → Apps → ReelCortex → Uninstall.
- **One-command install:** close ReelCortex, then run the same command with `S2B_DESINSTALLER=1`. It removes only what it had
  put there (program, shortcut, start with Windows):
  - Windows: `$env:S2B_DESINSTALLER=1; irm https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.ps1 | iex; Remove-Item Env:S2B_DESINSTALLER`
  - Linux and macOS: `curl -fsSL https://raw.githubusercontent.com/Sd-tech-Sol/reelcortex/main/install.sh | S2B_DESINSTALLER=1 sh`
- Before deleting a folder by hand, check in Settings › Essentials where your brain is: it must not be inside.

Your brain folder stays where it is: delete it yourself only if you no longer want your notes.
</details>

## Built by

Designed, built and maintained by [@Sd-tech-Sol](https://github.com/Sd-tech-Sol), with AI pair-programmers (Claude
and Codex) working from written tasks, automated tests and reviews. Ideas, bug reports and pull requests are welcome.

## Legal notice

ReelCortex is a personal tool to **remember what you learned**. You are responsible for how you use it:

- **Respect the terms of service** of the platforms you use. Some platforms do not allow downloading their videos.
- **Respect creators' rights.** Notes made from links keep the link and, when the platform provides it, the creator's name. Do not republish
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

**Credits.** The 3D brain model comes from the [Human Reference Atlas](https://humanatlas.io/) (HuBMAP, 3D reference
object library, VH Male brain, based on the Allen brain atlas), licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It was simplified for the browser; the credit is also
shown in the app's brain settings.
