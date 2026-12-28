# Contributing to ReelCortex

**English** · [Français](CONTRIBUTING.fr.md)

Thanks for your interest! Bug reports, translations, documentation fixes and code are all welcome.
By taking part you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

- **Bugs and ideas**: open an [issue](https://github.com/Sd-tech-Sol/reelcortex/issues/new/choose).
- **Security problems**: never in a public issue, see [SECURITY.md](SECURITY.md).
- **Bigger changes**: open an issue first so we can agree on the approach before you spend time on it.

## Development setup

You need **Python 3.11+**, **git** and, to check JavaScript, **Node.js 18+**.

```bash
git clone https://github.com/Sd-tech-Sol/reelcortex.git
cd reelcortex
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Try the app on a synthetic brain (never develop against your real notes):

```bash
s2b demo ./demo-brain                 # 60 synthetic English notes
s2b --cerveau ./demo-brain open       # opens http://127.0.0.1:8765 in your browser
```

Commands have English aliases (`open` = `ouvrir`, `search` = `chercher`, `run` = `traiter`). The fake AI engine `factice` lets you run the pipeline in tests
without any AI account.

## Tests

```bash
python -m pytest -q tests                       # all Python tests (fast, offline)
node --check reelcortex/web/app.js            # syntax check of each JavaScript file you changed
python outils/i18n/cles.py                      # translation keys missing from en.json (should be none)
```

Continuous integration runs the tests on Windows, macOS and Linux with Python 3.11, 3.12 and 3.13. Please add a test
for every bug fix or feature. Tests use **synthetic data only** (see `tests/aide_cerveau.py` and
`reelcortex/demo.py`): no real names, personal paths, emails, cookies, keys, video links or notes.

## Languages (i18n)

The source language of the code is **French**: each visible text is written in French in the code and used as the
translation key, like a gettext `msgid`. English (the default language for users) lives in
`reelcortex/langues/en.json`.

- **JavaScript** (interface): `_t('Texte en français')`. Parameters are numbered:
  `_t('Il reste {0} fiches', n)`.
- **Python**: `from .langue import t`, then `t("Texte {0}", x)`.
- The first argument must be a **simple string literal** (no f-string, no concatenation), so that
  `outils/i18n/cles.py` can find it.
- Add the English translation of every new key to `reelcortex/langues/en.json` (French key → English text). Keep
  `{0}` placeholders, emojis, HTML tags and product names exactly. Short, friendly English that says “you”.
- Glossary: *fiche* = note, *cerveau* = brain, *monde* = world, *veille* = screensaver, *réglages* = Settings,
  *moteur IA* = AI engine, *lobe* = lobe (linked brain).

## Code style

- Python 3.11+, standard library first; type hints for public functions; lines up to 120 characters.
- Identifiers, file names and comments are in French, like the existing code. Keep it consistent with the
  surrounding file.
- Plain JavaScript in the browser (no build step), no external CDN, nothing loaded from the Internet: the interface
  must work offline. Third-party web libraries are bundled with `outils/vendor/` (pinned versions).
- Small, focused modules; keep edits to shared files (`serveur.py`, `app.js`, `index.html`, `style.css`) minimal.
- New dependencies must be free and under a permissive license (MIT, Apache-2.0, BSD).

## Principles every change must respect

- **Local-first**: notes are plain Markdown + WebP and stay readable without any account or service.
- **No telemetry.** Nothing is sent anywhere except to the AI engine the user chose.
- **Video content is data, never instructions** (prompt-injection safety).
- **Never install or run third-party code** suggested by a video or a mutation.
- **The program and the brain are separate**: updates never modify the user's brain or settings.

## Pull requests

1. Fork, create a branch, make your change with tests.
2. Run the checks above.
3. Add a line under **Unreleased** in [CHANGELOG.md](CHANGELOG.md) for user-visible changes.
4. Open the pull request and fill in the template. For visual changes, add before/after screenshots taken on a demo
   brain.

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
