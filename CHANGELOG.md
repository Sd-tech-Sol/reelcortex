# Changelog

**English** · [Français](CHANGELOG.fr.md)

All notable changes to ReelCortex are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
While the version starts with `0.`, minor versions may include breaking changes; your brain folder and settings
are always kept.

## [Unreleased]

## [0.11.40] - 2027-01-02

### Added

- **Your AIs can organize your brain, with your approval every time**: create a category, move a note, send one to the bin. One checkbox in Settings › 🤝 AI, off at
  first. In Claude, ReelCortex's request appears with a button to accept and one to refuse. An AI that cannot show it must ask you, and has no access to the bin.
- **All my topics, even future ones**: a single checkbox instead of ticking each topic.

### Changed

- The AI connector also speaks version 2026-07-28 of the MCP standard; earlier versions still work.
- **Graph** has its own button next to **Brain** and **Notes** at the top, instead of a “⋯” menu.
- The opening animation ends by itself and shows your home screen.

### Removed

- **The Atlas** (stars and planets) is gone: the brain, the notes and the graph already show the same notes. No note is touched. ReelCortex no longer asks your AI to
  imagine a world for each new category, which leaves more of its usage for your videos.

### Fixed

- A category created by another program (Claude Desktop, for example) now appears right away in the open window.

## [0.11.39] - 2027-01-02

### Added

- **Move to bin**, at the bottom of each note: the note and its images go to your computer's Recycle Bin or Trash, where you can get them back. On a drive without
  one (network, USB stick), the note is set aside in your brain folder instead: nothing is ever erased for good. An AI cannot do this.

### Changed

- **A note added by Claude or ChatGPT now looks like the ones ReelCortex writes**: same writing guide, same sections, same layout, same source line. The line
  “added by…” is gone from the note; *Evolution* says which AI added it.
- Clearer rules for your AIs: add only when you ask, look first, one topic per note, invent nothing. ReelCortex refuses a duplicate or an incomplete note and says why.

### Fixed

- The “previous versions” of a note no longer stay on screen when you open a document from a linked brain.

## [0.11.38] - 2027-01-01

### Fixed

- **The brain moves smoothly.** Going from one button to the next used to cut the movement short, and the brain jumped by up to 13 degrees in a single image. It now
  glides from one movement to the next. The seven reactions and the step back behind a window start and stop gently.
- Opening *Notes* no longer freezes the brain for a moment: the cards arrive in small batches.

## [0.11.37] - 2027-01-01

### Added

- **Your brain in Claude on the web and on your phone, and in ChatGPT.** In Settings → AI, open remote access, paste the address in your AI and type the code
  shown on your computer. Closed at first; your AI only sees the topics you ticked, and you can remove it at any time. Needs Tailscale (free).
- **An AI can edit a note when you ask**, if you tick it. The previous version is always kept: compare and put it back at the bottom of the note.

### Fixed

- **Settings → AI: every click now counts.** Unticking a topic while the previous change was still being saved could be lost: the box looked empty, but the AI
  could still read. Now the last click always wins, and if saving fails the boxes show the real choice again.
- **Your linked devices are safer.** If their settings file was briefly locked by another program, ReelCortex could start over with an empty one. It now waits,
  and never overwrites what it could not read.
- Connections cut in the middle no longer grow the program log without end, and that log now has a maximum size.
- On a phone, a scrolled panel no longer slides sideways.

## [0.11.36] - 2027-01-01

### Fixed

An independent review looked for ways to lose, overwrite or duplicate a note. It found 17, most of them needing two things to happen at the same instant.

- **Editing while sorting:** if another program changes a note while ReelCortex files it, both changes are kept. "Undo" keeps a label you corrected since.
- **Removing a topic** while one of its notes is open elsewhere: nothing moves, nothing is duplicated, and the screen names the note to close.
- **"Delete videos after learning"** only ever deletes the exact video that was learned, even if another one with the same name has just arrived.
- **Two files dropped with the same name** at the same moment are both kept. So are a note received from your other computer and the one you were correcting.
- **Backup:** a note moved during the backup is no longer missed. Copies already in the cloud folder are checked again, and a damaged one is redone.
- **Restoring** never replaces a file, says when a password only opens the earlier backup (and asks first), and a document still waiting to be learned is learned
  once, in the new folder.
- **Phone:** a late answer no longer replaces a newer note. A folder your computer can't open for a moment, or an unplugged drive, no longer empties the copy.
- Links: none is cut off in a very long text, none is lost when a reading is interrupted, and "Stop following" keeps the ones still waiting.
- A power cut right after a note is written no longer creates a second one. Very long content is tightened in stages instead of being cut off silently.

## [0.11.35] - 2027-01-01

### Fixed

- Saving **Edit access** for a phone silently removed its right to keep a copy, and the phone then erased its notes. The checkbox is now shown,
  nothing hidden is ever changed, and removing a copy asks first.
- Opening ReelCortex from a link in another app said "not paired yet" on a phone that was. The page now checks again and opens.
- When a phone isn't allowed to keep a copy, it says where to allow it. The "over the Internet" checkbox says it isn't needed with Wi-Fi or Tailscale.

## [0.11.34] - 2027-01-01

### Changed

