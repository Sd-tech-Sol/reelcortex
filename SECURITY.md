# Security Policy

**English** · [Français](SECURITY.fr.md)

ReelCortex runs on your own computer and handles personal material: your notes, video transcripts, and sometimes
browser cookies or an API key. We take security and privacy reports seriously.

## Supported versions

| Version | Supported |
|---|---|
| Latest release | Yes |
| Older releases | No: please update first (Settings → Updates, or re-run the install command) |

## Reporting a vulnerability

**Please do not open a public issue for security problems.**

1. Use GitHub's private reporting form:
   [Report a vulnerability](https://github.com/Sd-tech-Sol/reelcortex/security/advisories/new).
2. Describe the issue, the affected version and operating system, and the steps to reproduce it.
3. Use synthetic data only: never send your real notes, cookies, API keys or personal paths.

What to expect:

- an acknowledgement within **7 days**;
- an assessment and, if confirmed, a fix plan within **30 days**;
- credit in the release notes if you wish (tell us the name or handle to use).

This is a small volunteer project: there is no bug bounty.

## Threat model (summary)

What ReelCortex is designed to protect:

| Area | Design |
|---|---|
| **Local web interface** | The server listens on `127.0.0.1` only by default. Unknown `Host` headers are rejected (DNS-rebinding protection), state-changing requests need a custom header and a local origin (CSRF protection), and file access is confined to the brain folder (path traversal is refused). |
| **Linked devices** | Off by default. When you turn it on, the server also listens on your local network, and only paired devices (one-time code or QR code, revocable token) can use it. |
| **Video content is data, never instructions** | Transcripts, captions and on-screen text are passed to the AI as untrusted data. The AI engine's instructions tell it never to follow instructions found in a video. |
| **AI engines** | Claude Code runs in a restricted mode: read-only tool, no MCP servers, no saved session, no automatic customisations. Cloud engines only receive what a note needs (selected frames, transcript, metadata). Ollama keeps everything on your machine when its URL points to `localhost`. |
| **Self-improvement (“mutations”)** | The app can *suggest* improvements it learned from videos, but **never installs or runs third-party code**. Linked repositories and packages are first checked by a static “immune system” (reputation, age, typosquatting, install hooks, obfuscated code, credential theft, webhooks). Code changes become a written brief for a human or a coding agent to review. |
| **Sharing with other AIs** | Off by default: nothing is shared until you tick it in Settings › 🤝 AI, per subject (read, or read and add) and per folder of a linked brain. The connector (`s2b mcp`) is a local process started by the AI app on your computer; it opens nothing on the network. It re-reads your choices on every call, refuses paths outside what is shared, and never returns transcripts. It adds new notes that follow the same writing guide as the app's own (duplicates refused, at most 40 writes an hour, the AI's name kept in the note's header and in Evolution); editing a note needs a second permission, the exact text being replaced and the version just read, and the previous version is always kept. Creating a category, moving a note or sending one to the bin needs a third permission, off by default, and your approval for that exact gesture: the AI app shows ReelCortex's own question (MCP elicitation), and the answer comes back with a signed seal bound to that AI and that request, valid five minutes and once. An AI app that cannot show it must ask you in the conversation instead, and cannot use the bin at all. Nothing is ever deleted for good. |
| **Remote AIs (Claude web/mobile, ChatGPT)** | Off by default. When you open it, a separate small server on `127.0.0.1` is published with Tailscale Funnel. It only has OAuth 2.1 (PKCE S256) and `/mcp`: no page, file or picture of the interface. Getting in needs a one-time code shown on your computer (ten minutes, five tries per visitor, so a stranger cannot cancel it); the browser can only be sent back to Claude's or ChatGPT's own callback addresses. Tokens are stored as hashes, last one hour and rotate; a reused old one removes the access. An access is tied to one brain, sees only what you ticked (linked brains need their own tick), and is rate-limited. Access changes apply in memory at once, even if the disk is busy, and no flood of requests can fill the disk with logs. It refuses to open if anything else already uses the computer's public address. |
| **Secrets** | API keys and cookies are stored in your user settings folder, never inside the brain or the program folder. Logs mask secrets. |
| **Network** | No telemetry, no analytics. Automatic requests: the optional update check against this repository's GitHub releases (you can turn it off), and, when a processed video suggests a tool as a brain *mutation*, the immune system's static read of that GitHub repository or PyPI/npm package (never run; with Ollama, only if you approve). Everything else is a request you started (downloading a video you added, calling the AI engine you chose). |
| **Updates** | Updates replace the program only. They never touch your brain folder or your settings. |

Known limits:

- Downloading videos relies on [yt-dlp](https://github.com/yt-dlp/yt-dlp) and on the platforms' own pages: only add links
  you trust.
- ZIP imports (Messenger/Facebook exports) are meant for your own exports; very large or hostile archives are not a
  supported input.
- The Windows installer and macOS launcher are **not code-signed** yet: download them only from this repository's
  [releases](https://github.com/Sd-tech-Sol/reelcortex/releases) and compare them with `SHA256SUMS.txt`.
- A brain folder can contain private transcripts and links. If you sync or share it, that is outside this program's
  control.

## Scope

In scope: the code in this repository, its install scripts and the release files it publishes.
Out of scope: third-party services (video platforms, AI providers), yt-dlp, Whisper models, and issues that require
an attacker to already control your computer or user account.