- **The phone always reads its own copy, right away.** In airplane mode with Tailscale on, every tap waited up to six seconds for the computer
  before using the copy. Now notes, pictures and search open from the phone at once, and the computer is only asked in the background: if it has
  something newer, the screen updates by itself. A new version of ReelCortex is fetched completely before it replaces the old one.

### Fixed

- While your notes are loading, the Notes window no longer says "0 notes" or "your brain is empty". Cards show an icon at once until their
  picture arrives, and a slow note opens immediately with its title and summary.

## [0.11.33] - 2027-01-01

### Added

- **Airplane mode without installing anything on the phone:** in Settings → Devices, "Read in airplane mode" gives your computer an address
  that phones recognize, thanks to Tailscale. On the phone, one button takes you there with the same access and settings. Nothing is opened to
  the Internet; you are told first that the computer's Tailscale name becomes public. The certificate renews itself.
- When your notes are on the phone, a button puts the ReelCortex icon on the home screen (browsers that allow it).

## [0.11.32] - 2026-12-31

### Fixed

- **Airplane mode on a real phone:** Android and iPhone refuse to reopen a page offline from a computer they don't recognize, so the copy was
  there but nothing opened. ReelCortex now checks first, shows the missing step (installing your computer's certificate) and never says
  "Copy" when it wouldn't work.
- When the copy is done, the window says so clearly: "Your notes are on this phone", everything up to date, ready for airplane mode. Checking
  for updates no longer looks like a new copy when nothing has changed.

## [0.11.31] - 2026-12-31

### Added

- On the phone, **Search your brain** is right there when you open the app, above the buttons.
- Before copying your notes to the phone, ReelCortex shows how much space the copy takes and waits for your OK. Choose one image per note or
  all of them, follow the progress, stop and resume whenever you like.
- **Evolution** has milestones: topics, depth, months of learning, sources, tools, linked brains, improvements. Each shows how far the
  next one is. Taking a break never costs you anything.

### Changed

- Your brain's levels no longer stop at 200 notes: there is always a next one. Existing brains move to the right level on their own.

### Fixed

- **Airplane mode:** the phone now really keeps its copy. With a large brain, it gave up waiting for the computer and showed "Copy" with
  nothing copied, so search, notes and the Atlas did nothing offline.
- Offline search reads the full text of your notes, and a note that isn't on the phone says so.
- Pressing Enter right after typing a word shows its results.
- A second computer now waits long enough for its first copy of a large brain.

## [0.11.30] - 2026-12-31

### Fixed

- Searching for one or two words now lights up only the notes that contain them. Notes that are close in meaning are under "Other results".
- The search is ready to type in as soon as you click the magnifier: the first letter is no longer lost.

## [0.11.29] - 2026-12-31

### Added

- The brain reacts when you hover over a button or click it, and each button has its own reaction. The **Reactions** slider in the
  equalizer adjusts them or turns them off.

### Fixed

- When no note contains your words, the search no longer says "1 found": it shows suggestions, labelled as such.
- During a search, the mouse only picks the points of the notes that were found.

## [0.11.28] - 2026-12-31

### Fixed

- The **microphone** button is also in the Notes window that opens from the brain.

## [0.11.27] - 2026-12-31

### Added

- **Microphone** button on the home screen and in the Notes search: click, speak, and your words are written in the search. You can
  correct them. Your voice is transcribed on your computer and then deleted; it is never sent to the Internet.

### Changed

- A voice model that is already downloaded opens without contacting the Internet.

## [0.11.26] - 2026-12-30

### Fixed

- With two AIs at the same time, one could stop before the end of the queue (introduced in 0.11.25). No note was lost.
- A brief failure no longer stops an AI for good: it resumes where it was.

## [0.11.25] - 2026-12-30

### Added

- **Try again** button when the brain does not respond. ReelCortex also retries on its own.
- **Access paused**: access you give is for one brain only. When you open another one, you choose whether the person can see it too.
- `S2B_VERSION` and `S2B_DESINSTALLER` in the one-command install: go back to a given version, or remove everything cleanly.

### Fixed

- **Backup**: an interrupted copy can still be restored, previous versions are kept, and every restored file is checked.
- **Notes**: two additions at the same time no longer overwrite each other. A cut loses neither the note nor the original video.
- **Settings**: a refused setting goes back to its previous value and says so, instead of looking saved.
- A failure no longer shows “0 notes”. Search no longer shows results for an earlier word.
- **Phone**: readable text in the light theme; waiting links are no longer dropped silently; sorting buttons are no longer covered.
- **Keyboard**: closed panels are no longer in the Tab path, and a window keeps the focus.
- Long documents: a part the AI did not read is reported in the note.
- A narrow window no longer lowers the brain's quality. Appearance shows the quality in use.
- Uninstalling one copy no longer removes another copy's start with Windows.

### Security

- Connected AIs never receive the transcript, an outdated version of a document, or a “local only” folder.
- Updates check the file's fingerprint before installing it.
- With Ollama, no online check is made before you agree.
- The log also masks passwords, invitations and codes.

### Changed

- Large queues and the duplicate search are much lighter.

## [0.11.24] - 2026-12-29

### Added

- **Close ReelCortex** from Settings › Essentials.

### Changed

- **No more small window in the taskbar.** Opened in the browser or started with Windows, ReelCortex shows nothing else.
- With `CERVEAU.cmd`, opening is faster: components are only reviewed after an update.

## [0.11.23] - 2026-12-29

### Changed

- **A calmer background.** The rays of light in the water are off by default. A “Rays” slider in the equalizer turns them back on.

### Fixed

- On a short screen, all the equalizer sliders fit without scrolling.

## [0.11.22] - 2026-12-29

### Added

- **An equalizer for the brain.** A button next to the zoom opens nine sliders: all the light at once, the note points, their
  size, the brain, the links, the glow, the background, the currents and the movement. The brain changes live, right beside it.
- **Six ready-made ambiances** (Balanced, Soft, Notes first, Lace, Lively, Calm), and your own to save.

### Improved

- **Faster opening.** Notes that have not changed are no longer read again on every display.
- The first search no longer waits: the engine gets ready as soon as you click in the search box.

### Fixed

- A small start-up dot kept blinking forever at the centre of the brain.

## [0.11.21] - 2026-12-29

### Fixed

- **The menu at the top really changes the brain.** Pick a linked brain: its documents light up, one folder per region; you can go in,
  search and open them. “All” is now called “My brain”.
- **The brain keeps its fine detail.** A window covered by another one was mistaken for a slow computer, and the brain stayed in its
  lighter version for 7 days. On a computer, nothing is lowered silently any more.
- **Softer note points**: finer and less dazzling in crowded regions.
- **The app always reopens on your own brain.** Reopened on a linked brain, it showed “0 notes”, as if everything were gone. In a
  linked brain, the bottom of the screen now says which one, with “Back to my brain”.

## [0.11.19] - 2026-12-29

### Changed

- **A calmer look**: one colour, the brain's own; solid buttons, clear tabs, a single frame per window, fewer glows, consistent
  text sizes and spacing, line drawings instead of emojis. The brain itself is unchanged.

## [0.11.18] - 2026-12-29

### Changed

- **Clearer, more professional wording** across the app, in English and French: no more slang, and no more emojis in front of
  titles and buttons.
- **New names**: “Mutations” is now “Self-improvement”, “Immune system” is now “Security check”, “Lobes” are now “Linked
  brains” and “Reflexes” are now “Saved instructions”. They work exactly as before, and so do the `s2b` commands.

### Fixed

- **Searching with a linked brain**: documents sharing only a small word (“for”, “with”) filled the list, ahead of your
  slightly less close notes. Documents with all your words stay on top; those with most of them go to the lower group, a few
  only; the rest are gone.
- **Real titles** of notes are shown in the search list even while you are viewing a linked brain, instead of file names.

## [0.11.16] - 2026-12-29

### Changed

- **Search by meaning now shows two groups.** On top, the notes that answer well; below, more discreet, the ones that are
  “a little less close”: they resemble the best ones, or mention your words in passing. The brain lights up only the first
  group. Everywhere you search, paired phone included.

## [0.11.15] - 2026-12-29

### Added

- **Search by meaning** (Settings › Essentials). Finds a note even without the exact word: “get ready to meet an employer”
  finds your notes on job interviews. Works in every search of the app, paired phone included. Off until you check the box;
  a free model of about 235 MB is then downloaded once. Everything happens on your computer: no note and no question leaves it.

## [0.11.14] - 2026-12-29

### Added

- **Related notes**: at the bottom of a note, the ones about the same subject, with what they have in common. Click to open one.
  Weak links are left out, and nothing is written in your notes.

## [0.11.13] - 2026-12-29

### Added

- **Start ReelCortex with Windows** (Settings › Essentials › Startup). Silently, when you sign in: no page opens, and your phone
  can reach it as soon as the computer is on. Off until you check the box. If you turn it off in Windows, that is respected.

### Fixed

- **The desktop icon finds the ReelCortex that is already running**, even when another program uses port 8765. It used to
  start a second one.
- **ReelCortex remembers a port used by another program** and leaves it alone, so its own address stays the same.

## [0.11.12] - 2026-12-29

### Changed

- **Tap or click outside a window to close it, everywhere**: brain, Graph, Notes and Atlas, on the phone and on the computer.
  You no longer need to find the button that opened it. On a phone, that tap only closes the window. With a mouse, clicking
  another note opens it instead, and turning the graph closes nothing. Text you started typing in a window is never lost.

### Fixed

- In the Graph, the Help button no longer falls off medium-sized computer screens.

## [0.11.11] - 2026-12-29

### Fixed

- **ReelCortex always opens on the brain.** Visiting Notes or the Graph used to change the home screen without saying so,
  even when you had chosen one. Only the Home screen setting, in the 3D brain settings, changes it now. If you had chosen
  another home screen there, choose it once more.

## [0.11.10] - 2026-12-29

### Fixed

- **Removing a device, a guest or a topic always asks its question inside the app.** The question used to be a browser
  pop-up. If the browser blocked it, nothing was removed and nothing said so. The button now says exactly what it does,
  and Esc cancels without closing the settings behind it.

- **The phone version works from end to end.** Toolbox and Settings answered "Not Found": the toolbox now opens your tools
  to read, and Settings holds what can be set on the phone. What can only be done on the computer is no longer offered.
- **The brain no longer dazzles.** Its light follows the number of notes and the size of the screen, on the phone and on the
  computer. A new Brightness setting (Soft, Normal, Bright) lets you adjust it.
- **The Notes window came back without its frame** after a visit to the Graph.

### Changed

- **Notes: tap a category to go inside it.** Search then looks only in that category, and one tap searches everywhere else.
  Coming back from a note returns to the same place. On a phone, the keyboard no longer opens by itself.
- **Much lighter on a phone.** The first opening downloads about three times less, the brain draws less, and nothing is
  drawn behind an open window. The offline copy waits for you to stop touching the screen, and resumes where it stopped.
- **Opening a note is about ten times faster on the computer side** with a large brain (1,200 notes).
- **The phone's Back button closes what is in front**, one layer at a time, instead of leaving ReelCortex.
- On a phone, touching the brain enters the region first; its notes are then listed.

## [0.11.9] - 2026-12-28

### Security and privacy

- **The app log no longer lets a token through.** Access tokens, cookies, invitation links and keys written in a longer
  form are now hidden, and so is the name of your personal folder, including in older lines you read or copy.
- **Broken or oversized requests are refused cleanly** by every action, instead of failing with an internal error.
- Keys, cookies and backup passwords are private from the moment their file is created (Linux and macOS).
- A note can no longer show a fake button.

### Changed

- **Large brains open faster.** Links between notes are computed about ten times faster at 6,000 notes, and reused until
  a keyword changes. The links themselves are the same.
- On a phone, the bottom bar shows all five buttons without cutting off the last one.
- Screen readers now get a proper name for the brain view and its back button.

### Added

- The README explains how to go back to the previous version. Your brain and settings stay as they are.

## [0.11.8] - 2026-12-28

### Fixed

- **Large scanned PDFs are read to the end.** Reading a long scanned PDF was interrupted by the regular check for new
  files and started over from the first page, so it could never finish. Each page is now kept as soon as it is read.

## [0.11.7] - 2026-12-28

### Added

- **Text in photos, screenshots and scanned PDFs.** In your linked brains, ReelCortex now reads the text inside images
  and scanned pages, so a scanned letter or a screenshot of a message can be found by its words, by you and by the AIs
  you share it with. It all happens on your computer: the reading models come with the program, and nothing is sent or
  downloaded. It runs in the background after indexing, reads identical copies once, picks up where it left off, and
  can be turned off in Settings › Brains.
- When an AI reads such a document, it is told that the text was read from an image and may contain mistakes.

## [0.11.6] - 2026-12-28

### Added

- **Search one brain only.** A connected AI can now search a single linked brain or a single topic by name
  ("in the garden brain"), and every search says how many documents answer in each brain.
- **Long documents to the end.** An AI can ask for the rest of a long document instead of stopping at the first part.

### Fixed

- **Linked brains are no longer drowned out.** For a connected AI, your own notes used to fill every result, so an
  answer kept in a linked brain could stay invisible. Results are now ranked together: documents that cover the most of
  the question come first, wherever they live.
- **Better ranking.** Words close to each other and words in the title count more; folder and file names of linked
  brains are searched too; a short word is matched whole; technical files, archives and exports come after real
  documents, and identical copies are shown once.

## [0.11.5] - 2026-12-28

### Added

- **Share chosen parts of your brain with another AI.** Settings › 🤝 AI lists your subjects with two boxes:
  **Read** and **Add**, plus your linked brains, whole or folder by folder. Nothing is shared until you tick it,
  and unticking cuts access at once.
- **Local MCP connector** (`s2b mcp`). Claude Desktop and Claude Code can search the shared notes first, read
  them, and add new notes that follow the ReelCortex note template (title, summary, Markdown content, keywords).
  Added notes are marked with the AI's name; nothing is ever changed or deleted. It runs on your computer only:
  nothing is opened on the network.
- **Connect to Claude Desktop** button: adds only the `reelcortex` entry to Claude Desktop's settings and keeps
  everything else. The Claude Code command is shown, ready to copy.

## [0.11.4] - 2026-12-28

### Added

- **One-click update for a git working copy.** Settings › Version and updates now shows **Update** for a git
  install too. The brain closes, the copy fast-forwards (`git pull --ff-only`, never a merge), the program is
  reinstalled and the brain reopens. A copy with local changes, or not tracking a remote branch, is left alone and
  the reason is shown.

### Fixed

- **Check now** always tells you the result, even when nothing changed, and shows when it last checked.

## [0.11.3] - 2026-12-26

### Fixed

- **The Atlas stays the Atlas of planets.** Zooming in on a planet with the mouse wheel now opens its gallery of
  notes, like a click, instead of dropping you on the ground view. The ground view stays in the screen saver and the
  guided tour.

## [0.11.2] - 2026-12-26

### Changed

- **Light in the brain's water.** Behind the 3D brain, soft rays of light now come down from the surface and gentle
  caustics ripple near the top, in the colours of the chosen theme. The brain itself is unchanged. The *Light* detail
  level keeps the plain background, and with reduced motion the light stays still.

## [0.11.1] - 2026-12-25

### Fixed

- The `LISEZ-MOI.txt` file inside a backup now points to the right place: Settings › Essentials › Backup to your
  cloud › *Restore a backup…* (it said Settings › Brains).

## [0.11.0] - 2026-12-25

Your brain, backed up in your own cloud.

### Added

- **Backup to your cloud.** Settings › Essentials › *Backup to your cloud*: pick your OneDrive, Google Drive, Dropbox
  or iCloud Drive folder (or a USB drive) and the brain is copied there on its own, every hour, day or week. Only what
  changed is copied, nothing is ever deleted from the backup, and a password can encrypt it so the cloud can't read
  your notes or even their names. *Restore a backup* rebuilds the brain in an empty folder on a new computer. Off by
  default; your cloud app does the uploading, never a server of ours.

## [0.10.0] - 2026-12-25

The 3D brain release: ReelCortex now opens on a real 3D brain, learns all night, follows you on a second computer
and on your phone (even offline), and comes with 18 new video guides.

### Added

- **Open what you just learned.** In Learn, “✓ Recently learned” comes first, newest at the top, each with
  *Open the note*; the new-note notice has an *Open* button too.
- **18 video guides filmed live in the app**, and a trailer: English narration with English and French subtitles,
  numbered in course order. The gallery plays them one after another, in a larger player with a strip to jump
  between videos.

- **Your phone keeps a copy too.** When the main ReelCortex allows copies, the phone app keeps the brain map, every
  note and its preview picture. Without a connection to the main ReelCortex, you can still browse, open notes and
  search. Links you send or share while offline wait on the phone and go out when it is back. Tap the badge at the
  top to sync now or delete the copy from the phone.

- **Use the same brain on a second computer.** On first launch, choose “I already have a ReelCortex on another
  device”: link to your main ReelCortex (same Wi-Fi or Tailscale), compare its fingerprint, type the code, and its
  notes are copied to this computer. The copy updates itself every 3 minutes, stays readable offline, and links you
  paste are sent to the main ReelCortex, which makes the notes. A badge at the top shows whether you are up to date.

- **Learning keeps the computer awake.** While the queue is learning, including while it waits for an AI usage limit
  to reset, the computer no longer goes to sleep (the screen can still turn off). Setting: `moteur.garder_eveille`.
- **Learning resumes by itself.** If the app is closed or the computer restarts while the queue is learning, the
  queue starts again on its own the next time ReelCortex opens (pausing it yourself still keeps it paused).
  Setting: `moteur.reprendre_au_demarrage`.
- **Zoom bar on the brain.** Under the brain: zoom out, a slider, zoom in and a button back to the whole brain; the
  + and − keys work too, and the slider follows the mouse wheel or touchpad (hard to pinch on some laptops).
- **Full-screen button.** A button at the top right puts the whole app in full screen, hiding the browser's address
  bar and the taskbar; the same button or Esc brings them back.

- **A real 3D brain as the home screen.** ReelCortex now opens on a translucent human brain seen from the front, like a
  jellyfish: each topic lives in its own region and each note is a point of light. Names appear on hover; click a note
  to open it, or a region to dive into it and list its notes. Live activity travels through the brain while videos are
  learned. Opening animation (a single point of light, then the neurons swim to their regions), music and screensaver
  work on it. Settings: jellyfish, abyss or coral colors, detail, glow, rotation, region names, resting activity.
  Brain model: Human Reference Atlas (HuBMAP), CC BY 4.0.
- **A cortex icon.** The app, desktop shortcut and page now use a cortex seen from the front instead of the planet.
- **Clearer around the brain.** Seven options (Learn stands out), the rest under More; learning shows "step n of 5"
  with a progress bar; a note learned and a finished session each get a short moment of their own.
- **Notes, the new home screen.** ReelCortex now opens on a dashboard of everything you learned: topics and
  subcategories on the side, recent notes first, filters by type (recipes, techniques, tips, tools, facts), cards or an
  A–Z index, and its own search across your notes and linked folders. A note opens in the usual side panel.
- **Long videos, read in full.** Full YouTube videos, documentaries, courses and talks: a transcript longer than about
  20 minutes of speech is read part by part (the AI takes reading notes on each part, then writes one note from all of
  them, with time markers). Long videos get more pictures (up to 32 for the AI, 12 in the note) and are downloaded in
  480p at most after 20 minutes. More video files are accepted (WMV, FLV, MPEG, TS…) and files up to 8 GB can be
  dropped on the page.
- **Documents.** Drop a PDF, a Word (`.docx`) or an OpenDocument (`.odt`) file: its text is read page by page, the
  useful pictures of a PDF are kept, and it becomes one note like a video (in parts when it is long).
- **Your own prompts and skills.** Paste a prompt (or a `SKILL.md`) in Learn or in the AI toolbox (**＋ Add a prompt or a
  skill**), or drop a `.prompt`, `.skill` or `.zip` skill package on the page. Your AI files it in the right domain of the
  toolbox (or creates one) and writes a short how-to at the top: what it's for, when and how to use it, what to fill in
  first, an example. The text is kept exactly as given; a skill package is kept whole and never unzipped; nothing is
  installed or run, and it stays “to try” until you adopt it. Tools now show by type and domain in the Notes dashboard.
- **The source, always visible.** Every note shows the video's link in plain sight at the top of the note panel and at
  the bottom of the Markdown file, with the creator, length and publication date; for a file you gave, its name,
  length or pages, size and the date it was added.
- Three views in the top bar: **Notes**, **Graph** and **Atlas**. Your last choice between Notes and Graph is kept for
  next time. On a phone, the topics scroll in a row above the notes.

### Changed

- **Every brain option opens a holographic window.** Learn, Notes, Toolbox, Evolution, Mutations, Settings and More
  now open in an almost full-screen window that comes out of the brain: the option's region lights up, a line of light
  runs to the centre and unfolds into a see-through screen, while the brain steps back and stays visible behind it.
  Clicking another option folds the window back into the brain and opens the next one. Each window has its own glowing
  emblem, colour, short sentence and live figures. Notes opens a gallery with search and topic filters; the full table is one click
  away. All the existing buttons and features stay the same, and outside the brain the panels keep their place.

- **The graph and the atlas step back.** They stay one click away, behind ⋯ in the tabs and More around the brain.

- The animated opening no longer plays at every launch when Notes is the home screen; turn it on in Appearance ›
  Background, or make the Graph your home screen to keep it as before. The live demo also lands on Notes.
- The graph's own buttons (speed, music, 2D/3D, labels, effects, light, recenter, screensaver) only show in the Graph
  view; the round Atlas button is replaced by the Atlas tab.
- README, project page and their screenshots now lead with the Notes dashboard, and explain what ReelCortex takes
  (short and long videos, video files, documents, your other second brains) and how everything stays on your computer.
- The AI is given only the name of a video file or document, never its full path on your computer.

### Removed

- **The block-world parts**: BrainCraft, the category rooms (kitchen, forest, server room, lab…) with their character,
  the bushcraft camp, the treasure hunt and the Blocks style of planet landscapes. The Atlas keeps its galleries,
  landscapes and planet objects, now in the brain's underwater colors when no sky style was chosen (60 sky styles, two
  new palettes). Invitation links that open the Atlas still work.

### Fixed

- **The brain no longer appears empty, then full.** In a large brain, the notes arrived after the opening had been
  skipped; now the opening always plays and the notes light up one by one, linking to each other.
- **Topic suggestions** (Settings › Learning) are shown as glass rows like the rest of the app, not as plain
  underlined links.
- **A weekly AI limit now waits for its day.** « resets Dec 21, 12am » was read as an unknown time, so the engine
  retried every 30 minutes for two days; it now waits until the date given.

- **No more terminal windows while learning (Windows).** Each note used to open console windows for Claude Code,
  Codex and ffmpeg; they now all run hidden (windows asked for on purpose, like the update, still open).

- **Flashes during the brain's opening.** A rare invalid value in the glow could turn a whole frame black; the
  opening is also smoother (neurons fade in, the point of light breathes slowly).
- **Music no longer dazzles.** Following the music, the brain now twinkles neuron by neuron instead of lighting
  whole regions, with smoothed, capped glow, and it beats like a heart (two pulses on each beat) instead of a faint,
  constant swell.
- **Activity looks like electric circuits.** Learning and resting activity light up angled circuit traces that branch
  across each region, and currents run along the bundles, in place of the large coloured light balls.
- **Light theme on the brain.** The brain home is always shown at night (a glowing, translucent brain vanishes on a
  light background), so the theme button is hidden there instead of doing nothing; the light theme still applies to
  the notes table, the graph and the Atlas.

## [0.9.0] - 2026-12-12

### Added

- Atlas planets open an illustrated gallery of notes. Pick a poster to read the full note and its captures, then close it to return to the same gallery and planet.
- Each brain has stable, locally generated planets and landscapes, including for new categories. Fishing and camping remain separate.
- Landscape and Blocks appearances share the same categories and notes.

- Three procedural graph backgrounds: Polar aurora, Lunar horizon and Meteor shower.
- The space atlas has direct Appearance, Settings and Screensaver controls. Exiting full screen returns to the Atlas view you started from.
- The project gallery now leads with three 2D looks, a short 3D view and a recipe note.
- A live demo on the project page: the real interface on the synthetic demo brain, in your browser, nothing to
  install (read-only). Links at the top of the README and on the project page.
- Ollama without a terminal: when you pick the free local engine, ReelCortex tells you whether Ollama is installed and
  running, opens its official download page if needed, and downloads the vision model (about 6 GB) for you with a
  progress bar.

### Changed

- Atlas map labels now use quieter typography, neutral statistics and coloured markers; its navigation uses outline icons.
- Screensaver mode hides graph and Atlas labels without changing your normal display preference.
- Atlas opens with a clean orbit view. Navigation is available on demand; selecting a subcategory shows its planet without opening the gallery. Click the planet, or press Enter when it has focus, to open the gallery.
- The Atlas screensaver visits the 3D category landscape before returning to orbit, with the original block worlds as an alternate style.

### Fixed

- The public demo opens on the animated presentation again, including for returning visitors. Zoom in to enter the Atlas.
- Removed the legacy mandala background and scenes from both the app and the demo. Saved mandalas now fall back to the star field or Crystal infinity without changing other preferences.
- The 2D graph now respects note shape and size, glow and link opacity settings.
- The live-demo build no longer reads project templates from the machine generating the demo.

## [0.8.1] - 2026-12-10

### Fixed

- A world proposal saved by an older version with fewer than 4 stations is no longer offered or applied; you can ask
  for a new one.
- Invited visitors who chose "arrive directly in the Atlas" now land in it on their own after the opening animation,
  instead of stopping on the Atlas · Graph choice.
- When you change what a guest can see, their open page updates within a few seconds (it reloads with the new
  categories) instead of showing the old ones until they reload, even if their page reconnects later.
- AI-imagined worlds now need at least 4 stations, as the world charter says (3 were accepted).
- Project page: no longer says every video is deleted; video files you drop in are moved, files elsewhere stay put.
- Atlas: star and planet names never overlap anymore, whatever the sky style or the camera angle. A name
  that would cover another one moves to the side or lower, or fades when there is no room.
- README and FAQ: macOS exception for following the computer's sound, what a note keeps from a video file (its file
  name), and how ReelCortex opens after the Windows installer (its own window) versus the one-line command (your
  browser).

### Changed

- README: every screenshot and the animation at the top were redone to show what the app can look like (50
  ambiences × 101 scenes), plus ready-made prompts to install ReelCortex with an AI assistant (ChatGPT, Claude,
  Gemini, Copilot, Claude Code, Codex…) on Windows, macOS or Linux, in English and French.
- README: a much longer FAQ (what exactly happens to a video, what leaves your computer, offline use, AI safety,
  duplicates, disk space, uninstalling…), every answer checked against the code and kept true by automatic tests.
  The privacy notes no longer claim the update check is the only automatic request: the immune system also reads a
  GitHub repository or PyPI/npm package that a video suggests (it never runs it).

## [0.8.0] - 2026-12-09

### Added

- One path through your brain, each view inside the next: the sky (Atlas) › a planet › its block world (BrainCraft)
  › walk into the category's building (or through the gate of its outdoor site: campsite, fishing dock, vegetable
  garden) to arrive in that category's detailed world, with its character and stations; go out through the door to
  come back. The side shortcuts to the world and to BrainCraft are gone.
- BrainCraft is now the ground of the Atlas planets: pick a star, then a planet, and **Land on the surface** to walk
  through a 3D block world made of that planet's notes only (it replaces the 2D ground; the separate BrainCraft
  button is gone). Walk into the buildings through the door: inside, the walls are bookshelves and each book is a
  note (press E or click it to read). Space to jump. Invited visitors now arrive in the Atlas.
- A tree of knowledge stands in the middle of every block world: each fruit is one of your categories and opens a
  portal (with a light-tunnel effect) to its world. Invisible walls now keep you from falling off the edge.
- Search in the block world: type in "🔎 Search here…" and pick a note; your character walks to the category's
  building, goes in, and the world opens on the station that holds the note (highlighted). In a destination it walks
  to the note's beacon; in a house of books it turns to the right book.
- Fishing has its own waterside world (casting, fishing knots, lures, fish, preparing the catch…), separate from
  camping.
- Atlas: 50 sky styles to choose from (🎨 in the Atlas, or Appearance › "Atlas sky"): 5 families (Realistic, Nebula,
  Galaxy, Constellation, Brain) × 10 palettes inspired by real nebulae. The background is now a detailed deep-sky
  photo look computed once by the graphics card (filaments, dark dust lanes, the Milky Way band, fine star dust), with
  far fewer lines by default.
- When asking the AI to imagine a world, you can now write a wish (e.g. "a mountain cabin with a wood stove"); the
  world charter still bounds what it can propose.

### Changed

- The opening page ends on a far view of your brain's central star: click it or zoom in to dive into the Atlas;
  discreet **Atlas · Graph** links below. Zooming all the way out of the Atlas (or Esc on the star map, or the logo
  at the top left) brings you back to this page without reloading.
- The Atlas star map now continues the opening page: no more grid floor; your brain's central star sits in the middle,
  each category is a star wrapped in its own cloud of neurons and short synapses, linked to the centre by fine
  coloured threads; you arrive from far away, as if diving into the opening's star.
- The opening animation now plays every time the page opens, F5 included. Only the app's own reloads (2D/3D,
  language, brain, appearance, update) skip it.
- The separate "bushcraft camp" screen is gone: its forest corners (hammock, snow shelter, traps, smoker…) now show
  in the list of the Forest world. Picking a station stops the automatic replay, and its notes scroll into view.
- Much smoother 3D: BrainCraft and the Atlas ask for the powerful graphics card, the hidden brain stops drawing
  behind them, only the visible block faces are drawn (about 7 times fewer triangles), at most 3 lights, and the
  resolution adapts when frames drop. A small frames-per-second counter shows in BrainCraft.
- Smoother opening: the brain graph no longer draws (or does any per-frame work) underneath the opening, the
  Atlas, the block world or a world; it picks up again when you come back to it.
- Windows (source install): `CERVEAU.cmd` no longer leaves a black console window open. The brain opens in your
  browser, the console closes, and a small "Cerveau" window waits minimized in the taskbar: close it to stop the
  brain. `CERVEAU.cmd console` keeps the old behaviour. Run `RACCOURCI.cmd` again to make the desktop shortcut start
  minimized.

### Fixed

- Fixes from a full user test: Esc now goes back one step at a time (search, Customize, full screen, ocean floor);
  the Atlas no longer stays black after resizing; labels in the block world never cover each other or hide under
  the top bar; the wheel enters the star or planet under the pointer; taps work on phones; worlds no longer change
  the chosen station on their own; the dive into the Atlas no longer flashes white; switching 2D/3D no longer
  replays the opening; "hammer" and "marinade" no longer lead to the ocean floor.

## [0.7.1] - 2026-12-09

### Security

- Remote access: the Internet tunnel now has its own loopback-only entry point (`http://127.0.0.1:<port+2>`); the
  local network listener refuses relayed requests and the public name. **If you set up Tailscale Funnel with 0.7.0,
  run the new command shown in Settings › Devices.** Paired devices no longer enter over the Internet unless you
  allow it; an invitation without Internet gets no public link.
- Guests limited to some categories: copying, the event stream and counters now respect their categories; access
  removed while an event stream is open is cut within seconds.
- Treasure hunt: a chest no longer reveals a note from a hidden category; stricter media file checks (no links).
- Funnel is only enabled towards ReelCortex’s own running entry point, and removed when you close Internet access.
  Internet rights saved by 0.7.0 for paired devices are reset (re-allow them in Settings › Devices if you want).
- Linked notes (symbolic links) are no longer shown under the category of the link; the search index drops them.
- The Funnel relay is removed when ReelCortex closes (reopen it from Settings › Devices at the next launch); a failed
  removal is retried; a relay set by hand is managed; an old 0.7.0 relay to the local port is flagged.

### Fixed

- Learn on its own: a search always queues into the brain it started in; ✓/✗ must be explicit; inactive topics are
  not searched at creation; a daily pass is reserved before searching.

## [0.7.0] - 2026-12-08

### Added

- **Learn a topic on its own** (Settings › Learning): give a topic and your brain looks for short YouTube videos every
  day (no account, no key). By default they wait for your ✓; or choose “direct”. Videos per day, max length, excluded
  words; a channel you dismiss 3 times is no longer suggested.
- **Treasure hunt in BrainCraft**: hide a note, photo, video or sound near a building, on the plaza or on the Moon, for
  everyone or for chosen guests, with a clue and an optional order. Guests get their own treasure map; opening a
  chest makes it jump and burst with gold. You see who found what. Media stay in your brain, never sent elsewhere.
- **BrainCraft destinations**: notes about the Moon, Mars, space, the ocean, mountains or flying get their own place.
  A rocket, a submarine, a balloon or a glowing arch takes you there; each place has its outpost and one glowing
  beacon per note (low gravity on the Moon!).
- **Invite someone straight into BrainCraft**: tick “Land straight in BrainCraft” when inviting; your guest arrives on
  the block island and only sees the buildings of the categories you chose.
- **51 new brain figures** (101 scenes in all): your notes placed inside a cosmic eye that blinks and reacts when
  you click, a glowing tree of life with rising spores, the Fibonacci spiral, mandalas, the flower of life, Metatron’s
  cube, nebulae, an atom with racing electrons, a sun, a lotus, a torus, a nautilus, yin-yang, a snowflake, a
  beehive, a vortex… Animated previews in the gallery; colour, speed, density and animation settings.
- **Animated opening**: the planet-brain logo, neurons born in your regions’ colours, your brain’s name and stage, then
  a smooth zoom into the brain. Skippable with a click, once per tab, can be turned off or replayed (Appearance › Background).
- **Invite someone into your brain, nothing to install** (Settings › Devices › “Who can see my brain”): a personal
  one-time link and QR per person, with what they can see (whole brain or chosen categories), whether they can send
  videos, and how long the link lasts. Change or remove anyone’s access in one click. Optional Internet access through
  Tailscale Funnel (guided in 3 steps): guests open a plain https link from home; only invitations work that way.
- **BrainCraft**: your brain turned into a block world, generated from your categories. A brain-shaped landmark in
  the middle; one building per category, styled after its subject (log cabin and campfire for camping, a hut on
  stilts for fishing, a brick house with a smoking chimney for cooking, a neon tower for cybersecurity, a glass lab
  for AI…). Buildings grow with your notes and each lit window is a note. Walk around, click a building to see its
  notes. Day and night cycle. Everything is drawn in code (no assets from existing games).
- **Backgrounds**: Appearance › Background — solid, gradient, starry sky, nebula, an animated cosmic mandala, or your
  own image. “Auto” gives each of the 50 ambiances a matching background.
- **Devices icon** 📱 in the top bar; the Devices tab opens at startup until a device is paired.
- **Full screen** button ⛶ on phones (brain and worlds); in worlds, the list of stations folds away on phones.
- Pairing shows one QR code per network: Wi-Fi first, then Tailscale (reachable from anywhere).
- **World charter**: when a new category appears, your AI proposes its world (room, stations and BrainCraft
  building) following the app's rules — nothing indoor outdoors, gestures that fit each object, keywords that really
  appear in your notes. The AI only writes a recipe that ReelCortex checks and corrects; you see the corrections and
  decide whether to apply it. Can be turned off.
- Forest world: everything is outdoors now (a stream instead of a sink, a stump for the map, a chopping block, a pot
  over the fire) plus three new stations: knots, fishing, first aid. Garden: compost bins and a fruit tree.

### Fixed

- Breadcrumb: clicking an intermediate level (e.g. “Sport › Training”) now goes back to it.
- Pairing QR code pointed to the Tailscale address before the Wi-Fi one on computers with Tailscale.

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

[Unreleased]: https://github.com/Sd-tech-Sol/reelcortex/compare/v0.8.1...HEAD
[0.8.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.8.1
[0.8.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.8.0
[0.7.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.7.1
[0.7.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.7.0
[0.6.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.6.0
[0.5.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.5.0
[0.4.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.4.0
[0.3.1]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.1
[0.3.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.3.0
[0.2.0]: https://github.com/Sd-tech-Sol/reelcortex/releases/tag/v0.2.0
